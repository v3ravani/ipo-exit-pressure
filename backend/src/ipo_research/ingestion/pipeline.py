"""End-to-end Phase 1 reproducible data-ingestion and validation pipeline."""

from __future__ import annotations

import datetime as dt
import time

import numpy as np
import pandas as pd

from ipo_research.config import DATASET_VERSION
from ipo_research.db import SessionLocal, init_db
from ipo_research.db.models import (
    IPO,
    Company,
    CorporateAction,
    DailyDelivery,
    DailyPrice,
    FinancialStatement,
    IPOAllocation,
    IPOSubscription,
    MarketIndex,
    SectorIndex,
    SymbolHistory,
)
from ipo_research.ingestion.corporate_actions import (
    compute_split_adjustment_factors,
    fetch_yahoo_corporate_actions,
)
from ipo_research.ingestion.ipo_metadata import (
    fetch_screener_fundamentals,
    parse_chittorgarh_ipo_page,
    parse_groww_ipo,
)
from ipo_research.ingestion.logos import export_logo_manifest, fetch_official_logo_for_company
from ipo_research.ingestion.nse_archives import (
    fetch_bhavcopy_panel,
    fetch_nse_equity_master,
    fetch_nse_indices_panel,
    fetch_nse_trading_calendar,
)
from ipo_research.ingestion.provenance import export_source_manifest
from ipo_research.ingestion.selection import (
    FEATURED_IPOS,
    export_company_selection_report,
)
from ipo_research.ingestion.universe import build_eligible_universe
from ipo_research.validation.quality_checks import run_quality_checks


def _parse_date_safe(val: str | None) -> dt.date | None:
    if not val:
        return None
    s = val.strip()[:10]
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


def _default_icdr_quotas(reg: str) -> tuple[float, float, float, float]:
    """Return statutory anchor, qib_ex_anchor, nii, retail percentages under ICDR 2018."""
    if reg == "6(2)":
        # At least 75% QIB (up to 60% anchor = 45%, 30% ex-anchor), 15% NII, 10% Retail
        return 45.0, 30.0, 15.0, 10.0
    # Reg 6(1): up to 50% QIB (up to 60% anchor = 30%, 20% ex-anchor), 15% NII, 35% Retail
    return 30.0, 20.0, 15.0, 35.0


def run_phase1_pipeline(end_date: dt.date | None = None) -> dict:
    """Execute complete Phase 1 universe build, data ingestion, and automated validation."""
    init_db()
    target_end = end_date or dt.date(2026, 11, 24)

    with SessionLocal() as db:
        # 1. Build/load eligible mainboard IPO universe & NSE equity master
        universe_df = build_eligible_universe(db)
        eq_df = fetch_nse_equity_master(db)
        eq_by_sym = {r["SYMBOL"]: r for _, r in eq_df.iterrows()}

        # 2. Upsert Company, SymbolHistory, IPO, Allocation, Subscription, Financials
        all_symbols: set[str] = set()
        sector_index_names: set[str] = set()
        earliest_listing = dt.date(2026, 12, 31)
        logo_records: list[dict] = []

        for spec in FEATURED_IPOS:
            eq_row = eq_by_sym.get(spec.symbol)
            if eq_row is None:
                raise RuntimeError(f"Featured symbol {spec.symbol} not found in NSE EQUITY_L.csv")
            actual_isin = str(eq_row["ISIN NUMBER"]).strip()
            actual_ldt = eq_row["LISTING_DATE"]
            earliest_listing = min(earliest_listing, actual_ldt)
            all_symbols.add(spec.symbol)
            all_symbols.update(spec.prior_symbols)
            sector_index_names.add(spec.sector_index_name)

            gd = parse_groww_ipo(db, spec.groww_slug) or {}
            ch = parse_chittorgarh_ipo_page(db, spec.chittorgarh_url, spec.symbol.lower())
            sc = fetch_screener_fundamentals(db, spec.symbol)

            comp = db.query(Company).filter_by(isin=actual_isin).one_or_none()
            if comp is None:
                comp = Company(
                    isin=actual_isin,
                    legal_name=str(eq_row["NAME OF COMPANY"]),
                    display_name=spec.display_name,
                    nse_symbol=spec.symbol,
                    series=str(eq_row["SERIES"]),
                    sector=spec.sector,
                    industry=spec.industry,
                    sector_index_name=spec.sector_index_name,
                )
                db.add(comp)
            comp.legal_name = str(eq_row["NAME OF COMPANY"])
            comp.display_name = spec.display_name
            comp.nse_symbol = spec.symbol
            comp.sector = spec.sector
            comp.industry = spec.industry
            comp.sector_index_name = spec.sector_index_name
            comp.is_featured = True
            comp.inclusion_reason = spec.inclusion_reason
            about = (gd.get("aboutCompany") or {}).get("aboutCompany")
            comp.business_description = about
            if sc.get("website_url"):
                comp.website_url = sc["website_url"]
            db.flush()

            # Symbol history
            for sym_item in [spec.symbol, *spec.prior_symbols]:
                sh = db.query(SymbolHistory).filter_by(isin=actual_isin, symbol=sym_item).one_or_none()
                if sh is None:
                    db.add(
                        SymbolHistory(
                            isin=actual_isin,
                            symbol=sym_item,
                            effective_from=actual_ldt if sym_item == spec.symbol else None,
                            notes="Primary NSE symbol" if sym_item == spec.symbol else "Historical symbol",
                        )
                    )

            # Logo acquisition (official site first, Groww/issuer fallback)
            logo_rec = fetch_official_logo_for_company(db, comp, fallback_logo_url=gd.get("logoUrl"))
            logo_records.append(logo_rec)

            # IPO row (Issue Price will be cross-verified against NSE Day-0 PREV_CLOSE below)
            g_size_cr = (gd.get("issueSize") or 0) / 1e7
            ch_size_cr = float(ch.get("issue_size_cr") or 0.0)
            g_price = gd.get("maxPrice") or gd.get("issuePrice")
            ch_price = float(ch.get("issue_price") or 0.0)
            ch_mismatch = (
                (g_size_cr > 0 and ch_size_cr > 0 and abs(ch_size_cr - g_size_cr) / g_size_cr > 0.25)
                or (
                    (g_size_cr == 0 or ch_size_cr == 0)
                    and bool(g_price)
                    and ch_price > 0
                    and abs(ch_price - float(g_price)) / float(g_price) > 0.25
                )
            )
            if ch_mismatch:
                print(
                    f"[WARN] Cross-source mismatch for {spec.symbol}: "
                    f"Chittorgarh=({ch_size_cr} Cr, INR {ch_price}) vs Groww=({g_size_cr:.2f} Cr, INR {g_price}); "
                    f"ignoring mismatched Chittorgarh offer fields."
                )
                ch = {k: v for k, v in ch.items() if k not in {"issue_size_cr", "fresh_issue_cr", "ofs_issue_cr", "issue_price", "total_issue_shares", "post_issue_shares"}}

            issue_size_cr = float(ch.get("issue_size_cr") or g_size_cr or 0.0)
            fresh_cr = float(ch.get("fresh_issue_cr") or 0.0)
            ofs_cr = float(ch.get("ofs_issue_cr") or 0.0)
            if fresh_cr == 0.0 and ofs_cr == 0.0 and issue_size_cr > 0:
                fresh_cr = issue_size_cr

            prelim_price = float(ch.get("issue_price") or g_price or 0.0)

            ipo = db.query(IPO).filter_by(isin=actual_isin).one_or_none()
            if ipo is None:
                ipo = IPO(
                    isin=actual_isin,
                    icdr_regulation=spec.icdr_regulation,
                    listing_date=actual_ldt,
                    issue_price=prelim_price,
                    issue_size_cr=issue_size_cr,
                )
                db.add(ipo)
            ipo.icdr_regulation = spec.icdr_regulation
            ipo.regime_post_apr2022 = actual_ldt >= dt.date(2022, 4, 1)
            ipo.ipo_open_date = _parse_date_safe(gd.get("startDate"))
            ipo.ipo_close_date = _parse_date_safe(gd.get("endDate"))
            ipo.allotment_date = _parse_date_safe(gd.get("allotmentDate"))
            ipo.listing_date = actual_ldt
            ipo.price_band_low = ch.get("price_band_low") or (float(gd["minPrice"]) if gd.get("minPrice") else None)
            ipo.price_band_high = ch.get("price_band_high") or (float(gd["maxPrice"]) if gd.get("maxPrice") else None)
            ipo.issue_price = prelim_price
            ipo.face_value = ch.get("face_value") or float(eq_row["FACE VALUE"])
            ipo.lot_size = ch.get("lot_size") or (int(gd["lotSize"]) if gd.get("lotSize") else None)
            ipo.issue_size_cr = round(issue_size_cr, 2)
            ipo.fresh_issue_cr = round(fresh_cr, 2)
            ipo.ofs_issue_cr = round(ofs_cr, 2)
            ipo.total_issue_shares = ch.get("total_issue_shares")
            ipo.post_issue_shares = ch.get("post_issue_shares")
            ipo.source_url = spec.chittorgarh_url
            db.flush()

            # Allocation percentages (parsed from Chittorgarh or ICDR statutory baseline)
            def_anc, def_qib_ex, def_nii, def_ret = _default_icdr_quotas(spec.icdr_regulation)
            anc_pct = ch.get("anchor_quota_pct")
            qib_tot = ch.get("qib_quota_pct")
            nii_pct = ch.get("nii_quota_pct")
            ret_pct = ch.get("retail_quota_pct")
            if anc_pct is not None and qib_tot is not None:
                qib_ex_pct = max(0.0, qib_tot - anc_pct)
                alloc_note = "Extracted from Chittorgarh/Offer summary."
            else:
                anc_pct = anc_pct if anc_pct is not None else def_anc
                qib_ex_pct = def_qib_ex
                nii_pct = nii_pct if nii_pct is not None else def_nii
                ret_pct = ret_pct if ret_pct is not None else def_ret
                alloc_note = f"Statutory SEBI ICDR Reg {spec.icdr_regulation} allocation structure."

            alloc = db.query(IPOAllocation).filter_by(ipo_id=ipo.id).one_or_none()
            if alloc is None:
                alloc = IPOAllocation(ipo_id=ipo.id)
                db.add(alloc)
            alloc.anchor_pct = round(anc_pct, 2)
            alloc.qib_ex_anchor_pct = round(qib_ex_pct, 2)
            alloc.nii_pct = round(nii_pct, 2)
            alloc.retail_pct = round(ret_pct, 2)
            if ipo.total_issue_shares:
                alloc.anchor_shares = round(ipo.total_issue_shares * anc_pct / 100.0)
                alloc.qib_ex_anchor_shares = round(ipo.total_issue_shares * qib_ex_pct / 100.0)
                alloc.nii_shares = round(ipo.total_issue_shares * nii_pct / 100.0)
                alloc.retail_shares = round(ipo.total_issue_shares * ret_pct / 100.0)
            alloc.source_note = alloc_note

            # Subscription multiples
            subs_map = {
                s["category"]: float(s["subscriptionRate"])
                for s in (gd.get("subscriptionRates") or [])
                if s.get("subscriptionRate") is not None
            }
            sub_row = db.query(IPOSubscription).filter_by(ipo_id=ipo.id).one_or_none()
            if sub_row is None:
                sub_row = IPOSubscription(ipo_id=ipo.id)
                db.add(sub_row)
            sub_row.qib_x = subs_map.get("QIB")
            sub_row.nii_x = subs_map.get("NII")
            sub_row.retail_x = subs_map.get("RETAIL")
            sub_row.employee_x = subs_map.get("EMPLOYEES")
            sub_row.total_x = subs_map.get("TOTAL")
            sub_row.source_url = f"https://groww.in/ipo/{spec.groww_slug}"

            # Fundamentals from Screener (most recent annual + ratios)
            pnl = sc.get("pnl", {})
            bs = sc.get("balance_sheet", {})
            sh_tbl = sc.get("shareholding", {})
            ratios_tbl = sc.get("ratios_table", {})
            top_ratios = sc.get("ratios", {})
            sales_key = next((k for k in pnl if "Sales" in k or "Revenue" in k), None)
            op_key = next((k for k in pnl if "Operating Profit" in k or "Financing Profit" in k), None)
            pat_key = next((k for k in pnl if "Net Profit" in k), None)
            eps_key = next((k for k in pnl if "EPS" in k), None)
            periods = list((pnl.get(sales_key) or {}).keys()) if sales_key else []
            for per in periods[-4:]:
                if per.upper() == "TTM":
                    continue
                fs = db.query(FinancialStatement).filter_by(isin=actual_isin, period_label=per, basis="Consolidated").one_or_none()
                if fs is None:
                    fs = FinancialStatement(isin=actual_isin, period_label=per, basis="Consolidated")
                    db.add(fs)
                fs.revenue_cr = pnl.get(sales_key, {}).get(per) if sales_key else None
                fs.ebitda_cr = pnl.get(op_key, {}).get(per) if op_key else None
                fs.pat_cr = pnl.get(pat_key, {}).get(per) if pat_key else None
                fs.eps = pnl.get(eps_key, {}).get(per) if eps_key else None
                fs.borrowings_cr = (bs.get("Borrowings") or {}).get(per)
                fs.total_assets_cr = (bs.get("Total Assets") or {}).get(per)
                eq_cap = (bs.get("Equity Capital") or {}).get(per) or 0.0
                resv = (bs.get("Reserves") or {}).get(per) or 0.0
                fs.net_worth_cr = (eq_cap + resv) if (eq_cap or resv) else None
                fs.roce_pct = (ratios_tbl.get("ROCE %") or {}).get(per) or top_ratios.get("ROCE")
                fs.roe_pct = (ratios_tbl.get("ROE %") or {}).get(per) or top_ratios.get("ROE")
                fs.source_note = sc.get("url")
            # Latest quarterly shareholding snapshot stored under "Latest_Shareholding"
            if sh_tbl:
                prom_d = sh_tbl.get("Promoters") or {}
                fii_d = sh_tbl.get("FIIs") or {}
                dii_d = sh_tbl.get("DIIs") or {}
                pub_d = sh_tbl.get("Public") or {}
                sh_periods = list(prom_d.keys())
                if sh_periods:
                    last_q = sh_periods[-1]
                    fs_sh = db.query(FinancialStatement).filter_by(isin=actual_isin, period_label=f"SH_{last_q}", basis="Shareholding").one_or_none()
                    if fs_sh is None:
                        fs_sh = FinancialStatement(isin=actual_isin, period_label=f"SH_{last_q}", basis="Shareholding")
                        db.add(fs_sh)
                    fs_sh.promoter_holding_pct = prom_d.get(last_q)
                    fs_sh.fii_holding_pct = fii_d.get(last_q)
                    fs_sh.dii_holding_pct = dii_d.get(last_q)
                    fs_sh.public_holding_pct = pub_d.get(last_q)
                    fs_sh.source_note = sc.get("url")

            time.sleep(0.25)

        db.flush()
        export_logo_manifest(logo_records)

        # 3. Download NSE trading calendar, bhavcopy daily series, and indices
        trading_cal = fetch_nse_trading_calendar(db, earliest_listing, target_end)
        bhav_df = fetch_bhavcopy_panel(db, trading_cal, all_symbols, max_workers=10)

        target_mkt_indices = {"Nifty 50", "Nifty 500", "Nifty IPO"}
        all_target_indices = target_mkt_indices | sector_index_names
        idx_df = fetch_nse_indices_panel(db, trading_cal, all_target_indices, max_workers=10)

        # Clear and reload daily price/delivery/index/corporate-action tables deterministically
        db.query(DailyPrice).delete()
        db.query(DailyDelivery).delete()
        db.query(CorporateAction).delete()
        db.query(MarketIndex).delete()
        db.query(SectorIndex).delete()
        db.flush()

        # Populate MarketIndex & SectorIndex
        for idx_name in sorted(all_target_indices):
            sub_idx = idx_df[idx_df["Index Name"] == idx_name].sort_values("trade_date").drop_duplicates("trade_date")
            prev_close = None
            for _, r in sub_idx.iterrows():
                c_val = float(r["Closing Index Value"])
                d_ret = ((c_val - prev_close) / prev_close) if (prev_close and prev_close > 0) else None
                prev_close = c_val
                if idx_name in target_mkt_indices:
                    db.add(
                        MarketIndex(
                            index_name=idx_name,
                            trade_date=r["trade_date"],
                            open_val=float(r["Open Index Value"]) if pd.notna(r.get("Open Index Value")) else None,
                            high_val=float(r["High Index Value"]) if pd.notna(r.get("High Index Value")) else None,
                            low_val=float(r["Low Index Value"]) if pd.notna(r.get("Low Index Value")) else None,
                            close_val=c_val,
                            daily_return=d_ret,
                        )
                    )
                else:
                    db.add(
                        SectorIndex(
                            index_name=idx_name,
                            trade_date=r["trade_date"],
                            close_val=c_val,
                            daily_return=d_ret,
                        )
                    )

        # Populate DailyPrice, DailyDelivery, CorporateAction, and Listing-Day metrics per company
        ipo_metrics_map: dict[str, dict] = {}
        for spec in FEATURED_IPOS:
            comp = db.query(Company).filter_by(nse_symbol=spec.symbol).one()
            ipo = db.query(IPO).filter_by(isin=comp.isin).one()
            sym_set = {spec.symbol, *spec.prior_symbols}
            sub_p = (
                bhav_df[(bhav_df["SYMBOL"].isin(sym_set)) & (bhav_df["trade_date"] >= ipo.listing_date)]
                .sort_values("trade_date")
                .drop_duplicates(subset=["trade_date"])
                .reset_index(drop=True)
            )
            if sub_p.empty:
                raise RuntimeError(f"No NSE bhavcopy observations found for {spec.symbol}")

            events, _ = fetch_yahoo_corporate_actions(db, comp.isin, spec.symbol)
            for ev in events:
                if ev.ex_date >= ipo.listing_date:
                    db.add(
                        CorporateAction(
                            isin=comp.isin,
                            ex_date=ev.ex_date,
                            action_type=ev.action_type,
                            ratio_or_amount=ev.ratio_or_amount,
                            description=ev.description,
                        )
                    )

            adj_factors = compute_split_adjustment_factors(sub_p, events)
            sub_p["adj_factor"] = adj_factors
            sub_p["close_adj"] = sub_p["CLOSE_PRICE"] * sub_p["adj_factor"]

            # Day-0 listing metrics & NSE PREV_CLOSE verification
            day0 = sub_p.iloc[0]
            nse_day0_prev = float(day0["PREV_CLOSE"]) if pd.notna(day0["PREV_CLOSE"]) and day0["PREV_CLOSE"] > 0 else None
            if nse_day0_prev and ipo.issue_price != nse_day0_prev:
                # Prefer official exchange Day-0 PREV_CLOSE when external aggregator drifted
                ipo.issue_price = nse_day0_prev

            ipo.listing_open = float(day0["OPEN_PRICE"])
            ipo.listing_high = float(day0["HIGH_PRICE"])
            ipo.listing_low = float(day0["LOW_PRICE"])
            ipo.listing_close = float(day0["CLOSE_PRICE"])
            ipo.listing_gain_pct = round(((ipo.listing_open - ipo.issue_price) / ipo.issue_price) * 100.0, 4)
            if ipo.total_issue_shares is None and ipo.issue_size_cr > 0 and ipo.issue_price > 0:
                ipo.total_issue_shares = round((ipo.issue_size_cr * 1e7) / ipo.issue_price)

            ipo_metrics_map[comp.isin] = {"listing_gain_pct": round(ipo.listing_gain_pct, 2)}

            prev_adj = None
            for idx_i, row in sub_p.iterrows():
                c_adj = float(row["close_adj"])
                d_ret = ((c_adj - prev_adj) / prev_adj) if (prev_adj and prev_adj > 0) else None
                l_ret = float(np.log(c_adj / prev_adj)) if (prev_adj and prev_adj > 0 and c_adj > 0) else None
                prev_adj = c_adj

                db.add(
                    DailyPrice(
                        isin=comp.isin,
                        trade_date=row["trade_date"],
                        session_idx=int(idx_i),
                        open_raw=float(row["OPEN_PRICE"]),
                        high_raw=float(row["HIGH_PRICE"]),
                        low_raw=float(row["LOW_PRICE"]),
                        close_raw=float(row["CLOSE_PRICE"]),
                        prev_close_raw=float(row["PREV_CLOSE"]) if pd.notna(row["PREV_CLOSE"]) else None,
                        vwap_raw=float(row["AVG_PRICE"]) if pd.notna(row["AVG_PRICE"]) else None,
                        adj_factor=float(row["adj_factor"]),
                        close_adj=c_adj,
                        traded_qty=int(row["TTL_TRD_QNTY"]),
                        turnover_inr=float(row["TURNOVER_LACS"]) * 1e5,
                        no_of_trades=int(row["NO_OF_TRADES"]) if pd.notna(row["NO_OF_TRADES"]) else None,
                        daily_return=d_ret,
                        log_return=l_ret,
                    )
                )
                db.add(
                    DailyDelivery(
                        isin=comp.isin,
                        trade_date=row["trade_date"],
                        session_idx=int(idx_i),
                        delivery_qty=int(row["DELIV_QTY"]) if pd.notna(row["DELIV_QTY"]) else None,
                        delivery_pct=float(row["DELIV_PER"]) if pd.notna(row["DELIV_PER"]) else None,
                    )
                )

        db.flush()
        quality_reports = run_quality_checks(db, trading_cal)
        quality_map = {q["isin"]: q for q in quality_reports}
        export_company_selection_report(universe_df, ipo_metrics_map, quality_map)
        export_source_manifest(db)
        db.commit()

        return {
            "dataset_version": DATASET_VERSION,
            "universe_size": len(universe_df),
            "featured_count": len(FEATURED_IPOS),
            "trading_sessions": len(trading_cal),
            "quality_reports": quality_reports,
        }


if __name__ == "__main__":
    summary = run_phase1_pipeline()
    print(f"Phase 1 complete: universe={summary['universe_size']}, featured={summary['featured_count']}, sessions={summary['trading_sessions']}")
    for q in summary["quality_reports"]:
        print(
            f"  {q['symbol']:11s} | obs={q['observed_sessions']}/{q['expected_sessions']} "
            f"({q['completeness_pct']}%) | ohlc_err={q['ohlc_violations']} | "
            f"deliv_miss={q['missing_delivery_days']} | mkt_miss={q['missing_benchmark_days']} | "
            f"ca={q['corporate_action_count']} | warns={len(q['warnings'])}"
        )
