"""Eligible Indian mainboard IPO universe builder (ISIN-keyed, survivorship-aware)."""

from __future__ import annotations

import datetime as dt
import json
import re
import time
import urllib.error
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from ipo_research.config import MANIFESTS_DIR
from ipo_research.ingestion.nse_archives import fetch_nse_equity_master
from ipo_research.ingestion.provenance import fetch_and_cache, upsert_data_source

CHITTORGARH_SITEMAP_27 = "https://www.chittorgarh.com/google_sitemap_urlredirect.asp?a=27"
CHITTORGARH_SITEMAP_61 = "https://www.chittorgarh.com/google_sitemap_urlredirect.asp?a=61"
GROWW_IPO_HOME = "https://groww.in/ipo"
SCREENER_RECENT_FMT = "https://www.screener.in/ipo/recent/?page={page}"


def _norm_name(name: str) -> str:
    """Normalize company name for fuzzy cross-source matching."""
    s = name.lower()
    s = re.sub(r"\b(limited|ltd|india|industries|technologies|private|pvt)\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def fetch_chittorgarh_ipo_urls(db: Session) -> dict[str, str]:
    """Fetch Chittorgarh IPO detail URLs from sitemaps a=27 and a=61."""
    url_map: dict[str, str] = {}
    for code, u in [("27", CHITTORGARH_SITEMAP_27), ("61", CHITTORGARH_SITEMAP_61)]:
        _, raw, digest, ts = fetch_and_cache(u, f"chittorgarh/sitemap_{code}.xml")
        upsert_data_source(
            db,
            source_code=f"DS-09-SM-{code}",
            source_name=f"Chittorgarh IPO URL Sitemap (a={code})",
            provider="Chittorgarh.com",
            source_url=u,
            retrieval_timestamp=ts,
            observation_date=ts.date().isoformat(),
            original_filename=f"sitemap_{code}.xml",
            sha256_checksum=digest,
        )
        locs = re.findall(r"<loc>(https://www\.chittorgarh\.com/ipo/[^<]+)</loc>", raw.decode("utf-8", errors="replace"))
        for loc in locs:
            m = re.search(r"/ipo/([a-z0-9-]+?)(?:-ipo)?/\d+/", loc)
            if m:
                slug = m.group(1).replace("-", " ")
                url_map[_norm_name(slug)] = loc
    return url_map


def fetch_screener_recent_ipos(db: Session, start_page: int = 12, end_page: int = 50) -> list[dict]:
    """Politely fetch and cache Screener recent IPO pages covering late 2023 to 2025."""
    rows: list[dict] = []
    seen_paths: set[str] = set()
    for p in range(start_page, end_page + 1):
        u = SCREENER_RECENT_FMT.format(page=p)
        for attempt in range(4):
            try:
                _, raw, _, _ = fetch_and_cache(u, f"screener/ipo_recent_p{p}.html")
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 429:
                    time.sleep(2.5 * (attempt + 1))
                    continue
                raise
        else:
            continue
        soup = BeautifulSoup(raw.decode("utf-8", errors="replace"), "lxml")
        for tr in soup.select("table tr")[1:]:
            tds = tr.find_all("td")
            if len(tds) < 6:
                continue
            a = tds[0].find("a")
            name = tds[0].get_text(" ", strip=True)
            href = a["href"] if a and a.has_attr("href") else ""
            if href in seen_paths:
                continue
            seen_paths.add(href)
            if name.endswith("SME") or " SME " in f" {name} ":
                continue
            dt_str = tds[1].get_text(" ", strip=True)
            try:
                ldt = dt.datetime.strptime(dt_str, "%d %b %Y").date()
            except ValueError:
                continue
            if not (dt.date(2022, 4, 1) <= ldt <= dt.date(2025, 10, 31)):
                continue
            ipo_price_txt = re.sub(r"[^\d.]", "", tds[3].get_text(strip=True))
            mcap_txt = re.sub(r"[^\d.]", "", tds[2].get_text(strip=True))
            rows.append(
                {
                    "screener_name": name,
                    "listing_date": ldt,
                    "ipo_mcap_cr": float(mcap_txt) if mcap_txt else None,
                    "ipo_price": float(ipo_price_txt) if ipo_price_txt else None,
                    "screener_path": href,
                    "norm_name": _norm_name(name),
                }
            )
        time.sleep(0.35)

    upsert_data_source(
        db,
        source_code="DS-10-SCREENER-IPO",
        source_name="Screener.in Recent Mainboard IPO Directory",
        provider="Screener.in",
        source_url="https://www.screener.in/ipo/recent/",
        retrieval_timestamp=dt.datetime.now(dt.timezone.utc),
        data_period="2023-12 to 2025-10",
        original_filename="ipo_recent_p*.html",
    )
    return rows


def build_eligible_universe(db: Session) -> pd.DataFrame:
    """Construct reproducible eligible Indian mainboard IPO universe (2022-04-01..2025-10-31)."""
    eq_df = fetch_nse_equity_master(db)
    eq_df = eq_df[
        (eq_df["LISTING_DATE"] >= dt.date(2022, 4, 1))
        & (eq_df["LISTING_DATE"] <= dt.date(2025, 10, 31))
        & (eq_df["SERIES"].isin(["EQ", "BE"]))
    ].copy()
    eq_df["norm_name"] = eq_df["NAME OF COMPANY"].apply(_norm_name)

    ch_urls = fetch_chittorgarh_ipo_urls(db)
    sc_rows = fetch_screener_recent_ipos(db)
    sc_by_date: dict[dt.date, list[dict]] = {}
    for r in sc_rows:
        sc_by_date.setdefault(r["listing_date"], []).append(r)

    universe_records: list[dict] = []
    for _, row in eq_df.iterrows():
        sym = row["SYMBOL"]
        isin = row["ISIN NUMBER"]
        ldt = row["LISTING_DATE"]
        cname = row["NAME OF COMPANY"]
        nn = row["norm_name"]

        # Match Chittorgarh IPO URL
        ch_url = ch_urls.get(nn)
        if not ch_url:
            # token overlap match
            tokens = set(nn.split())
            if len(tokens) >= 1:
                for k, v in ch_urls.items():
                    kt = set(k.split())
                    if tokens == kt or (len(tokens) >= 2 and tokens.issubset(kt)):
                        ch_url = v
                        break

        # Match Screener listing-date + name
        sc_match = None
        for cand in sc_by_date.get(ldt, []):
            ctok = set(cand["norm_name"].split())
            ntok = set(nn.split())
            if ctok & ntok:
                sc_match = cand
                break

        # Include in eligible IPO universe if confirmed as IPO by Screener OR Chittorgarh
        is_confirmed_ipo = bool(ch_url or sc_match)
        universe_records.append(
            {
                "isin": isin,
                "nse_symbol": sym,
                "legal_name": cname,
                "series": row["SERIES"],
                "listing_date": ldt.isoformat(),
                "face_value": row["FACE VALUE"],
                "ipo_price": sc_match["ipo_price"] if sc_match else None,
                "ipo_mcap_cr": sc_match["ipo_mcap_cr"] if sc_match else None,
                "screener_path": sc_match["screener_path"] if sc_match else "",
                "chittorgarh_url": ch_url or "",
                "confirmed_ipo": is_confirmed_ipo,
            }
        )

    udf = pd.DataFrame(universe_records)
    eligible = udf[udf["confirmed_ipo"]].sort_values("listing_date").reset_index(drop=True)
    out_csv = MANIFESTS_DIR / "eligible_mainboard_universe.csv"
    eligible.to_csv(out_csv, index=False)
    all_csv = MANIFESTS_DIR / "nse_listings_screened_2022_2025.csv"
    udf.to_csv(all_csv, index=False)
    return eligible
