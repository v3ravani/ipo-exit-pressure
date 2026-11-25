"""FastAPI backend owning all financial calculations, provenance, and simulation endpoints."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Annotated

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from ipo_research.api.schemas import SimulationRequest
from ipo_research.config import (
    DATASET_VERSION,
    LOGOS_DIR,
    MANIFESTS_DIR,
    MODEL_VERSION,
    PROCESSED_DATA_DIR,
    RESEARCH_DIR,
)
from ipo_research.db import get_db, init_db
from ipo_research.db.models import (
    IPO,
    Company,
    CorporateAction,
    DailyPrice,
    DataQualityReport,
    FinancialStatement,
    IPOAllocation,
    IPOSubscription,
    ModelParameter,
    SimulationRun,
)
from ipo_research.models.counterfactual import StructuralImpactModel, simulate_counterfactual

app = FastAPI(
    title="Beyond Listing-Day Gains — Research API",
    version="0.1.0",
    description="Empirical Indian mainboard IPO exit pressure and counterfactual valuation API.",
)
init_db()

_cors_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _cors_origins if o.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

if LOGOS_DIR.exists():
    app.mount("/assets/logos", StaticFiles(directory=str(LOGOS_DIR)), name="logos")


@lru_cache(maxsize=4)
def _cached_summary_df(mtime: float) -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DATA_DIR / "company_summary.csv")


def _load_summary_df() -> pd.DataFrame:
    p = PROCESSED_DATA_DIR / "company_summary.csv"
    if not p.exists():
        raise HTTPException(status_code=503, detail="Research dataset has not been built yet.")
    return _cached_summary_df(p.stat().st_mtime)


@lru_cache(maxsize=4)
def _cached_panel_df(mtime: float) -> pd.DataFrame:
    df = pd.read_csv(PROCESSED_DATA_DIR / "daily_research_panel.csv")
    df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.date
    return df


def _load_panel_df() -> pd.DataFrame:
    p = PROCESSED_DATA_DIR / "daily_research_panel.csv"
    if not p.exists():
        raise HTTPException(status_code=503, detail="Daily research panel not found.")
    return _cached_panel_df(p.stat().st_mtime)


def _load_model(db: Session, spec_name: str = "pooled_liquidity_interacted") -> StructuralImpactModel:
    mp = (
        db.query(ModelParameter)
        .filter_by(specification_name=spec_name)
        .order_by(ModelParameter.id.desc())
        .first()
    )
    if mp is None:
        raise HTTPException(status_code=503, detail=f"Model parameters for '{spec_name}' unavailable.")
    p = json.loads(mp.parameter_json)
    return StructuralImpactModel(
        model_version=mp.model_version,
        spec_name=mp.specification_name,
        alpha_0=p["alpha_0"],
        beta_mkt=p["beta_mkt"],
        beta_sec_spread=p["beta_sec_spread"],
        lambda_0=p["lambda_0"],
        lambda_illiq=p["lambda_illiq"],
        theta_reversal=p["theta_reversal"],
        residual_std=p["residual_std"],
        n_obs=p["n_obs"],
        n_firms=p["n_firms"],
        firm_alpha=p.get("firm_alpha", {}),
    )


DbSession = Annotated[Session, Depends(get_db)]


@app.get("/api/health")
def health(db: DbSession) -> dict:
    """Service and dataset health check."""
    return {
        "status": "ok",
        "dataset_version": DATASET_VERSION,
        "model_version": MODEL_VERSION,
        "featured_companies": db.query(Company).filter_by(is_featured=True).count(),
        "daily_price_rows": db.query(DailyPrice).count(),
    }


@app.get("/api/overview")
def get_overview(db: DbSession) -> dict:
    """Aggregate research KPIs and 6 validated overview charts (PRD §5.5)."""
    s_df = _load_summary_df()
    panel_df = _load_panel_df()
    q_reports = db.query(DataQualityReport).all()
    avg_comp = round(float(np.mean([q.completeness_pct for q in q_reports])), 2) if q_reports else 0.0

    universe_csv = MANIFESTS_DIR / "eligible_mainboard_universe.csv"
    universe_n = len(pd.read_csv(universe_csv)) if universe_csv.exists() else len(s_df)

    min_dt = str(panel_df["trade_date"].min())
    max_dt = str(panel_df["trade_date"].max())

    bhar90 = s_df["bhar_90_mkt_pct"].dropna()
    pos_90 = int((bhar90 > 0).sum())
    neg_90 = int((bhar90 <= 0).sum())

    # Chart 2 & Chart 5: Median / Equal-weight normalized cumulative trajectories (Session 0..180)
    sub_traj = panel_df[panel_df["session_idx"] <= 180].copy()
    traj_agg = (
        sub_traj.groupby("session_idx", as_index=False)
        .agg(
            median_stock_idx=("stock_cum_factor", lambda s: round(float((s.median() - 1.0) * 100.0), 2)),
            mean_stock_idx=("stock_cum_factor", lambda s: round(float((s.mean() - 1.0) * 100.0), 2)),
            median_mkt_idx=("mkt_cum_factor", lambda s: round(float((s.median() - 1.0) * 100.0), 2)),
            median_bhar_pct=("bhar_mkt", lambda s: round(float(s.median() * 100.0), 2)),
            mean_q_sebi=("q_sebi_calibrated", lambda s: round(float(s.mean() * 100.0), 4)),
            median_abn_to=("abnormal_turnover", lambda s: round(float(s.median()), 3)),
            active_ipos=("isin", "nunique"),
        )
    )

    # Chart 3: Sector comparison (median 30d & 90d BHAR)
    sec_agg = (
        s_df.groupby("sector", as_index=False)
        .agg(
            count=("symbol", "count"),
            median_lg_pct=("listing_gain_pct", "median"),
            median_bhar30_pct=("bhar_30_mkt_pct", "median"),
            median_bhar90_pct=("bhar_90_mkt_pct", "median"),
            median_bhar180_pct=("bhar_180_mkt_pct", "median"),
        )
        .sort_values("median_bhar90_pct", ascending=False)
    )

    return {
        "kpis": {
            "universe_screened": universe_n,
            "featured_companies": len(s_df),
            "observation_period": f"{min_dt} to {max_dt}",
            "median_listing_gain_pct": round(float(s_df["listing_gain_pct"].median()), 2),
            "mean_listing_gain_pct": round(float(s_df["listing_gain_pct"].mean()), 2),
            "median_bhar_30_pct": round(float(s_df["bhar_30_mkt_pct"].median()), 2),
            "median_bhar_90_pct": round(float(bhar90.median()), 2),
            "positive_aftermarket_90d": pos_90,
            "negative_aftermarket_90d": neg_90,
            "dataset_completeness_pct": avg_comp,
        },
        "listing_distribution": s_df[
            ["symbol", "display_name", "sector", "listing_gain_pct", "listing_open_to_close_pct", "issue_size_cr"]
        ]
        .sort_values("listing_gain_pct", ascending=False)
        .to_dict(orient="records"),
        "cumulative_trajectories": traj_agg.to_dict(orient="records"),
        "sector_comparison": sec_agg.round(2).to_dict(orient="records"),
        "listing_vs_aftermarket": s_df[
            [
                "symbol",
                "display_name",
                "sector",
                "listing_gain_pct",
                "bhar_30_mkt_pct",
                "bhar_90_mkt_pct",
                "bhar_180_mkt_pct",
                "retail_x",
                "issue_size_cr",
                "w1_abnormal_turnover",
            ]
        ].to_dict(orient="records"),
        "pressure_profile": traj_agg[traj_agg["session_idx"] <= 95][
            ["session_idx", "mean_q_sebi", "median_abn_to", "active_ipos"]
        ].to_dict(orient="records"),
    }


@app.get("/api/universe")
def get_universe(db: DbSession) -> dict:
    """Return full featured IPO universe table with logos and completeness metrics."""
    s_df = _load_summary_df()
    comp_map = {c.isin: c for c in db.query(Company).filter_by(is_featured=True).all()}
    q_map = {q.isin: q for q in db.query(DataQualityReport).all()}

    records = []
    for _, row in s_df.iterrows():
        isin = row["isin"]
        c = comp_map.get(isin)
        q = q_map.get(isin)
        rec = {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items()}
        rec["logo_url"] = f"/{c.logo_path}" if (c and c.logo_path) else None
        rec["logo_status"] = c.logo_status if c else "fallback_monogram"
        rec["completeness_pct"] = q.completeness_pct if q else None
        rec["listing_year"] = int(str(row["listing_date"])[:4])
        records.append(rec)

    return {
        "dataset_version": DATASET_VERSION,
        "count": len(records),
        "companies": records,
    }


@app.get("/api/companies/{symbol}")
def get_company_detail(symbol: str, db: DbSession) -> dict:
    """Return complete company research payload for Sections A-H (PRD §5.7)."""
    sym_u = symbol.upper().strip()
    comp = db.query(Company).filter_by(nse_symbol=sym_u, is_featured=True).one_or_none()
    if comp is None:
        raise HTTPException(status_code=404, detail=f"Company '{symbol}' not found.")

    ipo = db.query(IPO).filter_by(isin=comp.isin).one()
    alloc = db.query(IPOAllocation).filter_by(ipo_id=ipo.id).one()
    sub = db.query(IPOSubscription).filter_by(ipo_id=ipo.id).one()
    q_rep = db.query(DataQualityReport).filter_by(isin=comp.isin).one_or_none()
    fins = db.query(FinancialStatement).filter_by(isin=comp.isin).all()
    cas = db.query(CorporateAction).filter_by(isin=comp.isin).order_by(CorporateAction.ex_date).all()

    panel_df = _load_panel_df()
    c_df = panel_df[panel_df["isin"] == comp.isin].sort_values("session_idx").reset_index(drop=True)
    s_df = _load_summary_df()
    summ_row = s_df[s_df["isin"] == comp.isin].iloc[0].to_dict()
    summ_row = {k: (None if pd.isna(v) else v) for k, v in summ_row.items()}

    # Default counterfactual scenarios (Observed, Reduced -50%, Increased +50%)
    model = _load_model(db, "pooled_liquidity_interacted")
    horizon = min(120, int(c_df["session_idx"].max()))
    cf_reduced = simulate_counterfactual(
        c_df, model, isin=comp.isin, horizon_sessions=horizon, pressure_multiplier=0.5, n_bootstrap=250
    )
    cf_increased = simulate_counterfactual(
        c_df, model, isin=comp.isin, horizon_sessions=horizon, pressure_multiplier=1.5, n_bootstrap=250
    )

    # Merge Nifty 500 & Sector index normalized values for Section C chart
    daily_records = []
    for _, r in c_df.iterrows():
        daily_records.append(
            {
                "session_idx": int(r["session_idx"]),
                "trade_date": r["trade_date"].isoformat(),
                "open_raw": round(float(r["open_raw"]), 2),
                "high_raw": round(float(r["high_raw"]), 2),
                "low_raw": round(float(r["low_raw"]), 2),
                "close_raw": round(float(r["close_raw"]), 2),
                "close_adj": round(float(r["close_adj"]), 2),
                "traded_qty": int(r["traded_qty"]),
                "turnover_cr": round(float(r["turnover_inr"]) / 1e7, 3),
                "no_of_trades": int(r["no_of_trades"]) if pd.notna(r["no_of_trades"]) else None,
                "delivery_qty": int(r["delivery_qty"]) if pd.notna(r["delivery_qty"]) else None,
                "delivery_pct": round(float(r["delivery_pct"]), 2) if pd.notna(r["delivery_pct"]) else None,
                "daily_return_pct": round(float(r["daily_return"] * 100.0), 3) if pd.notna(r["daily_return"]) else None,
                "ar_mkt_pct": round(float(r["ar_mkt"] * 100.0), 3) if pd.notna(r["ar_mkt"]) else None,
                "car_mkt_pct": round(float(r["car_mkt"] * 100.0), 2),
                "bhar_mkt_pct": round(float(r["bhar_mkt"] * 100.0), 2),
                "stock_idx_100": round(float(r["stock_cum_factor"] * 100.0), 2),
                "mkt_idx_100": round(float(r["mkt_cum_factor"] * 100.0), 2),
                "sector_idx_100": round(float(r["sector_cum_factor"] * 100.0), 2),
                "rolling_vol_20d_pct": round(float(r["rolling_vol_20d_pct"]), 2) if pd.notna(r["rolling_vol_20d_pct"]) else None,
                "drawdown_pct": round(float(r["drawdown_pct"]), 2),
                "amihud_illiq": round(float(r["amihud_illiq"]), 4) if pd.notna(r["amihud_illiq"]) else None,
                "turnover_to_float": round(float(r["turnover_to_float"]), 4),
                "abnormal_turnover": round(float(r["abnormal_turnover"]), 3),
                "q_sebi_calibrated": round(float(r["q_sebi_calibrated"]), 5),
                "q_signed_deliv_shock": round(float(r["q_signed_deliv_shock"]), 5) if pd.notna(r["q_signed_deliv_shock"]) else None,
                "is_anchor_unlock_30d": bool(r["is_anchor_unlock_30d"]),
                "is_anchor_unlock_90d": bool(r["is_anchor_unlock_90d"]),
            }
        )

    return {
        "header": {
            "isin": comp.isin,
            "symbol": comp.nse_symbol,
            "legal_name": comp.legal_name,
            "display_name": comp.display_name,
            "sector": comp.sector,
            "industry": comp.industry,
            "sector_index_name": comp.sector_index_name,
            "exchange": ipo.exchange,
            "listing_date": ipo.listing_date.isoformat(),
            "issue_price": ipo.issue_price,
            "logo_url": f"/{comp.logo_path}" if comp.logo_path else None,
            "logo_status": comp.logo_status,
            "website_url": comp.website_url,
        },
        "overview": {
            "business_description": comp.business_description,
            "inclusion_reason": comp.inclusion_reason,
            "icdr_regulation": ipo.icdr_regulation,
            "regime_post_apr2022": ipo.regime_post_apr2022,
        },
        "ipo_info": {
            "ipo_open_date": ipo.ipo_open_date.isoformat() if ipo.ipo_open_date else None,
            "ipo_close_date": ipo.ipo_close_date.isoformat() if ipo.ipo_close_date else None,
            "allotment_date": ipo.allotment_date.isoformat() if ipo.allotment_date else None,
            "price_band_low": ipo.price_band_low,
            "price_band_high": ipo.price_band_high,
            "issue_price": ipo.issue_price,
            "face_value": ipo.face_value,
            "lot_size": ipo.lot_size,
            "issue_size_cr": ipo.issue_size_cr,
            "fresh_issue_cr": ipo.fresh_issue_cr,
            "ofs_issue_cr": ipo.ofs_issue_cr,
            "total_issue_shares": ipo.total_issue_shares,
            "post_issue_shares": ipo.post_issue_shares,
            "allocation": {
                "anchor_pct": alloc.anchor_pct,
                "qib_ex_anchor_pct": alloc.qib_ex_anchor_pct,
                "nii_pct": alloc.nii_pct,
                "retail_pct": alloc.retail_pct,
                "source_note": alloc.source_note,
            },
            "subscription": {
                "qib_x": sub.qib_x,
                "nii_x": sub.nii_x,
                "retail_x": sub.retail_x,
                "employee_x": sub.employee_x,
                "total_x": sub.total_x,
            },
        },
        "summary_metrics": summ_row,
        "daily_series": daily_records,
        "financial_statements": [
            {
                "period_label": f.period_label,
                "basis": f.basis,
                "revenue_cr": f.revenue_cr,
                "ebitda_cr": f.ebitda_cr,
                "pat_cr": f.pat_cr,
                "borrowings_cr": f.borrowings_cr,
                "total_assets_cr": f.total_assets_cr,
                "net_worth_cr": f.net_worth_cr,
                "eps": f.eps,
                "roe_pct": f.roe_pct,
                "roce_pct": f.roce_pct,
                "promoter_holding_pct": f.promoter_holding_pct,
                "fii_holding_pct": f.fii_holding_pct,
                "dii_holding_pct": f.dii_holding_pct,
                "public_holding_pct": f.public_holding_pct,
            }
            for f in fins
        ],
        "corporate_actions": [
            {
                "ex_date": ca.ex_date.isoformat(),
                "action_type": ca.action_type,
                "ratio_or_amount": ca.ratio_or_amount,
                "description": ca.description,
            }
            for ca in cas
        ],
        "counterfactual_preview": {
            "horizon_sessions": horizon,
            "model_version": model.model_version,
            "spec_name": model.spec_name,
            "reduced_50pct": cf_reduced,
            "increased_50pct": cf_increased,
        },
        "diagnostics": {
            "quality_report": {
                "expected_sessions": q_rep.expected_sessions if q_rep else None,
                "observed_sessions": q_rep.observed_sessions if q_rep else None,
                "completeness_pct": q_rep.completeness_pct if q_rep else None,
                "ohlc_violations": q_rep.ohlc_violations if q_rep else None,
                "missing_delivery_days": q_rep.missing_delivery_days if q_rep else None,
                "warnings": json.loads(q_rep.warnings_json) if q_rep else [],
            },
            "model_params": {
                "alpha_0": model.alpha_0,
                "beta_mkt": model.beta_mkt,
                "beta_sec_spread": model.beta_sec_spread,
                "lambda_0": model.lambda_0,
                "lambda_illiq": model.lambda_illiq,
                "theta_reversal": model.theta_reversal,
                "n_obs": model.n_obs,
            },
        },
        "sources": [
            {"label": "NSE Daily Equity & Delivery Archive (sec_bhavdata_full)", "url": "https://nsearchives.nseindia.com/"},
            {"label": "NSE Primary Offer Record (Chittorgarh)", "url": ipo.source_url},
            {"label": "Subscription & Offer Summary (Groww)", "url": sub.source_url},
            {"label": "Financial Statements (Screener)", "url": fins[0].source_note if fins else None},
        ],
    }


@app.post("/api/simulate")
def run_simulation(req: SimulationRequest, db: DbSession) -> dict:
    """Execute reproducible Simulation Lab counterfactual and persist SimulationRun."""
    sym_u = req.symbol.upper().strip()
    comp = db.query(Company).filter_by(nse_symbol=sym_u, is_featured=True).one_or_none()
    if comp is None:
        raise HTTPException(status_code=404, detail=f"Company '{req.symbol}' not found.")

    panel_df = _load_panel_df()
    c_df = panel_df[panel_df["isin"] == comp.isin].sort_values("session_idx").reset_index(drop=True)
    max_sess = int(c_df["session_idx"].max())
    eff_horizon = min(req.horizon_sessions, max_sess)
    if eff_horizon < 10:
        raise HTTPException(status_code=400, detail="Insufficient sessions for requested horizon.")

    model = _load_model(db, req.model_spec)

    # Always compute 3 comparable scenarios + user-defined scenario from the exact same engine
    user_sim = simulate_counterfactual(
        c_df,
        model,
        isin=comp.isin,
        horizon_sessions=eff_horizon,
        pressure_multiplier=req.pressure_multiplier,
        pressure_duration_sessions=req.pressure_duration_sessions,
        liquidity_sensitivity_mult=req.liquidity_sensitivity_mult,
        n_bootstrap=req.n_bootstrap,
    )
    reduced_sim = simulate_counterfactual(
        c_df,
        model,
        isin=comp.isin,
        horizon_sessions=eff_horizon,
        pressure_multiplier=0.5,
        pressure_duration_sessions=req.pressure_duration_sessions,
        liquidity_sensitivity_mult=req.liquidity_sensitivity_mult,
        n_bootstrap=req.n_bootstrap,
    )
    increased_sim = simulate_counterfactual(
        c_df,
        model,
        isin=comp.isin,
        horizon_sessions=eff_horizon,
        pressure_multiplier=1.5,
        pressure_duration_sessions=req.pressure_duration_sessions,
        liquidity_sensitivity_mult=req.liquidity_sensitivity_mult,
        n_bootstrap=req.n_bootstrap,
    )

    # Merge trajectories for single interactive chart consumption
    merged = []
    for i, u_pt in enumerate(user_sim["series"]):
        r_pt = reduced_sim["series"][i]
        inc_pt = increased_sim["series"][i]
        merged.append(
            {
                **u_pt,
                "reduced_50pct_price": r_pt["counterfactual_price"],
                "increased_50pct_price": inc_pt["counterfactual_price"],
            }
        )

    scenario_table = [
        {
            "scenario": "Observed Historical",
            "assumed_pressure_mult": 1.0,
            "terminal_price": user_sim["terminal_observed_price"],
            "diff_from_observed_inr": 0.0,
            "diff_pct": 0.0,
            "ci_low_90": user_sim["terminal_observed_price"],
            "ci_high_90": user_sim["terminal_observed_price"],
        },
        {
            "scenario": "Reduced Pressure (-50%)",
            "assumed_pressure_mult": 0.5,
            "terminal_price": reduced_sim["terminal_counterfactual_price"],
            "diff_from_observed_inr": reduced_sim["terminal_diff_inr"],
            "diff_pct": reduced_sim["terminal_diff_pct"],
            "ci_low_90": reduced_sim["terminal_ci_low_90"],
            "ci_high_90": reduced_sim["terminal_ci_high_90"],
        },
        {
            "scenario": "Increased Pressure (+50%)",
            "assumed_pressure_mult": 1.5,
            "terminal_price": increased_sim["terminal_counterfactual_price"],
            "diff_from_observed_inr": increased_sim["terminal_diff_inr"],
            "diff_pct": increased_sim["terminal_diff_pct"],
            "ci_low_90": increased_sim["terminal_ci_low_90"],
            "ci_high_90": increased_sim["terminal_ci_high_90"],
        },
        {
            "scenario": f"User Scenario ({req.pressure_multiplier:.2f}x)",
            "assumed_pressure_mult": req.pressure_multiplier,
            "terminal_price": user_sim["terminal_counterfactual_price"],
            "diff_from_observed_inr": user_sim["terminal_diff_inr"],
            "diff_pct": user_sim["terminal_diff_pct"],
            "ci_low_90": user_sim["terminal_ci_low_90"],
            "ci_high_90": user_sim["terminal_ci_high_90"],
        },
    ]

    payload = {
        "run_id": user_sim["run_id"],
        "symbol": comp.nse_symbol,
        "display_name": comp.display_name,
        "isin": comp.isin,
        "dataset_version": DATASET_VERSION,
        "model_version": model.model_version,
        "spec_name": model.spec_name,
        "parameters": req.model_dump(),
        "effective_horizon": eff_horizon,
        "explainability": {
            "equation": "r_{i,t} = alpha_i + beta_m * r_{m,t} + beta_s * (r_{s,t} - r_{m,t}) - (lambda_0 + lambda_1 * ILLIQ_{i,t-1}) * Q_{i,t} + theta * Q_{i,t-1} + eps_{i,t}",
            "estimated_params": {
                "beta_mkt": round(model.beta_mkt, 4),
                "beta_sec_spread": round(model.beta_sec_spread, 4),
                "lambda_0": round(model.lambda_0, 5),
                "lambda_illiq": round(model.lambda_illiq, 5),
                "theta_reversal": round(model.theta_reversal, 5),
                "residual_std": round(model.residual_std, 5),
                "n_obs": model.n_obs,
            },
            "disclaimer": (
                "Counterfactual trajectories are conditional structural scenario projections derived from "
                "SEBI-calibrated supply proxies and estimated panel sensitivity; they are not observed historical prices."
            ),
        },
        "scenario_table": scenario_table,
        "series": merged,
    }

    existing_run = db.query(SimulationRun).filter_by(run_id=user_sim["run_id"]).one_or_none()
    if existing_run is None:
        db.add(
            SimulationRun(
                run_id=user_sim["run_id"],
                isin=comp.isin,
                dataset_version=DATASET_VERSION,
                model_version=model.model_version,
                parameters_json=json.dumps(req.model_dump()),
                results_json=json.dumps(payload),
            )
        )
        db.commit()
    return payload


@app.get("/api/simulations/{run_id}")
def get_saved_simulation(run_id: str, db: DbSession) -> dict:
    """Reproduce a saved simulation run by run_id (PRD §5.8)."""
    run = db.query(SimulationRun).filter_by(run_id=run_id).one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Simulation run not found.")
    return json.loads(run.results_json)


@app.get("/api/methodology")
def get_methodology() -> dict:
    """Return empirical test outputs, 3-layer validation report, and model specs."""
    emp_path = PROCESSED_DATA_DIR / "empirical_results.json"
    val_path = PROCESSED_DATA_DIR / "validation_report.json"
    empirical = json.loads(emp_path.read_text(encoding="utf-8")) if emp_path.exists() else {}
    validation = json.loads(val_path.read_text(encoding="utf-8")) if val_path.exists() else {}
    return {
        "dataset_version": DATASET_VERSION,
        "model_version": MODEL_VERSION,
        "empirical_results": empirical,
        "validation_report": validation,
    }


@app.get("/api/sources")
def get_sources(db: DbSession) -> dict:
    """Return complete provenance, selection, logo, and data-quality manifests (PRD §5.10)."""
    src_path = MANIFESTS_DIR / "source_manifest.json"
    logo_path = MANIFESTS_DIR / "logo_manifest.json"
    qual_path = MANIFESTS_DIR / "data_quality_report.json"
    sel_path = MANIFESTS_DIR / "company_selection_report.csv"

    sources = json.loads(src_path.read_text(encoding="utf-8")) if src_path.exists() else []
    logos = json.loads(logo_path.read_text(encoding="utf-8")) if logo_path.exists() else []
    quality = json.loads(qual_path.read_text(encoding="utf-8")) if qual_path.exists() else []
    selection = []
    if sel_path.exists():
        sel_df = pd.read_csv(sel_path)
        sel_df = sel_df[sel_df["inclusion_status"] == "INCLUDED"]
        selection = [{k: (None if pd.isna(v) else v) for k, v in r.items()} for r in sel_df.to_dict(orient="records")]

    return {
        "dataset_version": DATASET_VERSION,
        "source_manifest": sources,
        "logo_manifest": logos,
        "data_quality_reports": quality,
        "selection_summary": selection,
    }


@app.get("/api/paper")
def get_paper_info() -> dict:
    """Return research paper metadata, bib entries, and PDF availability (PRD §5.11)."""
    pdf_path = RESEARCH_DIR / "paper" / "beyond_listing_day_gains.pdf"
    bib_path = RESEARCH_DIR / "literature" / "verified_references.bib"
    emp_path = PROCESSED_DATA_DIR / "empirical_results.json"
    return {
        "title": "Beyond Listing-Day Gains: Retail IPO Selling Behaviour and Long-Term Stock Performance in India",
        "framework": "IPO Exit Pressure & Counterfactual Valuation Model",
        "author": "Viraj Ravani",
        "version": "1.0.0",
        "pdf_available": pdf_path.exists(),
        "pdf_url": "/api/paper/pdf" if pdf_path.exists() else None,
        "latex_location": "research/paper/",
        "bibliography_entries_count": bib_path.read_text(encoding="utf-8").count("@") if bib_path.exists() else 0,
        "empirical_ready": emp_path.exists(),
    }


@app.get("/api/paper/pdf")
def download_paper_pdf(download: bool = False):
    """Serve compiled LaTeX research paper PDF inline or as attachment."""
    pdf_path = RESEARCH_DIR / "paper" / "beyond_listing_day_gains.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Compiled research paper PDF not yet generated.")
    disposition = "attachment" if download else "inline"
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename="beyond_listing_day_gains.pdf",
        content_disposition_type=disposition,
    )
