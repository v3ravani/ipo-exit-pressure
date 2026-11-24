"""Configuration and canonical constants for the IPO Exit Pressure research platform."""

from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MANIFESTS_DIR = DATA_DIR / "manifests"
SCHEMAS_DIR = DATA_DIR / "schemas"
ASSETS_DIR = ROOT_DIR / "assets"
LOGOS_DIR = ASSETS_DIR / "logos"
RESEARCH_DIR = ROOT_DIR / "research"

DEFAULT_DB_PATH = PROCESSED_DATA_DIR / "ipo_research.db"
DATABASE_URL = os.environ.get("IPO_DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")

DATASET_VERSION = "v1.0.0-real-nse"
MODEL_VERSION = "v1.0.0-pooled-liq"

SEBI_APRIL_2022_REFORM_DATE = "2022-04-01"

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
}

EVENT_HORIZONS = [5, 10, 20, 30, 60, 90, 180, 252]

for _d in (RAW_DATA_DIR, PROCESSED_DATA_DIR, MANIFESTS_DIR, SCHEMAS_DIR, LOGOS_DIR):
    _d.mkdir(parents=True, exist_ok=True)
