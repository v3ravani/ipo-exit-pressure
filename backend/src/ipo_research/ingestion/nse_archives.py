"""NSE archive downloaders: EQUITY_L master, sec_bhavdata_full, and ind_close_all."""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
from sqlalchemy.orm import Session

from ipo_research.ingestion.provenance import fetch_and_cache, upsert_data_source

EQUITY_L_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
BHAV_FULL_FMT = "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{ddmmyyyy}.csv"
IND_ALL_FMT = "https://nsearchives.nseindia.com/content/indices/ind_close_all_{ddmmyyyy}.csv"
YAHOO_NIFTY50_URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/%5ENSEI?range=6y&interval=1d"
)


def fetch_nse_equity_master(db: Session) -> pd.DataFrame:
    """Download and cache NSE EQUITY_L.csv active equity master."""
    path, raw, digest, ts = fetch_and_cache(EQUITY_L_URL, "nse/EQUITY_L.csv")
    upsert_data_source(
        db,
        source_code="DS-02-EQUITY_L",
        source_name="NSE Active Equity Master (EQUITY_L.csv)",
        provider="National Stock Exchange of India",
        source_url=EQUITY_L_URL,
        retrieval_timestamp=ts,
        observation_date=ts.date().isoformat(),
        original_filename="EQUITY_L.csv",
        sha256_checksum=digest,
        license_notes="Official NSE security master; cached locally with SHA-256 provenance.",
    )
    df = pd.read_csv(io.BytesIO(raw))
    df.columns = [c.strip() for c in df.columns]
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip()
    df["LISTING_DATE"] = pd.to_datetime(df["DATE OF LISTING"], format="%d-%b-%Y", errors="coerce").dt.date
    return df


def fetch_nse_trading_calendar(
    db: Session, start_date: dt.date, end_date: dt.date
) -> list[dt.date]:
    """Derive verified NSE trading session dates from NIFTY 50 daily archive."""
    _, raw, digest, ts = fetch_and_cache(YAHOO_NIFTY50_URL, "benchmarks/yahoo_NSEI_6y.json")
    upsert_data_source(
        db,
        source_code="DS-05-CALENDAR",
        source_name="NSE Trading Calendar via NIFTY 50 (^NSEI)",
        provider="Yahoo Finance / NSE",
        source_url=YAHOO_NIFTY50_URL,
        retrieval_timestamp=ts,
        data_period=f"{start_date.isoformat()} to {end_date.isoformat()}",
        original_filename="yahoo_NSEI_6y.json",
        sha256_checksum=digest,
        license_notes="Used to enumerate NSE exchange trading sessions and cross-check index closes.",
    )
    payload = json.loads(raw.decode("utf-8"))
    timestamps = payload["chart"]["result"][0]["timestamp"]
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    dates = sorted(
        {
            dt.datetime.fromtimestamp(t, tz=ist).date()
            for t in timestamps
        }
    )
    return [d for d in dates if start_date <= d <= end_date]


def _download_bhav_day(trade_date: dt.date, symbols: set[str]) -> tuple[dt.date, list[dict]]:
    """Fetch a single day's sec_bhavdata_full CSV and filter to target symbols (EQ/BE)."""
    ddmmyyyy = trade_date.strftime("%d%m%Y")
    url = BHAV_FULL_FMT.format(ddmmyyyy=ddmmyyyy)
    try:
        _, raw, _, _ = fetch_and_cache(url, f"nse/bhav/{trade_date.year}/sec_bhavdata_full_{ddmmyyyy}.csv")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return trade_date, []
        raise
    text = raw.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    out: list[dict] = []
    for row in reader:
        cleaned = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
        sym = cleaned.get("SYMBOL", "")
        series = cleaned.get("SERIES", "")
        if sym in symbols and series in {"EQ", "BE", "BZ"}:
            cleaned["_trade_date"] = trade_date.isoformat()
            out.append(cleaned)
    return trade_date, out


def fetch_bhavcopy_panel(
    db: Session,
    trading_dates: list[dt.date],
    symbols: set[str],
    max_workers: int = 8,
) -> pd.DataFrame:
    """Download sec_bhavdata_full across all trading dates and return filtered equity rows."""
    records: list[dict] = []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_download_bhav_day, d, symbols) for d in trading_dates]
        for fut in as_completed(futures):
            _, rows = fut.result()
            records.extend(rows)

    upsert_data_source(
        db,
        source_code="DS-01-BHAVCOPY",
        source_name="NSE Security-wise Full Bhavcopy (sec_bhavdata_full)",
        provider="National Stock Exchange of India",
        source_url="https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_DDMMYYYY.csv",
        retrieval_timestamp=dt.datetime.now(dt.timezone.utc),
        data_period=f"{min(trading_dates).isoformat()} to {max(trading_dates).isoformat()}",
        original_filename="sec_bhavdata_full_*.csv",
        license_notes="Official NSE daily equity & deliverable positions archive; raw files cached locally.",
    )
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    numeric_cols = [
        "PREV_CLOSE",
        "OPEN_PRICE",
        "HIGH_PRICE",
        "LOW_PRICE",
        "LAST_PRICE",
        "CLOSE_PRICE",
        "AVG_PRICE",
        "TTL_TRD_QNTY",
        "TURNOVER_LACS",
        "NO_OF_TRADES",
        "DELIV_QTY",
        "DELIV_PER",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["trade_date"] = pd.to_datetime(df["_trade_date"]).dt.date
    return df


def _download_index_day(trade_date: dt.date, target_indices: set[str]) -> list[dict]:
    """Fetch one day of NSE ind_close_all CSV filtered to benchmark/sector indices."""
    ddmmyyyy = trade_date.strftime("%d%m%Y")
    url = IND_ALL_FMT.format(ddmmyyyy=ddmmyyyy)
    try:
        _, raw, _, _ = fetch_and_cache(url, f"nse/indices/{trade_date.year}/ind_close_all_{ddmmyyyy}.csv")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return []
        raise
    text = raw.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    out: list[dict] = []
    for row in reader:
        cleaned = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
        name = cleaned.get("Index Name", "")
        if name in target_indices:
            cleaned["_trade_date"] = trade_date.isoformat()
            out.append(cleaned)
    return out


def fetch_nse_indices_panel(
    db: Session,
    trading_dates: list[dt.date],
    target_indices: set[str],
    max_workers: int = 8,
) -> pd.DataFrame:
    """Download NSE daily index snapshot CSVs across trading dates."""
    records: list[dict] = []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_download_index_day, d, target_indices) for d in trading_dates]
        for fut in as_completed(futures):
            records.extend(fut.result())

    upsert_data_source(
        db,
        source_code="DS-03-INDICES",
        source_name="NSE Daily Index Snapshot (ind_close_all)",
        provider="NSE Indices Limited",
        source_url="https://nsearchives.nseindia.com/content/indices/ind_close_all_DDMMYYYY.csv",
        retrieval_timestamp=dt.datetime.now(dt.timezone.utc),
        data_period=f"{min(trading_dates).isoformat()} to {max(trading_dates).isoformat()}",
        original_filename="ind_close_all_*.csv",
        license_notes="Official NSE broad and sectoral index closes.",
    )
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    for col in [
        "Open Index Value",
        "High Index Value",
        "Low Index Value",
        "Closing Index Value",
    ]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["trade_date"] = pd.to_datetime(df["_trade_date"]).dt.date
    return df
