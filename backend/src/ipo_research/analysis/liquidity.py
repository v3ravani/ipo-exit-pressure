"""Daily liquidity, tradable public float, and trading-intensity metrics (PRD §3.6)."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd


def compute_tradable_float(
    total_issue_shares: float,
    anchor_shares: float,
    listing_date: dt.date,
    trade_date: dt.date,
    regime_post_apr2022: bool = True,
) -> float:
    """Compute tradable IPO public float accounting for statutory 30d/90d anchor lock-ins."""
    days_elapsed = (trade_date - listing_date).days
    if anchor_shares <= 0 or total_issue_shares <= 0:
        return max(total_issue_shares, 1.0)
    if regime_post_apr2022:
        if days_elapsed < 30:
            locked = anchor_shares
        elif days_elapsed < 90:
            locked = 0.5 * anchor_shares
        else:
            locked = 0.0
    else:
        locked = anchor_shares if days_elapsed < 30 else 0.0
    return max(total_issue_shares - locked, 1.0)


def compute_liquidity_series(
    df: pd.DataFrame,
    listing_date: dt.date,
    total_issue_shares: float,
    anchor_shares: float,
    regime_post_apr2022: bool = True,
) -> pd.DataFrame:
    """Compute Amihud illiquidity, free-float turnover, abnormal turnover, HL range, and ATS."""
    out = df.sort_values("session_idx").reset_index(drop=True).copy()

    # Adjust traded shares to issue-date share basis when split/bonus occurs
    adj_q_factor = 1.0 / out["adj_factor"].replace(0, np.nan)
    out["traded_qty_issue_eq"] = out["traded_qty"] / adj_q_factor

    out["tradable_float_shares"] = [
        compute_tradable_float(
            total_issue_shares, anchor_shares, listing_date, td, regime_post_apr2022
        )
        for td in out["trade_date"]
    ]
    out["turnover_to_float"] = out["traded_qty_issue_eq"] / out["tradable_float_shares"]

    # Steady-state baseline turnover from sessions [61, 120] (fallback to [30, max])
    base_slice = out[(out["session_idx"] >= 61) & (out["session_idx"] <= 120)]["turnover_to_float"]
    if base_slice.dropna().empty:
        base_slice = out[out["session_idx"] >= 30]["turnover_to_float"]
    base_med = float(base_slice.median()) if not base_slice.dropna().empty else float(out["turnover_to_float"].median())
    base_med = max(base_med, 1e-8)
    out["abnormal_turnover"] = out["turnover_to_float"] / base_med

    # Amihud illiquidity: |return| per INR 1 crore turnover
    turnover_cr = out["turnover_inr"] / 1e7
    abs_ret = out["daily_return"].abs()
    out["amihud_illiq"] = np.where(
        (turnover_cr > 0) & abs_ret.notna(),
        (abs_ret * 100.0) / turnover_cr,
        np.nan,
    )
    out["amihud_20d_lag"] = out["amihud_illiq"].rolling(20, min_periods=5).median().shift(1)

    denom_hl = np.where(out["vwap_raw"].notna() & (out["vwap_raw"] > 0), out["vwap_raw"], out["close_raw"])
    out["hl_range_pct"] = np.where(denom_hl > 0, (out["high_raw"] - out["low_raw"]) / denom_hl * 100.0, np.nan)
    out["hl_range_lag"] = out["hl_range_pct"].shift(1)

    out["avg_trade_size_inr"] = np.where(
        out["no_of_trades"].notna() & (out["no_of_trades"] > 0),
        out["turnover_inr"] / out["no_of_trades"],
        np.nan,
    )

    # Statutory anchor unlock event windows (+-3 calendar days around T+30 and T+90)
    days_since = [(td - listing_date).days for td in out["trade_date"]]
    out["is_anchor_unlock_30d"] = [(29 <= d <= 34) for d in days_since]
    out["is_anchor_unlock_90d"] = [(89 <= d <= 94) and regime_post_apr2022 for d in days_since]
    return out
