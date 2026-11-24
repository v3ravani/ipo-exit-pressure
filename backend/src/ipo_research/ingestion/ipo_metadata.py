"""IPO metadata, subscription, allocation, and financial statement extractors."""

from __future__ import annotations

import datetime as dt
import json
import re
import time
import urllib.error
from dataclasses import dataclass

from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from ipo_research.ingestion.provenance import fetch_and_cache, upsert_data_source

GROWW_IPO_FMT = "https://groww.in/ipo/{slug}"
FIVEPAISA_IPO_FMT = "https://www.5paisa.com/ipo/{slug}"
SCREENER_CONS_FMT = "https://www.screener.in/company/{symbol}/consolidated/"
SCREENER_STND_FMT = "https://www.screener.in/company/{symbol}/"


@dataclass
class ParsedIPODetails:
    """Structured primary-offer metadata parsed from verified public filings/pages."""

    isin: str
    symbol: str
    legal_name: str
    display_name: str
    sector: str
    industry: str
    sector_index_name: str
    icdr_regulation: str
    ipo_open_date: dt.date | None
    ipo_close_date: dt.date | None
    allotment_date: dt.date | None
    listing_date: dt.date
    price_band_low: float | None
    price_band_high: float | None
    issue_price: float
    face_value: float | None
    lot_size: int | None
    issue_size_cr: float
    fresh_issue_cr: float
    ofs_issue_cr: float
    total_issue_shares: int | None
    post_issue_shares: int | None
    lead_manager: str | None
    business_description: str | None
    website_url: str | None
    rhp_url: str | None
    source_url: str
    qib_x: float | None
    nii_x: float | None
    snii_x: float | None
    bnii_x: float | None
    retail_x: float | None
    employee_x: float | None
    total_x: float | None
    anchor_pct: float | None
    qib_ex_anchor_pct: float | None
    nii_pct: float | None
    retail_pct: float | None


def parse_groww_ipo(db: Session, slug: str) -> dict | None:
    """Fetch and parse structured __NEXT_DATA__ ipoData JSON from Groww."""
    url = GROWW_IPO_FMT.format(slug=slug)
    try:
        _, raw, digest, ts = fetch_and_cache(url, f"groww/{slug}.json.html")
    except urllib.error.HTTPError as exc:
        if exc.code in (404, 410):
            return None
        raise
    html = raw.decode("utf-8", errors="replace")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL)
    if not m:
        return None
    data = json.loads(m.group(1))
    ipo_data = data.get("props", {}).get("pageProps", {}).get("ipoData")
    if not ipo_data:
        return None
    upsert_data_source(
        db,
        source_code=f"DS-GROWW-{slug[:40]}",
        source_name=f"Groww IPO Structured Offer Metadata ({slug})",
        provider="Groww (RHP/Exchange Summary)",
        source_url=url,
        retrieval_timestamp=ts,
        observation_date=ts.date().isoformat(),
        original_filename=f"{slug}.json.html",
        sha256_checksum=digest,
    )
    return ipo_data


def parse_chittorgarh_ipo_page(db: Session, url: str, key: str) -> dict:
    """Extract Fresh/OFS split, pre/post shares, lead manager, and KPIs from Chittorgarh HTML."""
    _, raw, digest, ts = fetch_and_cache(url, f"chittorgarh/{key}.html")
    upsert_data_source(
        db,
        source_code=f"DS-CHIT-{key[:40]}",
        source_name=f"Chittorgarh IPO Detail Record ({key})",
        provider="Chittorgarh.com",
        source_url=url,
        retrieval_timestamp=ts,
        observation_date=ts.date().isoformat(),
        original_filename=f"{key}.html",
        sha256_checksum=digest,
    )
    html = raw.decode("utf-8", errors="replace")
    soup = BeautifulSoup(html, "lxml")
    txt = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))

    out: dict = {"url": url}
    # Extract key numeric facts using clean table rows
    for tr in soup.select("table tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        if len(cells) >= 2:
            k_lbl = cells[0].strip().lower()
            v_val = cells[1].strip()
            if "issue price" in k_lbl and "issue_price" not in out:
                m = re.search(r"([\d,]+(?:\.\d+)?)", v_val)
                if m:
                    out["issue_price"] = float(m.group(1).replace(",", ""))
            elif "price band" in k_lbl:
                nums = re.findall(r"([\d,]+(?:\.\d+)?)", v_val)
                if len(nums) >= 2:
                    out["price_band_low"] = float(nums[0].replace(",", ""))
                    out["price_band_high"] = float(nums[1].replace(",", ""))
            elif "total issue size" in k_lbl or k_lbl == "issue size":
                m_sh = re.search(r"([\d,]+)\s*shares", v_val, re.IGNORECASE)
                m_cr = re.search(r"₹\s*([\d,]+(?:\.\d+)?)\s*Cr", v_val, re.IGNORECASE)
                if m_sh:
                    out["total_issue_shares"] = int(m_sh.group(1).replace(",", ""))
                if m_cr:
                    out["issue_size_cr"] = float(m_cr.group(1).replace(",", ""))
            elif "fresh issue" in k_lbl:
                m_cr = re.search(r"₹\s*([\d,]+(?:\.\d+)?)\s*Cr", v_val, re.IGNORECASE)
                m_sh = re.search(r"([\d,]+)\s*shares", v_val, re.IGNORECASE)
                if m_cr:
                    out["fresh_issue_cr"] = float(m_cr.group(1).replace(",", ""))
                if m_sh:
                    out["fresh_issue_shares"] = int(m_sh.group(1).replace(",", ""))
            elif "offer for sale" in k_lbl:
                m_cr = re.search(r"₹\s*([\d,]+(?:\.\d+)?)\s*Cr", v_val, re.IGNORECASE)
                m_sh = re.search(r"([\d,]+)\s*shares", v_val, re.IGNORECASE)
                if m_cr:
                    out["ofs_issue_cr"] = float(m_cr.group(1).replace(",", ""))
                if m_sh:
                    out["ofs_issue_shares"] = int(m_sh.group(1).replace(",", ""))
            elif "share holding post issue" in k_lbl or "post issue" in k_lbl and "shares" in v_val.lower():
                m_sh = re.search(r"([\d,]+)\s*shares", v_val, re.IGNORECASE)
                if m_sh:
                    out["post_issue_shares"] = int(m_sh.group(1).replace(",", ""))
            elif "lot size" in k_lbl:
                m = re.search(r"([\d,]+)", v_val)
                if m:
                    out["lot_size"] = int(m.group(1).replace(",", ""))
            elif "face value" in k_lbl:
                m = re.search(r"([\d,]+(?:\.\d+)?)", v_val)
                if m:
                    out["face_value"] = float(m.group(1).replace(",", ""))
            elif "listing date" in k_lbl:
                out["listing_date_str"] = v_val
            elif "ipo date" in k_lbl or "issue open" in k_lbl:
                out["ipo_date_str"] = v_val

    # Capture QIB/NII/Retail quota percentages if mentioned in text
    for pat, key_out in [
        (r"QIB\s+Shares\s+Offered[^\d]{0,30}([\d.]+)%", "qib_quota_pct"),
        (r"NII\s*\(HNI\)\s+Shares\s+Offered[^\d]{0,30}([\d.]+)%", "nii_quota_pct"),
        (r"Retail\s+Shares\s+Offered[^\d]{0,30}([\d.]+)%", "retail_quota_pct"),
        (r"Anchor\s+Investors?\s+Shares\s+Offered[^\d]{0,30}([\d.]+)%", "anchor_quota_pct"),
    ]:
        m = re.search(pat, txt, re.IGNORECASE)
        if m:
            out[key_out] = float(m.group(1))
    return out


def fetch_screener_fundamentals(db: Session, symbol: str) -> dict:
    """Fetch annual P&L, Balance Sheet, Ratios, and Shareholding from Screener.in."""
    for attempt in range(4):
        try:
            url = SCREENER_CONS_FMT.format(symbol=symbol)
            _, raw, digest, ts = fetch_and_cache(url, f"screener/company_{symbol}_cons.html")
            html = raw.decode("utf-8", errors="replace")
            if "Profit & Loss" not in html:
                url = SCREENER_STND_FMT.format(symbol=symbol)
                _, raw, digest, ts = fetch_and_cache(url, f"screener/company_{symbol}_stnd.html")
                html = raw.decode("utf-8", errors="replace")
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                time.sleep(2.5 * (attempt + 1))
                continue
            if exc.code == 404:
                url = SCREENER_STND_FMT.format(symbol=symbol)
                _, raw, digest, ts = fetch_and_cache(url, f"screener/company_{symbol}_stnd.html")
                html = raw.decode("utf-8", errors="replace")
                break
            raise
    else:
        return {}

    upsert_data_source(
        db,
        source_code=f"DS-SCREENER-{symbol}",
        source_name=f"Screener.in Financial Statements & Shareholding ({symbol})",
        provider="Screener.in",
        source_url=url,
        retrieval_timestamp=ts,
        observation_date=ts.date().isoformat(),
        original_filename=f"company_{symbol}.html",
        sha256_checksum=digest,
    )

    soup = BeautifulSoup(html, "lxml")
    result: dict = {"url": url, "ratios": {}, "annual": {}, "shareholding": {}}

    # Top ratios (Market Cap, ROE, ROCE, Stock P/E, Book Value)
    for li in soup.select("#top-ratios li"):
        name_el = li.select_one(".name")
        val_el = li.select_one(".number")
        if name_el and val_el:
            k = name_el.get_text(" ", strip=True)
            v = val_el.get_text(" ", strip=True).replace(",", "")
            try:
                result["ratios"][k] = float(v)
            except ValueError:
                pass

    # Website link
    for a in soup.select(".company-links a"):
        href = a.get("href", "")
        if href.startswith("http") and "bseindia" not in href and "nseindia" not in href:
            result["website_url"] = href
            break

    # Sector / Industry breadcrumb
    peers_sec = soup.select("#peers a")
    if peers_sec:
        result["sector_tags"] = [a.get_text(" ", strip=True) for a in peers_sec[:3]]

    # Parse P&L, Balance Sheet, Shareholding tables
    def parse_section_table(sec_id: str) -> dict[str, dict[str, float | None]]:
        sec = soup.select_one(f"section#{sec_id} table")
        if not sec:
            return {}
        headers = [th.get_text(" ", strip=True) for th in sec.select("thead th")]
        out_tbl: dict[str, dict[str, float | None]] = {}
        for tr in sec.select("tbody tr"):
            cols = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            if not cols:
                continue
            metric = cols[0].rstrip("+").strip()
            vals: dict[str, float | None] = {}
            for h_col, val_s in zip(headers[1:], cols[1:]):
                clean = val_s.replace(",", "").replace("%", "").strip()
                try:
                    vals[h_col] = float(clean)
                except ValueError:
                    vals[h_col] = None
            out_tbl[metric] = vals
        return out_tbl

    result["pnl"] = parse_section_table("profit-loss")
    result["balance_sheet"] = parse_section_table("balance-sheet")
    result["ratios_table"] = parse_section_table("ratios")
    result["shareholding"] = parse_section_table("shareholding")
    return result
