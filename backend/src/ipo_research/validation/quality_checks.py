"""Automated financial and structural data-quality checks (PRD §4.9 & §10.2)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from ipo_research.config import DATASET_VERSION, MANIFESTS_DIR
from ipo_research.db.models import (
    Company,
    CorporateAction,
    DailyDelivery,
    DailyPrice,
    DataQualityReport,
    IPO,
    MarketIndex,
)


def run_quality_checks(
    db: Session,
    trading_calendar: list[dt.date],
) -> list[dict]:
    """Validate every featured company's daily series and persist DataQualityReport."""
    companies = db.query(Company).filter_by(is_featured=True).order_by(Company.nse_symbol).all()
    mkt_dates = {
        r[0]
        for r in db.query(MarketIndex.trade_date)
        .filter(MarketIndex.index_name == "Nifty 500")
        .all()
    }
    reports: list[dict] = []

    for comp in companies:
        ipo = db.query(IPO).filter_by(isin=comp.isin).one()
        prices = (
            db.query(DailyPrice)
            .filter_by(isin=comp.isin)
            .order_by(DailyPrice.trade_date)
            .all()
        )
        delivs = (
            db.query(DailyDelivery)
            .filter_by(isin=comp.isin)
            .order_by(DailyDelivery.trade_date)
            .all()
        )
        ca_count = db.query(CorporateAction).filter_by(isin=comp.isin).count()

        expected_dates = [d for d in trading_calendar if d >= ipo.listing_date]
        observed_dates = [p.trade_date for p in prices]
        dup_count = len(observed_dates) - len(set(observed_dates))

        ohlc_violations = 0
        neg_values = 0
        warnings: list[str] = []

        prev_adj = None
        for p in prices:
            if (
                p.low_raw > p.high_raw
                or p.open_raw < p.low_raw
                or p.open_raw > p.high_raw
                or p.close_raw < p.low_raw
                or p.close_raw > p.high_raw
            ):
                ohlc_violations += 1
            if p.close_raw <= 0 or p.traded_qty < 0 or p.turnover_inr < 0:
                neg_values += 1
            if prev_adj is not None and prev_adj > 0:
                ret = (p.close_adj - prev_adj) / prev_adj
                if abs(ret) > 0.35:
                    warnings.append(
                        f"Large adjusted daily move {ret*100:.1f}% on {p.trade_date.isoformat()} "
                        f"(raw {p.prev_close_raw} -> {p.close_raw}, adj_factor={p.adj_factor:.4f})"
                    )
            prev_adj = p.close_adj

        missing_deliv = sum(1 for d in delivs if d.delivery_qty is None) + max(
            0, len(prices) - len(delivs)
        )
        missing_mkt = sum(1 for d in observed_dates if d not in mkt_dates)
        expected_n = len(expected_dates)
        observed_n = len(set(observed_dates))
        completeness = (observed_n / expected_n * 100.0) if expected_n > 0 else 0.0

        missing_dates = sorted(set(expected_dates) - set(observed_dates))
        if missing_dates:
            warnings.append(
                f"{len(missing_dates)} calendar session(s) absent from equity bhavcopy "
                f"(e.g., {', '.join(d.isoformat() for d in missing_dates[:3])})."
            )
        if missing_deliv > 0:
            warnings.append(f"{missing_deliv} session(s) missing NSE deliverable quantity.")

        report = db.query(DataQualityReport).filter_by(isin=comp.isin).one_or_none()
        if report is None:
            report = DataQualityReport(isin=comp.isin, dataset_version=DATASET_VERSION, expected_sessions=expected_n, observed_sessions=observed_n, completeness_pct=completeness)
            db.add(report)
        report.dataset_version = DATASET_VERSION
        report.expected_sessions = expected_n
        report.observed_sessions = observed_n
        report.completeness_pct = round(completeness, 2)
        report.duplicate_rows = dup_count
        report.ohlc_violations = ohlc_violations
        report.negative_values = neg_values
        report.missing_delivery_days = missing_deliv
        report.missing_benchmark_days = missing_mkt
        report.corporate_action_count = ca_count
        report.warnings_json = json.dumps(warnings)
        db.flush()

        reports.append(
            {
                "isin": comp.isin,
                "symbol": comp.nse_symbol,
                "expected_sessions": expected_n,
                "observed_sessions": observed_n,
                "completeness_pct": round(completeness, 2),
                "duplicate_rows": dup_count,
                "ohlc_violations": ohlc_violations,
                "negative_values": neg_values,
                "missing_delivery_days": missing_deliv,
                "missing_benchmark_days": missing_mkt,
                "corporate_action_count": ca_count,
                "warnings": warnings,
            }
        )

    out_path = MANIFESTS_DIR / "data_quality_report.json"
    out_path.write_text(json.dumps(reports, indent=2), encoding="utf-8")
    return reports
