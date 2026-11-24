"""Historical IPO returns, abnormal returns (CAR/BHAR/RW), drawdowns, and calendar-time portfolios."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ipo_research.config import EVENT_HORIZONS


def compute_listing_metrics(
    issue_price: float,
    open_p: float,
    high_p: float,
    low_p: float,
    close_p: float,
    vwap: float | None = None,
) -> dict[str, float]:
    """Compute distinct listing-day return and range metrics (PRD §3.3)."""
    if issue_price <= 0 or open_p <= 0:
        raise ValueError("issue_price and open_p must be strictly positive.")
    denom_hl = vwap if (vwap and vwap > 0) else close_p
    return {
        "listing_gain_pct": ((open_p - issue_price) / issue_price) * 100.0,
        "listing_open_to_close_pct": ((close_p - open_p) / open_p) * 100.0,
        "listing_issue_to_close_pct": ((close_p - issue_price) / issue_price) * 100.0,
        "listing_hl_range_pct": ((high_p - low_p) / denom_hl) * 100.0 if denom_hl > 0 else 0.0,
    }


def compute_drawdown_and_recovery(
    close_series: pd.Series,
) -> tuple[pd.Series, float, int | None]:
    """Compute daily drawdown series, maximum drawdown (%), and recovery sessions after trough."""
    if close_series.empty:
        return pd.Series(dtype=float), 0.0, None
    running_max = close_series.cummax()
    dd = (close_series - running_max) / running_max * 100.0
    max_dd = float(dd.min())
    trough_pos = int(np.argmin(dd.to_numpy()))
    peak_before_trough = float(running_max.iloc[trough_pos])
    after_trough = close_series.iloc[trough_pos + 1 :]
    recovered = after_trough[after_trough >= peak_before_trough]
    recovery_sessions = int(recovered.index[0] - close_series.index[trough_pos]) if not recovered.empty else None
    return dd, max_dd, recovery_sessions


def compute_horizon_metrics(
    price_df: pd.DataFrame,
    mkt_df: pd.DataFrame,
    sector_df: pd.DataFrame,
    issue_price: float,
    horizons: list[int] | None = None,
) -> tuple[pd.DataFrame, dict[int, dict[str, float | None]]]:
    """Compute session-indexed abnormal returns, CAR, BHAR, RW, and horizon summary.

    `price_df` must contain columns: `trade_date`, `session_idx`, `close_adj`, `daily_return`.
    Returns (enriched_daily_df, summary_by_horizon).
    """
    h_list = horizons or EVENT_HORIZONS
    df = price_df.sort_values("session_idx").reset_index(drop=True).copy()

    mkt_map = dict(zip(mkt_df["trade_date"], mkt_df["daily_return"]))
    sec_map = dict(zip(sector_df["trade_date"], sector_df["daily_return"]))

    df["mkt_return"] = df["trade_date"].map(mkt_map)
    df["sector_return"] = df["trade_date"].map(sec_map)

    # Post-listing returns start at session_idx >= 1
    df["ar_mkt"] = np.where(
        df["session_idx"] >= 1, df["daily_return"] - df["mkt_return"], np.nan
    )
    df["ar_sector"] = np.where(
        df["session_idx"] >= 1, df["daily_return"] - df["sector_return"], np.nan
    )

    df["car_mkt"] = df["ar_mkt"].fillna(0.0).cumsum()
    df["car_sector"] = df["ar_sector"].fillna(0.0).cumsum()

    # Cumulative wealth indices from Day-0 close (secondary buyer baseline = 1.0)
    sec_mask = df["session_idx"] >= 1
    df["stock_cum_factor"] = 1.0
    df["mkt_cum_factor"] = 1.0
    df["sector_cum_factor"] = 1.0
    if sec_mask.any():
        df.loc[sec_mask, "stock_cum_factor"] = (1.0 + df.loc[sec_mask, "daily_return"].fillna(0.0)).cumprod()
        df.loc[sec_mask, "mkt_cum_factor"] = (1.0 + df.loc[sec_mask, "mkt_return"].fillna(0.0)).cumprod()
        df.loc[sec_mask, "sector_cum_factor"] = (1.0 + df.loc[sec_mask, "sector_return"].fillna(0.0)).cumprod()

    df["bhar_mkt"] = df["stock_cum_factor"] - df["mkt_cum_factor"]
    df["bhar_sector"] = df["stock_cum_factor"] - df["sector_cum_factor"]
    df["rw_mkt"] = np.where(df["mkt_cum_factor"] > 0, df["stock_cum_factor"] / df["mkt_cum_factor"], np.nan)
    df["rw_sector"] = np.where(df["sector_cum_factor"] > 0, df["stock_cum_factor"] / df["sector_cum_factor"], np.nan)

    # Allottee cumulative return from issue price (adjusted for splits via adj_factor at session 0)
    adj0 = float(df.loc[0, "adj_factor"]) if "adj_factor" in df.columns and len(df) else 1.0
    eff_issue_price = issue_price * adj0
    df["issue_cum_return_pct"] = (df["close_adj"] / eff_issue_price - 1.0) * 100.0

    # Rolling 20-session annualised volatility (%)
    df["rolling_vol_20d_pct"] = (
        df["log_return"].rolling(20, min_periods=10).std() * np.sqrt(252.0) * 100.0
        if "log_return" in df.columns
        else np.nan
    )
    dd, max_dd, rec_sessions = compute_drawdown_and_recovery(df["close_adj"])
    df["drawdown_pct"] = dd

    max_sess = int(df["session_idx"].max()) if not df.empty else 0
    summary: dict[int, dict[str, float | None]] = {}
    for h in h_list:
        if max_sess < h:
            summary[h] = {
                "available": False,
                "post_listing_return_pct": None,
                "issue_to_h_return_pct": None,
                "car_mkt_pct": None,
                "bhar_mkt_pct": None,
                "rw_mkt": None,
                "car_sector_pct": None,
                "bhar_sector_pct": None,
                "rw_sector": None,
            }
            continue
        row_h = df.loc[df["session_idx"] == h].iloc[0]
        summary[h] = {
            "available": True,
            "post_listing_return_pct": float((row_h["stock_cum_factor"] - 1.0) * 100.0),
            "issue_to_h_return_pct": float(row_h["issue_cum_return_pct"]),
            "car_mkt_pct": float(row_h["car_mkt"] * 100.0),
            "bhar_mkt_pct": float(row_h["bhar_mkt"] * 100.0),
            "rw_mkt": float(row_h["rw_mkt"]) if pd.notna(row_h["rw_mkt"]) else None,
            "car_sector_pct": float(row_h["car_sector"] * 100.0),
            "bhar_sector_pct": float(row_h["bhar_sector"] * 100.0),
            "rw_sector": float(row_h["rw_sector"]) if pd.notna(row_h["rw_sector"]) else None,
        }
    summary[-1] = {
        "max_drawdown_pct": max_dd,
        "recovery_sessions": rec_sessions,
        "latest_session": max_sess,
    }
    return df, summary
