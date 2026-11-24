"""Corporate-action retrieval and exact price-adjustment calculation."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass

import pandas as pd
from sqlalchemy.orm import Session

from ipo_research.ingestion.provenance import fetch_and_cache, upsert_data_source

YAHOO_CHART_FMT = (
    "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}.NS"
    "?range=10y&interval=1d&events=div,splits"
)


@dataclass(frozen=True)
class CorporateActionEvent:
    """Verified corporate action extracted from Yahoo Finance NSE ticker."""

    ex_date: dt.date
    action_type: str  # "split" or "dividend"
    ratio_or_amount: float
    description: str


def fetch_yahoo_corporate_actions(
    db: Session, isin: str, current_nse_symbol: str
) -> tuple[list[CorporateActionEvent], pd.DataFrame]:
    """Fetch split/bonus/dividend events and Yahoo daily adjclose cross-check series."""
    url = YAHOO_CHART_FMT.format(symbol=current_nse_symbol)
    _, raw, digest, ts = fetch_and_cache(url, f"yahoo/{current_nse_symbol}.json")
    upsert_data_source(
        db,
        source_code=f"DS-05-{current_nse_symbol}",
        source_name=f"Yahoo Finance NSE Chart & Corporate Actions ({current_nse_symbol}.NS)",
        provider="Yahoo Finance",
        source_url=url,
        retrieval_timestamp=ts,
        observation_date=ts.date().isoformat(),
        original_filename=f"{current_nse_symbol}.json",
        sha256_checksum=digest,
        license_notes="Supplementary split/bonus/dividend verification and cross-check for NSE bhavcopy.",
    )
    payload = json.loads(raw.decode("utf-8"))
    res = payload["chart"]["result"][0]
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))

    events: list[CorporateActionEvent] = []
    ev_block = res.get("events", {}) or {}
    for split_info in (ev_block.get("splits") or {}).values():
        ex_dt = dt.datetime.fromtimestamp(split_info["date"], tz=ist).date()
        num = float(split_info["numerator"])
        den = float(split_info["denominator"])
        factor = num / den if den else 1.0
        events.append(
            CorporateActionEvent(
                ex_date=ex_dt,
                action_type="split",
                ratio_or_amount=factor,
                description=f"Split/Bonus ratio {split_info.get('splitRatio', f'{num}:{den}')}",
            )
        )
    for div_info in (ev_block.get("dividends") or {}).values():
        ex_dt = dt.datetime.fromtimestamp(div_info["date"], tz=ist).date()
        amt = float(div_info["amount"])
        events.append(
            CorporateActionEvent(
                ex_date=ex_dt,
                action_type="dividend",
                ratio_or_amount=amt,
                description=f"Cash dividend INR {amt:.2f}",
            )
        )

    timestamps = res.get("timestamp", [])
    quote = res["indicators"]["quote"][0]
    adj_list = res["indicators"].get("adjclose", [{}])[0].get("adjclose", [None] * len(timestamps))
    df = pd.DataFrame(
        {
            "trade_date": [dt.datetime.fromtimestamp(t, tz=ist).date() for t in timestamps],
            "yahoo_close": quote.get("close"),
            "yahoo_adjclose": adj_list,
        }
    ).dropna(subset=["yahoo_close"])
    df = df.drop_duplicates(subset=["trade_date"]).sort_values("trade_date")
    return sorted(events, key=lambda e: e.ex_date), df


def compute_split_adjustment_factors(
    price_df: pd.DataFrame, events: list[CorporateActionEvent]
) -> pd.Series:
    """Compute backward split/bonus adjustment factor from NSE raw prices and split events.

    On dates strictly prior to a split/bonus ex-date with ratio R = new_shares / old_shares,
    raw historical prices are divided by R so returns across the ex-date are continuous.
    """
    factors = pd.Series(1.0, index=price_df.index, dtype=float)
    split_events = [e for e in events if e.action_type == "split" and e.ratio_or_amount > 0]
    for ev in split_events:
        mask = price_df["trade_date"] < ev.ex_date
        factors.loc[mask] = factors.loc[mask] / ev.ratio_or_amount
    return factors
