"""Empirical panel, cross-sectional, event-window, and diagnostic econometrics (Phase 2)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson

from ipo_research.config import PROCESSED_DATA_DIR


def _fit_panel_fe_clustered(
    df: pd.DataFrame,
    y_col: str,
    x_cols: list[str],
    entity_col: str = "isin",
) -> dict:
    """Fit OLS with entity fixed effects and firm-clustered standard errors."""
    cols = [y_col, entity_col, *x_cols]
    sub = df[cols].dropna().copy()
    if len(sub) < len(x_cols) + 15:
        return {"error": f"Insufficient observations ({len(sub)})", "n_obs": len(sub)}

    dummies = pd.get_dummies(sub[entity_col], prefix="fe", drop_first=True, dtype=float)
    X = pd.concat([sub[x_cols].astype(float), dummies], axis=1)
    X = sm.add_constant(X, has_constant="add")
    y = sub[y_col].astype(float)

    model = sm.OLS(y, X)
    res = model.fit(cov_type="cluster", cov_kwds={"groups": sub[entity_col]})

    # Compute VIF strictly across substantive regressors (excluding FE dummies)
    X_subst = sm.add_constant(sub[x_cols].astype(float), has_constant="add")
    vifs = {}
    if len(x_cols) >= 2:
        for i, col in enumerate(x_cols, start=1):
            try:
                vifs[col] = round(float(variance_inflation_factor(X_subst.to_numpy(), i)), 3)
            except Exception:  # noqa: BLE001
                vifs[col] = None

    params = {}
    for col in x_cols:
        params[col] = {
            "coef": float(res.params[col]),
            "se_cluster": float(res.bse[col]),
            "t_stat": float(res.tvalues[col]),
            "p_value": float(res.pvalues[col]),
        }

    resid = res.resid.to_numpy()
    jb_stat, jb_p = stats.jarque_bera(resid)
    return {
        "n_obs": int(res.nobs),
        "n_firms": int(sub[entity_col].nunique()),
        "r2": float(res.rsquared),
        "r2_adj": float(res.rsquared_adj),
        "aic": float(res.aic),
        "bic": float(res.bic),
        "durbin_watson": float(durbin_watson(resid)),
        "jarque_bera_stat": float(jb_stat),
        "jarque_bera_p": float(jb_p),
        "vifs": vifs,
        "coefficients": params,
    }


def _fit_cross_section_hc3(df: pd.DataFrame, y_col: str, x_cols: list[str]) -> dict:
    """Fit cross-sectional OLS with HC3 heteroskedasticity-robust standard errors."""
    sub = df[[y_col, *x_cols]].dropna().copy()
    if len(sub) < len(x_cols) + 4:
        return {"error": f"Insufficient cross-sectional observations ({len(sub)})", "n_obs": len(sub)}
    X = sm.add_constant(sub[x_cols].astype(float), has_constant="add")
    y = sub[y_col].astype(float)
    res = sm.OLS(y, X).fit(cov_type="HC3")
    params = {
        col: {
            "coef": float(res.params[col]),
            "se_hc3": float(res.bse[col]),
            "t_stat": float(res.tvalues[col]),
            "p_value": float(res.pvalues[col]),
        }
        for col in ["const", *x_cols]
        if col in res.params
    }
    return {
        "n_obs": int(res.nobs),
        "r2": float(res.rsquared),
        "r2_adj": float(res.rsquared_adj),
        "f_stat": float(res.fvalue) if res.fvalue is not None else None,
        "f_pvalue": float(res.f_pvalue) if res.f_pvalue is not None else None,
        "coefficients": params,
    }


def run_empirical_suite(
    panel_df: pd.DataFrame,
    summary_df: pd.DataFrame,
) -> dict:
    """Run all empirical specifications, hypothesis tests (H1-H6), and calendar-time checks."""
    df = panel_df.copy()
    df["sec_spread"] = df["sector_return"] - df["mkt_return"]
    df["q_sebi_x_illiq"] = df["q_sebi_calibrated"] * df["amihud_20d_lag"].fillna(0.0)
    df["q_deliv_lag1_x_illiq"] = df["q_signed_deliv_shock_lag1"].fillna(0.0) * df["amihud_20d_lag"].fillna(0.0)
    for k in range(1, 6):
        df[f"q_sebi_lag{k}"] = df.groupby("isin")["q_sebi_calibrated"].shift(k).fillna(0.0)
        df[f"q_deliv_lag{k}"] = df.groupby("isin")["q_signed_deliv_shock"].shift(k).fillna(0.0)

    post_df = df[df["session_idx"] >= 1].copy()

    # Winsorize extreme 1% tails of daily continuous microstructure controls for stability check
    for c in ["amihud_20d_lag", "hl_range_lag", "q_signed_deliv_shock", "q_signed_deliv_shock_lag1"]:
        if c in post_df.columns and post_df[c].notna().sum() > 20:
            lo, hi = post_df[c].quantile([0.01, 0.99])
            post_df[f"{c}_w"] = post_df[c].clip(lo, hi)
        else:
            post_df[f"{c}_w"] = post_df.get(c)
    post_df["q_sebi_x_illiq_w"] = post_df["q_sebi_calibrated"] * post_df["amihud_20d_lag_w"].fillna(0.0)

    # --- H1: Listing Gain & Retail Oversubscription vs Week-1 Turnover & 90d BHAR ---
    s_df = summary_df.copy()
    high_lg = s_df[s_df["listing_gain_pct"] > 20.0]
    low_lg = s_df[s_df["listing_gain_pct"] <= 20.0]
    _u_to, p_to = stats.mannwhitneyu(
        high_lg["w1_abnormal_turnover"].dropna(),
        low_lg["w1_abnormal_turnover"].dropna(),
        alternative="greater",
    ) if len(high_lg) >= 3 and len(low_lg) >= 3 else (None, None)

    _u_bhar, p_bhar = stats.mannwhitneyu(
        high_lg["bhar_90_mkt_pct"].dropna(),
        low_lg["bhar_90_mkt_pct"].dropna(),
        alternative="two-sided",
    ) if high_lg["bhar_90_mkt_pct"].notna().sum() >= 3 and low_lg["bhar_90_mkt_pct"].notna().sum() >= 3 else (None, None)

    s_df["log_retail_sub"] = np.log1p(s_df["retail_x"].clip(lower=0))
    s_df["log_issue_size"] = np.log(s_df["issue_size_cr"].clip(lower=1))
    s_df["ofs_share"] = s_df["ofs_issue_cr"] / s_df["issue_size_cr"].clip(lower=1)

    h1_reg_w1_to = _fit_cross_section_hc3(
        s_df, "w1_abnormal_turnover", ["listing_gain_pct", "log_retail_sub", "log_issue_size"]
    )
    h1_reg_bhar90 = _fit_cross_section_hc3(
        s_df, "bhar_90_mkt_pct", ["listing_gain_pct", "log_retail_sub", "log_issue_size", "ofs_share"]
    )
    h1_reg_bhar180 = _fit_cross_section_hc3(
        s_df, "bhar_180_mkt_pct", ["listing_gain_pct", "log_retail_sub", "log_issue_size", "ofs_share"]
    )

    # --- H2: Liquidity-scaled price impact panel regressions ---
    h2_sebi_panel = _fit_panel_fe_clustered(
        post_df,
        "daily_return",
        ["q_sebi_calibrated", "q_sebi_x_illiq_w", "mkt_return", "sec_spread", "amihud_20d_lag_w", "hl_range_lag_w"],
    )
    h2_deliv_lag_panel = _fit_panel_fe_clustered(
        post_df,
        "daily_return",
        ["q_signed_deliv_shock_lag1_w", "mkt_return", "sec_spread", "amihud_20d_lag_w", "hl_range_lag_w"],
    )
    h2_deliv_contemp_panel = _fit_panel_fe_clustered(
        post_df,
        "daily_return",
        ["q_signed_deliv_shock_w", "mkt_return", "sec_spread", "amihud_20d_lag_w", "hl_range_lag_w"],
    )

    # --- H3: Distributed-lag temporary reversal vs permanent impact ---
    lag_cols = ["q_sebi_calibrated", *[f"q_sebi_lag{k}" for k in range(1, 6)], "mkt_return", "sec_spread", "amihud_20d_lag_w"]
    h3_dist_lag = _fit_panel_fe_clustered(post_df, "daily_return", lag_cols)
    if "coefficients" in h3_dist_lag:
        c = h3_dist_lag["coefficients"]
        b0 = c["q_sebi_calibrated"]["coef"]
        lag_sum = sum(c[f"q_sebi_lag{k}"]["coef"] for k in range(1, 6))
        h3_dist_lag["contemporaneous_beta0"] = b0
        h3_dist_lag["cumulative_reversal_lags1_5"] = lag_sum
        h3_dist_lag["net_permanent_effect"] = b0 + lag_sum

    # --- H4: Anchor Unlock Windows (T+30, T+90) vs Placebo Windows ---
    days_since = (pd.to_datetime(post_df["trade_date"]) - pd.to_datetime(post_df["listing_date"])).dt.days
    post_df["days_since"] = days_since
    t30_win = post_df[(days_since >= 29) & (days_since <= 34)]
    t90_win = post_df[(days_since >= 89) & (days_since <= 94)]
    placebo_win = post_df[((days_since >= 45) & (days_since <= 50)) | ((days_since >= 110) & (days_since <= 115))]

    def _win_stats(w: pd.DataFrame) -> dict:
        if w.empty:
            return {"n_obs": 0}
        return {
            "n_obs": len(w),
            "mean_ar_pct": float(w["ar_mkt"].mean() * 100.0),
            "median_ar_pct": float(w["ar_mkt"].median() * 100.0),
            "mean_abn_to": float(w["abnormal_turnover"].mean()),
            "median_abn_to": float(w["abnormal_turnover"].median()),
        }

    _, p_t30_ar = stats.mannwhitneyu(
        t30_win["ar_mkt"].dropna(), placebo_win["ar_mkt"].dropna(), alternative="less"
    ) if len(t30_win) >= 5 and len(placebo_win) >= 5 else (None, None)
    _, p_t30_to = stats.mannwhitneyu(
        t30_win["abnormal_turnover"].dropna(), placebo_win["abnormal_turnover"].dropna(), alternative="greater"
    ) if len(t30_win) >= 5 and len(placebo_win) >= 5 else (None, None)

    h4_unlocks = {
        "t30_window": _win_stats(t30_win),
        "t90_window": _win_stats(t90_win),
        "placebo_window": _win_stats(placebo_win),
        "t30_vs_placebo_ar_pvalue": float(p_t30_ar) if p_t30_ar is not None else None,
        "t30_vs_placebo_to_pvalue": float(p_t30_to) if p_t30_to is not None else None,
    }

    # --- H5: Regulation 6(1) vs 6(2) & OFS split ---
    reg61 = s_df[s_df["icdr_regulation"] == "6(1)"]
    reg62 = s_df[s_df["icdr_regulation"] == "6(2)"]
    h5_regimes = {
        "reg_6_1": {
            "n": len(reg61),
            "median_lg_pct": float(reg61["listing_gain_pct"].median()),
            "median_bhar90_pct": float(reg61["bhar_90_mkt_pct"].median()),
            "median_bhar180_pct": float(reg61["bhar_180_mkt_pct"].median()),
            "median_max_dd_pct": float(reg61["max_drawdown_pct"].median()),
        },
        "reg_6_2": {
            "n": len(reg62),
            "median_lg_pct": float(reg62["listing_gain_pct"].median()),
            "median_bhar90_pct": float(reg62["bhar_90_mkt_pct"].median()),
            "median_bhar180_pct": float(reg62["bhar_180_mkt_pct"].median()),
            "median_max_dd_pct": float(reg62["max_drawdown_pct"].median()),
        },
    }

    # --- Calendar-time monthly equal-weighted & value-weighted abnormal return (Fama 1998 check) ---
    post_df["ym"] = pd.to_datetime(post_df["trade_date"]).dt.to_period("M").astype(str)
    stock_month = (
        post_df.groupby(["ym", "isin", "issue_size_cr"], as_index=False)
        .agg(
            stock_mret=("daily_return", lambda s: float(np.prod(1.0 + s.fillna(0.0)) - 1.0)),
            mkt_mret=("mkt_return", lambda s: float(np.prod(1.0 + s.fillna(0.0)) - 1.0)),
        )
    )
    stock_month["ex_mret"] = stock_month["stock_mret"] - stock_month["mkt_mret"]
    cal_ew = stock_month.groupby("ym")["ex_mret"].mean()
    cal_vw = stock_month.groupby("ym").apply(
        lambda g: float(np.average(g["ex_mret"], weights=g["issue_size_cr"].clip(lower=1.0))),
        include_groups=False,
    )
    t_ew, p_ew = stats.ttest_1samp(cal_ew.dropna(), 0.0) if len(cal_ew) >= 5 else (np.nan, np.nan)
    t_vw, p_vw = stats.ttest_1samp(cal_vw.dropna(), 0.0) if len(cal_vw) >= 5 else (np.nan, np.nan)
    calendar_time = {
        "n_months": len(cal_ew),
        "ew_mean_monthly_ar_pct": float(cal_ew.mean() * 100.0),
        "ew_t_stat": float(t_ew),
        "ew_p_value": float(p_ew),
        "vw_mean_monthly_ar_pct": float(cal_vw.mean() * 100.0),
        "vw_t_stat": float(t_vw),
        "vw_p_value": float(p_vw),
    }

    results = {
        "h1_disposition_and_bhar": {
            "high_lg_count": len(high_lg),
            "low_lg_count": len(low_lg),
            "high_lg_median_w1_abn_to": float(high_lg["w1_abnormal_turnover"].median()),
            "low_lg_median_w1_abn_to": float(low_lg["w1_abnormal_turnover"].median()),
            "mannwhitney_w1_to_p": float(p_to) if p_to is not None else None,
            "high_lg_median_bhar90": float(high_lg["bhar_90_mkt_pct"].median()),
            "low_lg_median_bhar90": float(low_lg["bhar_90_mkt_pct"].median()),
            "mannwhitney_bhar90_p": float(p_bhar) if p_bhar is not None else None,
            "reg_w1_abn_to": h1_reg_w1_to,
            "reg_bhar90": h1_reg_bhar90,
            "reg_bhar180": h1_reg_bhar180,
        },
        "h2_panel_price_impact": {
            "sebi_predetermined_spec": h2_sebi_panel,
            "signed_deliv_lag1_spec": h2_deliv_lag_panel,
            "signed_deliv_contemp_spec_endogeneity_flagged": h2_deliv_contemp_panel,
        },
        "h3_distributed_lag_reversal": h3_dist_lag,
        "h4_anchor_unlocks": h4_unlocks,
        "h5_icdr_regime_comparison": h5_regimes,
        "calendar_time_portfolio_fama1998": calendar_time,
    }

    out_path = PROCESSED_DATA_DIR / "empirical_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results
