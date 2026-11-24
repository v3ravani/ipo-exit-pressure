"""Phase 2 & 3 orchestrator: compute returns, liquidity, proxies, regressions, and validation."""

from __future__ import annotations

import json

import pandas as pd

from ipo_research.analysis.econometrics import run_empirical_suite
from ipo_research.analysis.liquidity import compute_liquidity_series
from ipo_research.analysis.pressure_proxies import compute_pressure_proxies
from ipo_research.analysis.returns import compute_horizon_metrics, compute_listing_metrics
from ipo_research.config import DATASET_VERSION, MODEL_VERSION, PROCESSED_DATA_DIR
from ipo_research.db import SessionLocal
from ipo_research.db.models import (
    IPO,
    Company,
    DailyDelivery,
    DailyPrice,
    IPOAllocation,
    IPOSubscription,
    MarketIndex,
    ModelParameter,
    SectorIndex,
    SellingPressureEstimate,
    SellingPressureInput,
)
from ipo_research.models.counterfactual import (
    fit_structural_model,
    run_three_layer_validation,
)


def run_phase2_and_3() -> dict:
    """Compute all Phase 2 empirical metrics and Phase 3 counterfactual parameters/validation."""
    with SessionLocal() as db:
        companies = db.query(Company).filter_by(is_featured=True).order_by(Company.nse_symbol).all()
        if not companies:
            raise RuntimeError("No featured companies in database. Run Phase 1 pipeline first.")

        mkt_rows = (
            db.query(MarketIndex)
            .filter(MarketIndex.index_name == "Nifty 500")
            .order_by(MarketIndex.trade_date)
            .all()
        )
        mkt_df = pd.DataFrame(
            [{"trade_date": r.trade_date, "close_val": r.close_val, "daily_return": r.daily_return} for r in mkt_rows]
        )

        # Clear computed tables before deterministic reload
        db.query(SellingPressureInput).delete()
        db.query(SellingPressureEstimate).delete()
        db.query(ModelParameter).delete()
        db.flush()

        panel_frames: list[pd.DataFrame] = []
        summary_rows: list[dict] = []

        for comp in companies:
            ipo = db.query(IPO).filter_by(isin=comp.isin).one()
            alloc = db.query(IPOAllocation).filter_by(ipo_id=ipo.id).one()
            sub = db.query(IPOSubscription).filter_by(ipo_id=ipo.id).one()

            p_rows = db.query(DailyPrice).filter_by(isin=comp.isin).order_by(DailyPrice.session_idx).all()
            d_rows = db.query(DailyDelivery).filter_by(isin=comp.isin).order_by(DailyDelivery.session_idx).all()
            sec_rows = (
                db.query(SectorIndex)
                .filter(SectorIndex.index_name == comp.sector_index_name)
                .order_by(SectorIndex.trade_date)
                .all()
            )
            sec_df = pd.DataFrame(
                [{"trade_date": r.trade_date, "daily_return": r.daily_return} for r in sec_rows]
            )

            deliv_map = {r.trade_date: (r.delivery_qty, r.delivery_pct) for r in d_rows}
            p_df = pd.DataFrame(
                [
                    {
                        "isin": comp.isin,
                        "symbol": comp.nse_symbol,
                        "trade_date": r.trade_date,
                        "session_idx": r.session_idx,
                        "open_raw": r.open_raw,
                        "high_raw": r.high_raw,
                        "low_raw": r.low_raw,
                        "close_raw": r.close_raw,
                        "vwap_raw": r.vwap_raw,
                        "adj_factor": r.adj_factor,
                        "close_adj": r.close_adj,
                        "traded_qty": r.traded_qty,
                        "turnover_inr": r.turnover_inr,
                        "no_of_trades": r.no_of_trades,
                        "daily_return": r.daily_return,
                        "log_return": r.log_return,
                        "delivery_qty": deliv_map.get(r.trade_date, (None, None))[0],
                        "delivery_pct": deliv_map.get(r.trade_date, (None, None))[1],
                    }
                    for r in p_rows
                ]
            )

            ret_df, horizons = compute_horizon_metrics(p_df, mkt_df, sec_df, ipo.issue_price)
            total_sh = float(ipo.total_issue_shares or ((ipo.issue_size_cr * 1e7) / ipo.issue_price))
            anc_sh = float(alloc.anchor_shares or (total_sh * (alloc.anchor_pct or 30.0) / 100.0))
            liq_df = compute_liquidity_series(
                ret_df,
                ipo.listing_date,
                total_sh,
                anc_sh,
                ipo.regime_post_apr2022,
            )
            prox_df = compute_pressure_proxies(
                liq_df,
                ipo.listing_date,
                ipo.listing_gain_pct or 0.0,
                alloc.retail_pct or 35.0,
                alloc.nii_pct or 15.0,
                alloc.anchor_pct or 30.0,
                total_sh,
                ipo.regime_post_apr2022,
            )
            prox_df["listing_date"] = ipo.listing_date
            prox_df["issue_size_cr"] = ipo.issue_size_cr
            prox_df["icdr_regulation"] = ipo.icdr_regulation
            panel_frames.append(prox_df)

            # Persist daily pressure inputs & estimates
            for _, row in prox_df.iterrows():
                db.add(
                    SellingPressureInput(
                        isin=comp.isin,
                        trade_date=row["trade_date"],
                        session_idx=int(row["session_idx"]),
                        tradable_float_shares=float(row["tradable_float_shares"]),
                        turnover_to_float=float(row["turnover_to_float"]),
                        amihud_illiq=float(row["amihud_illiq"]) if pd.notna(row["amihud_illiq"]) else None,
                        hl_range_pct=float(row["hl_range_pct"]) if pd.notna(row["hl_range_pct"]) else None,
                        avg_trade_size_inr=float(row["avg_trade_size_inr"]) if pd.notna(row["avg_trade_size_inr"]) else None,
                        is_anchor_unlock_30d=bool(row["is_anchor_unlock_30d"]),
                        is_anchor_unlock_90d=bool(row["is_anchor_unlock_90d"]),
                    )
                )
                db.add(
                    SellingPressureEstimate(
                        isin=comp.isin,
                        trade_date=row["trade_date"],
                        session_idx=int(row["session_idx"]),
                        q_sebi_calibrated=float(row["q_sebi_calibrated"]),
                        q_signed_deliv_shock=float(row["q_signed_deliv_shock"]) if pd.notna(row["q_signed_deliv_shock"]) else None,
                        q_abnormal_turnover=float(row["q_abnormal_turnover"]) if pd.notna(row["q_abnormal_turnover"]) else None,
                        ar_nifty500=float(row["ar_mkt"]) if pd.notna(row["ar_mkt"]) else None,
                        ar_sector=float(row["ar_sector"]) if pd.notna(row["ar_sector"]) else None,
                        model_version=MODEL_VERSION,
                    )
                )

            l_metrics = compute_listing_metrics(
                ipo.issue_price,
                ipo.listing_open or p_df.loc[0, "open_raw"],
                ipo.listing_high or p_df.loc[0, "high_raw"],
                ipo.listing_low or p_df.loc[0, "low_raw"],
                ipo.listing_close or p_df.loc[0, "close_raw"],
                p_df.loc[0, "vwap_raw"],
            )
            w1 = prox_df[prox_df["session_idx"] <= 4]
            summary_rows.append(
                {
                    "isin": comp.isin,
                    "symbol": comp.nse_symbol,
                    "display_name": comp.display_name,
                    "sector": comp.sector,
                    "sector_index": comp.sector_index_name,
                    "listing_date": ipo.listing_date.isoformat(),
                    "icdr_regulation": ipo.icdr_regulation,
                    "issue_price": ipo.issue_price,
                    "issue_size_cr": ipo.issue_size_cr,
                    "fresh_issue_cr": ipo.fresh_issue_cr,
                    "ofs_issue_cr": ipo.ofs_issue_cr,
                    "qib_x": sub.qib_x,
                    "nii_x": sub.nii_x,
                    "retail_x": sub.retail_x,
                    "total_x": sub.total_x,
                    "listing_gain_pct": round(l_metrics["listing_gain_pct"], 2),
                    "listing_open_to_close_pct": round(l_metrics["listing_open_to_close_pct"], 2),
                    "listing_issue_to_close_pct": round(l_metrics["listing_issue_to_close_pct"], 2),
                    "listing_hl_range_pct": round(l_metrics["listing_hl_range_pct"], 2),
                    "w1_abnormal_turnover": round(float(w1["abnormal_turnover"].mean()), 3),
                    "w1_avg_delivery_pct": round(float(w1["delivery_pct"].mean()), 2) if w1["delivery_pct"].notna().any() else None,
                    "median_amihud_illiq": round(float(prox_df["amihud_illiq"].median()), 4),
                    "ret_5_pct": round(horizons[5]["post_listing_return_pct"], 2) if horizons[5]["available"] else None,
                    "ret_30_pct": round(horizons[30]["post_listing_return_pct"], 2) if horizons[30]["available"] else None,
                    "ret_90_pct": round(horizons[90]["post_listing_return_pct"], 2) if horizons[90]["available"] else None,
                    "ret_180_pct": round(horizons[180]["post_listing_return_pct"], 2) if horizons[180]["available"] else None,
                    "ret_252_pct": round(horizons[252]["post_listing_return_pct"], 2) if horizons[252]["available"] else None,
                    "bhar_30_mkt_pct": round(horizons[30]["bhar_mkt_pct"], 2) if horizons[30]["available"] else None,
                    "bhar_90_mkt_pct": round(horizons[90]["bhar_mkt_pct"], 2) if horizons[90]["available"] else None,
                    "bhar_180_mkt_pct": round(horizons[180]["bhar_mkt_pct"], 2) if horizons[180]["available"] else None,
                    "bhar_252_mkt_pct": round(horizons[252]["bhar_mkt_pct"], 2) if horizons[252]["available"] else None,
                    "bhar_90_sector_pct": round(horizons[90]["bhar_sector_pct"], 2) if horizons[90]["available"] else None,
                    "latest_post_listing_return_pct": round(float((prox_df["stock_cum_factor"].iloc[-1] - 1.0) * 100.0), 2),
                    "latest_issue_to_date_return_pct": round(float(prox_df["issue_cum_return_pct"].iloc[-1]), 2),
                    "max_drawdown_pct": round(float(horizons[-1]["max_drawdown_pct"]), 2),
                    "recovery_sessions": horizons[-1]["recovery_sessions"],
                    "observed_sessions": len(prox_df),
                }
            )

        full_panel = pd.concat(panel_frames, ignore_index=True)
        summary_df = pd.DataFrame(summary_rows)
        summary_df.to_csv(PROCESSED_DATA_DIR / "company_summary.csv", index=False)
        full_panel.to_csv(PROCESSED_DATA_DIR / "daily_research_panel.csv", index=False)

        empirical = run_empirical_suite(full_panel, summary_df)

        # Phase 3: Fit structural models & run 3-layer validation
        m_struct = fit_structural_model(full_panel, spec_name="pooled_liquidity_interacted")
        m_base = fit_structural_model(full_panel, spec_name="market_adjusted_baseline")
        validation = run_three_layer_validation(full_panel)

        for m_obj in [m_struct, m_base]:
            db.add(
                ModelParameter(
                    model_version=m_obj.model_version,
                    specification_name=m_obj.spec_name,
                    dataset_version=DATASET_VERSION,
                    parameter_json=json.dumps(
                        {
                            "alpha_0": m_obj.alpha_0,
                            "beta_mkt": m_obj.beta_mkt,
                            "beta_sec_spread": m_obj.beta_sec_spread,
                            "lambda_0": m_obj.lambda_0,
                            "lambda_illiq": m_obj.lambda_illiq,
                            "theta_reversal": m_obj.theta_reversal,
                            "residual_std": m_obj.residual_std,
                            "n_obs": m_obj.n_obs,
                            "n_firms": m_obj.n_firms,
                            "firm_alpha": m_obj.firm_alpha,
                        }
                    ),
                    validation_json=json.dumps(validation),
                )
            )
        db.commit()

        (PROCESSED_DATA_DIR / "validation_report.json").write_text(
            json.dumps(validation, indent=2), encoding="utf-8"
        )
        return {
            "n_companies": len(summary_df),
            "n_panel_rows": len(full_panel),
            "empirical": empirical,
            "validation": validation,
        }


if __name__ == "__main__":
    out = run_phase2_and_3()
    print(f"Phase 2 & 3 complete: companies={out['n_companies']}, panel_rows={out['n_panel_rows']}")
    print("Layer A CV:", out["validation"]["layer_a_return_prediction"])
    print("Layer B Stability:", out["validation"]["layer_b_parameter_stability"])
    print("Layer C Sensitivity:", out["validation"]["layer_c_counterfactual_robustness"])
