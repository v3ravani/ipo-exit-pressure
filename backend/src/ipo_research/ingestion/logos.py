"""Official company logo acquisition and provenance manifest (PRD §4.11)."""

from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from ipo_research.config import HTTP_HEADERS, LOGOS_DIR, MANIFESTS_DIR
from ipo_research.db.models import Company

_LOGGER = logging.getLogger(__name__)

_EXT_MAP = {
    "image/svg+xml": ".svg",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/x-icon": ".ico",
    "image/vnd.microsoft.icon": ".ico",
}


def _download_bytes(url: str, timeout: int = 12) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers=HTTP_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        ct = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        return resp.read(), ct


def fetch_official_logo_for_company(
    db: Session, company: Company, fallback_logo_url: str | None = None
) -> dict:
    """Attempt official company website / IR logo retrieval, else verified fallback."""
    candidates: list[tuple[str, str]] = []
    if company.website_url:
        try:
            html_bytes, _ = _download_bytes(company.website_url, timeout=10)
            soup = BeautifulSoup(html_bytes.decode("utf-8", errors="replace"), "lxml")
            # 1. Inspect explicit <img> tags with logo in class/id/alt/src
            for img in soup.find_all("img"):
                src = img.get("src") or img.get("data-src") or ""
                meta_txt = " ".join(
                    [
                        src,
                        img.get("alt", ""),
                        " ".join(img.get("class", [])),
                        img.get("id", ""),
                    ]
                ).lower()
                if "logo" in meta_txt and src and not src.startswith("data:"):
                    candidates.append((urllib.parse.urljoin(company.website_url, src), "Official website logo"))
            # 2. High-res apple-touch-icon / SVG icon fallback on official domain
            for link in soup.find_all("link", rel=True):
                rels = " ".join(link.get("rel", [])).lower()
                href = link.get("href", "")
                if href and ("apple-touch-icon" in rels or ("icon" in rels and ".svg" in href.lower())):
                    candidates.append((urllib.parse.urljoin(company.website_url, href), "Official website icon"))
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("Logo scrape failed for %s: %s", company.nse_symbol, exc)

    if fallback_logo_url:
        candidates.append((fallback_logo_url, "Verified exchange/issuer profile logo"))

    symbol_lower = company.nse_symbol.lower()
    for img_url, attribution in candidates:
        try:
            data, ct = _download_bytes(img_url, timeout=10)
            if len(data) < 200:
                continue
            ext = _EXT_MAP.get(ct)
            if not ext:
                path_ext = Path(urllib.parse.urlparse(img_url).path).suffix.lower()
                ext = path_ext if path_ext in {".svg", ".png", ".jpg", ".jpeg", ".webp", ".ico"} else ".png"
            if ext == ".ico":
                continue
            fname = f"{symbol_lower}{ext}"
            dest = LOGOS_DIR / fname
            dest.write_bytes(data)
            company.logo_path = f"assets/logos/{fname}"
            company.logo_source_url = img_url
            company.logo_status = "verified"
            db.flush()
            return {
                "symbol": company.nse_symbol,
                "isin": company.isin,
                "company": company.display_name,
                "logo_file": company.logo_path,
                "original_source": img_url,
                "attribution": attribution,
                "verification_status": "verified",
            }
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("Logo download failed for %s (%s): %s", company.nse_symbol, img_url, exc)
            continue

    company.logo_path = None
    company.logo_source_url = None
    company.logo_status = "fallback_monogram"
    db.flush()
    return {
        "symbol": company.nse_symbol,
        "isin": company.isin,
        "company": company.display_name,
        "logo_file": None,
        "original_source": company.website_url or "",
        "attribution": "Unobtrusive monogram fallback (official vector/raster not directly downloadable)",
        "verification_status": "fallback",
    }


def export_logo_manifest(records: list[dict]) -> Path:
    """Persist data/manifests/logo_manifest.json."""
    out = MANIFESTS_DIR / "logo_manifest.json"
    out.write_text(json.dumps(records, indent=2), encoding="utf-8")
    return out
