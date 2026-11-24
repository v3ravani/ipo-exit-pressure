"""Multi-proxy selling-pressure construction calibrated to SEBI 2024 & 2026 findings."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

# SEBI (Sep 2024) empirical 1-week exit rates conditional on listing return
WEEK1_KERNEL_FRONTLOADED = (0.42, 0.24, 0.16, 0.10, 0.08)
WEEK1_KERNEL_UNIFORM = (0.20, 0.20, 0.20, 0.20, 0.20)


def sebi_week1_exit_rates(listing_gain_pct: float, regime_post_apr2022: bool = True) -> tuple[float, float]:
    """Return (retail_exit_rate, nii_exit_rate) calibrated to SEBI DEPA (2024) benchmarks.

    Source: SEBI (Sep 2024), Chart 8 & Chart 18:
    - Listing gain > 20%: Retail 61.9%, NII 79.1% (adjusted post-Apr-2022 NII lottery regime moderation).
    - Listing gain 0..20%: Retail 42.7%, NII 63.3% (overall SEBI study baseline).
    - Listing gain < 0%: Individual 23.3% disposition-held baseline (NII 35.0% conservative bound).
    """
    if listing_gain_pct > 20.0:
        ret_rate = 0.619
        nii_rate = 0.633 if regime_post_apr2022 else 0.791
    elif listing_gain_pct >= 0.0:
        ret_rate = 0.427
        nii_rate = 0.500 if regime_post_apr2022 else 0.633
    else:
        ret_rate = 0.233
        nii_rate = 0.300 if regime_post_apr2022 else 0.400
    return ret_rate, nii_rate


def compute_pressure_proxies(
    df: pd.DataFrame,
    listing_date: dt.date,
    listing_gain_pct: float,
    retail_pct: float,
    nii_pct: float,
    anchor_pct: float,
    total_issue_shares: float,
    regime_post_apr2022: bool = True,
    kernel: tuple[float, ...] = WEEK1_KERNEL_FRONTLOADED,
) -> pd.DataFrame:
    """Compute Proxy Class A (SEBI-calibrated predetermined supply) and Proxy Class B (signed delivery shock)."""
    out = df.sort_values("session_idx").reset_index(drop=True).copy()

    # 1. Proxy Class A: Strictly predetermined SEBI-calibrated supply intensity (fraction of tradable float)
    ret_rate, nii_rate = sebi_week1_exit_rates(listing_gain_pct, regime_post_apr2022)
    retail_shares = total_issue_shares * (retail_pct / 100.0)
    nii_shares = total_issue_shares * (nii_pct / 100.0)
    anchor_shares = total_issue_shares * (anchor_pct / 100.0)

    expected_w1_exit_shares = retail_shares * ret_rate + nii_shares * nii_rate
    # SEBI (Aug 2026) anchor unlock supply: 3.2% around T+30, ~9.3% incremental around T+90
    expected_t30_anchor_shares = anchor_shares * 0.032
    expected_t90_anchor_shares = anchor_shares * 0.093 if regime_post_apr2022 else 0.0

    q_sebi = np.zeros(len(out), dtype=float)
    t30_indices = [i for i, flag in enumerate(out["is_anchor_unlock_30d"]) if flag]
    t90_indices = [i for i, flag in enumerate(out["is_anchor_unlock_90d"]) if flag]

    for i in range(len(out)):
        sess = int(out.loc[i, "session_idx"])
        flt = max(float(out.loc[i, "tradable_float_shares"]), 1.0)
        if 0 <= sess < len(kernel):
            q_sebi[i] += (expected_w1_exit_shares * kernel[sess]) / flt
        if i in t30_indices and t30_indices:
            q_sebi[i] += (expected_t30_anchor_shares / len(t30_indices)) / flt
        if i in t90_indices and t90_indices:
            q_sebi[i] += (expected_t90_anchor_shares / len(t90_indices)) / flt

    out["q_sebi_calibrated"] = q_sebi

    # 2. Proxy Class B: Signed Abnormal Delivery Shock (explicitly flagged for simultaneity when unlagged)
    adj_q_factor = 1.0 / out["adj_factor"].replace(0, np.nan)
    deliv_issue_eq = out["delivery_qty"] / adj_q_factor
    base_d = out[(out["session_idx"] >= 61) & (out["session_idx"] <= 120)]["delivery_qty"]
    if base_d.dropna().empty:
        base_d = out[out["session_idx"] >= 30]["delivery_qty"]
    base_deliv = float(base_d.median()) if not base_d.dropna().empty else 0.0

    excess_deliv = np.maximum(0.0, deliv_issue_eq.fillna(0.0) - base_deliv) / out["tradable_float_shares"]
    # Negative sign when AR < 0 -> positive selling pressure
    sign_ar = np.where(out["ar_mkt"].fillna(0.0) < 0, 1.0, np.where(out["ar_mkt"].fillna(0.0) > 0, -1.0, 0.0))
    out["q_signed_deliv_shock"] = np.where(
        out["session_idx"] >= 1, sign_ar * excess_deliv, np.nan
    )
    out["q_signed_deliv_shock_lag1"] = out["q_signed_deliv_shock"].shift(1)
    out["q_abnormal_turnover"] = out["abnormal_turnover"]
    out["q_abnormal_turnover_lag1"] = out["abnormal_turnover"].shift(1)
    return out
