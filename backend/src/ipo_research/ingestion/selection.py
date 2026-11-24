"""Reproducible stratified sample selection and selection-report export (PRD §4.1 & §4.10)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ipo_research.config import MANIFESTS_DIR


@dataclass(frozen=True)
class FeaturedIPOSpec:
    """Stratified mainboard IPO specification anchored by immutable ISIN."""

    symbol: str
    isin: str
    display_name: str
    sector: str
    industry: str
    sector_index_name: str
    icdr_regulation: str  # "6(1)" or "6(2)"
    listing_stratum: str  # Strong Gain, Moderate Gain, Flat/Near-Issue, Listing Discount
    groww_slug: str
    chittorgarh_url: str
    inclusion_reason: str
    prior_symbols: tuple[str, ...] = ()


# 20 stratified Indian mainboard IPOs (post-April 2022 unified regulatory regime; >=260 trading sessions through Nov 2026)
FEATURED_IPOS: tuple[FeaturedIPOSpec, ...] = (
    # --- Stratum 1: Strong Listing Gains (> +30%) ---
    FeaturedIPOSpec(
        symbol="TATATECH",
        isin="INE142M01025",
        display_name="Tata Technologies Ltd",
        sector="Information Technology",
        industry="Engineering R&D & Digital Services",
        sector_index_name="Nifty IT",
        icdr_regulation="6(1)",
        listing_stratum="Strong Gain (>30%)",
        groww_slug="tata-technologies-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/tata-technologies-ipo/1418/",
        inclusion_reason="Large pure-OFS IT engineering IPO with extreme listing pop (+140%) and 69.4x subscription.",
    ),
    FeaturedIPOSpec(
        symbol="PREMIERENE",
        isin="INE0BS701011",
        display_name="Premier Energies Ltd",
        sector="Energy & Renewables",
        industry="Solar Cells & Modules Manufacturing",
        sector_index_name="Nifty Energy",
        icdr_regulation="6(1)",
        listing_stratum="Strong Gain (>30%)",
        groww_slug="premier-energies-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/premier-energies-ipo/1818/",
        inclusion_reason="Large renewable manufacturing IPO with +120% listing gain and 73.8x subscription.",
    ),
    FeaturedIPOSpec(
        symbol="BAJAJHFL",
        isin="INE377Y01014",
        display_name="Bajaj Housing Finance Ltd",
        sector="Financial Services",
        industry="Housing Finance (NBFC)",
        sector_index_name="Nifty Financial Services",
        icdr_regulation="6(1)",
        listing_stratum="Strong Gain (>30%)",
        groww_slug="bajaj-housing-finance-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/bajaj-housing-finance-ipo/1822/",
        inclusion_reason="Mega housing-finance IPO (INR 6,560 Cr) with +114.3% listing pop and 63.5x subscription.",
    ),
    FeaturedIPOSpec(
        symbol="DOMS",
        isin="INE321T01012",
        display_name="DOMS Industries Ltd",
        sector="Consumer & FMCG",
        industry="Stationery & Art Products",
        sector_index_name="Nifty FMCG",
        icdr_regulation="6(1)",
        listing_stratum="Strong Gain (>30%)",
        groww_slug="doms-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/doms-ipo/1581/",
        inclusion_reason="Mid/large consumer-goods IPO (+77.2% listing gain, 69.1x retail subscription).",
    ),
    FeaturedIPOSpec(
        symbol="MOBIKWIK",
        isin="INE0HLU01028",
        display_name="One MobiKwik Systems Ltd",
        sector="Financial Services",
        industry="Digital Payments & Fintech",
        sector_index_name="Nifty Financial Services",
        icdr_regulation="6(2)",
        listing_stratum="Strong Gain (>30%)",
        groww_slug="mobikwik-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/mobikwik-ipo/1928/",
        inclusion_reason="Small/mid pure-fresh Reg 6(2) fintech IPO with heavy retail oversubscription (113.4x) and +57.7% pop.",
    ),
    FeaturedIPOSpec(
        symbol="IREDA",
        isin="INE202E01016",
        display_name="Indian Renewable Energy Dev. Agency Ltd",
        sector="Financial Services",
        industry="PSU Renewable Energy Financing",
        sector_index_name="Nifty Financial Services",
        icdr_regulation="6(1)",
        listing_stratum="Strong Gain (>30%)",
        groww_slug="ireda-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/ireda-ipo/1569/",
        inclusion_reason="Large PSU green-finance IPO (+56.3% listing gain) capturing post-listing momentum and retail participation.",
    ),
    # --- Stratum 2: Moderate Listing Gains (+5% to +50%) ---
    FeaturedIPOSpec(
        symbol="INDGN",
        isin="INE065X01017",
        display_name="Indegene Ltd",
        sector="Healthcare",
        industry="Life-Sciences Commercialization Tech",
        sector_index_name="Nifty Pharma",
        icdr_regulation="6(1)",
        listing_stratum="Moderate Gain (5-50%)",
        groww_slug="indegene-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/indegene-ipo/1713/",
        inclusion_reason="Healthcare technology IPO (+44.9% listing gain) providing sector diversity.",
    ),
    FeaturedIPOSpec(
        symbol="ABDL",
        isin="INE552Z01027",
        display_name="Allied Blenders and Distillers Ltd",
        sector="Consumer & FMCG",
        industry="Alcoholic Beverages",
        sector_index_name="Nifty FMCG",
        icdr_regulation="6(1)",
        listing_stratum="Moderate Gain (5-50%)",
        groww_slug="allied-blenders-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/allied-blenders-ipo/1580/",
        inclusion_reason="Consumer FMCG IPO with moderate listing pop (+13.9%) and modest retail subscription (4.3x).",
    ),
    FeaturedIPOSpec(
        symbol="GARUDA",
        isin="INE108X01018",
        display_name="Garuda Construction & Engineering Ltd",
        sector="Infrastructure",
        industry="Civil Construction & EPC",
        sector_index_name="Nifty Infrastructure",
        icdr_regulation="6(1)",
        listing_stratum="Moderate Gain (5-50%)",
        groww_slug="garuda-construction-and-engineering-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/garuda-construction-and-engineering-ipo/1883/",
        inclusion_reason="Small mainboard IPO (INR 264 Cr) with +10.5% listing gain testing small-issue anchor/retail exit sensitivity.",
    ),
    FeaturedIPOSpec(
        symbol="SWIGGY",
        isin="INE00H001014",
        display_name="Swiggy Ltd",
        sector="Consumer Tech",
        industry="Food Delivery & Quick Commerce",
        sector_index_name="Nifty India Consumption",
        icdr_regulation="6(2)",
        listing_stratum="Moderate Gain (5-50%)",
        groww_slug="swiggy-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/swiggy-ipo/1896/",
        inclusion_reason="Mega Reg 6(2) new-age tech IPO (INR 11,327 Cr) with modest +7.7% open and 1.08x retail subscription.",
    ),
    FeaturedIPOSpec(
        symbol="NIVABUPA",
        isin="INE995S01015",
        display_name="Niva Bupa Health Insurance Co. Ltd",
        sector="Financial Services",
        industry="Health Insurance",
        sector_index_name="Nifty Financial Services",
        icdr_regulation="6(2)",
        listing_stratum="Moderate Gain (5-50%)",
        groww_slug="niva-bupa-health-insurance-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/niva-bupa-health-insurance-ipo/1899/",
        inclusion_reason="Large Reg 6(2) insurance IPO with low oversubscription (1.68x) and +5.6% listing open.",
    ),
    # --- Stratum 3: Flat / Near-Issue (-5% to +5%) ---
    FeaturedIPOSpec(
        symbol="NTPCGREEN",
        isin="INE0ONG01011",
        display_name="NTPC Green Energy Ltd",
        sector="Energy & Renewables",
        industry="Renewable Power Generation",
        sector_index_name="Nifty Energy",
        icdr_regulation="6(1)",
        listing_stratum="Flat / Near-Issue (-5% to +5%)",
        groww_slug="ntpc-green-energy-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/ntpc-green-energy-ipo/1902/",
        inclusion_reason="Mega pure-fresh PSU renewables IPO (INR 10,000 Cr) with +3.2% flat open and 2.39x subscription.",
    ),
    FeaturedIPOSpec(
        symbol="BLACKBUCK",
        isin="INE0UIZ01018",
        display_name="Zinka Logistics Solutions Ltd (BlackBuck)",
        sector="Logistics & Tech",
        industry="Digital Freight Platform",
        sector_index_name="Nifty Infrastructure",
        icdr_regulation="6(2)",
        listing_stratum="Flat / Near-Issue (-5% to +5%)",
        groww_slug="blackbuck-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/blackbuck-ipo/1904/",
        inclusion_reason="Reg 6(2) digital logistics IPO with +2.9% flat open and weak NII demand (0.20x).",
    ),
    FeaturedIPOSpec(
        symbol="OLAELEC",
        isin="INE0LXG01040",
        display_name="Ola Electric Mobility Ltd",
        sector="Automobiles & EV",
        industry="Electric Two-Wheelers",
        sector_index_name="Nifty Auto",
        icdr_regulation="6(2)",
        listing_stratum="Flat / Near-Issue (-5% to +5%)",
        groww_slug="ola-electric-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/ola-electric-ipo/1765/",
        inclusion_reason="Mega Reg 6(2) EV IPO listing exactly at issue price (0.0% open) followed by high volatility and drawdown.",
    ),
    FeaturedIPOSpec(
        symbol="HYUNDAI",
        isin="INE0V6F01027",
        display_name="Hyundai Motor India Ltd",
        sector="Automobiles & EV",
        industry="Passenger Vehicles OEM",
        sector_index_name="Nifty Auto",
        icdr_regulation="6(1)",
        listing_stratum="Flat / Near-Issue (-5% to +5%)",
        groww_slug="hyundai-motor-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/hyundai-motor-ipo/1879/",
        inclusion_reason="India's largest pure-OFS auto IPO (INR 27,870 Cr) with undersubscribed retail quota (0.48x) and -1.3% open.",
    ),
    # --- Stratum 4: Listing Discounts (<= -5%) ---
    FeaturedIPOSpec(
        symbol="AFCONS",
        isin="INE101I01011",
        display_name="Afcons Infrastructure Ltd",
        sector="Infrastructure",
        industry="Heavy Civil Infrastructure",
        sector_index_name="Nifty Infrastructure",
        icdr_regulation="6(1)",
        listing_stratum="Listing Discount (<=-5%)",
        groww_slug="afcons-infrastructure-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/afcons-infrastructure-ipo/1881/",
        inclusion_reason="Mega EPC IPO (INR 5,430 Cr) listing at -8.0% discount with 0.92x retail subscription.",
    ),
    FeaturedIPOSpec(
        symbol="AJAXENGG",
        isin="INE274Y01021",
        display_name="Ajax Engineering Ltd",
        sector="Capital Goods",
        industry="Concrete Equipment Manufacturing",
        sector_index_name="Nifty Infrastructure",
        icdr_regulation="6(1)",
        listing_stratum="Listing Discount (<=-5%)",
        groww_slug="ajax-engineering-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/ajax-engineering-ipo/1983/",
        inclusion_reason="Pure-OFS capital goods IPO listing at -8.4% discount despite 11.6x QIB demand.",
    ),
    FeaturedIPOSpec(
        symbol="LAXMIINDIA",
        isin="INE06WU01019",
        display_name="Laxmi India Finance Ltd",
        sector="Financial Services",
        industry="MSME & Vehicle NBFC",
        sector_index_name="Nifty Financial Services",
        icdr_regulation="6(1)",
        listing_stratum="Listing Discount (<=-5%)",
        groww_slug="laxmi-india-finance-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/laxmi-india-finance-ipo/2030/",
        inclusion_reason="Small-size NBFC IPO (INR 254 Cr) listing at -13.0% discount testing retail loss-holding behaviour.",
    ),
    FeaturedIPOSpec(
        symbol="ACMESOLAR",
        isin="INE622W01025",
        display_name="ACME Solar Holdings Ltd",
        sector="Energy & Renewables",
        industry="Utility-Scale Solar & Wind",
        sector_index_name="Nifty Energy",
        icdr_regulation="6(1)",
        listing_stratum="Listing Discount (<=-5%)",
        groww_slug="acme-solar-holdings-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/acme-solar-holdings-ipo/1897/",
        inclusion_reason="Large renewable IPP IPO listing at -13.2% discount contrasting directly with NTPCGREEN and PREMIERENE.",
    ),
    FeaturedIPOSpec(
        symbol="RKSWAMY",
        isin="INE0NQ801033",
        display_name="R K Swamy Ltd",
        sector="Media & Services",
        industry="Integrated Marketing & Analytics",
        sector_index_name="Nifty Media",
        icdr_regulation="6(1)",
        listing_stratum="Listing Discount (<=-5%)",
        groww_slug="rk-swamy-ipo",
        chittorgarh_url="https://www.chittorgarh.com/ipo/r-k-swamy-ipo/1620/",
        inclusion_reason="Small-cap media/marketing IPO with 33.3x retail demand yet -13.2% listing discount (oversubscription-discount divergence).",
    ),
)


def export_company_selection_report(
    universe_df: pd.DataFrame,
    ipo_metrics: dict[str, dict],
    quality_map: dict[str, dict],
) -> Path:
    """Export reproducible inclusion/exclusion selection report (PRD §4.10)."""
    featured_map = {spec.symbol: spec for spec in FEATURED_IPOS}
    rows: list[dict] = []
    for _, u in universe_df.iterrows():
        sym = u["nse_symbol"]
        spec = featured_map.get(sym)
        if spec:
            m = ipo_metrics.get(spec.isin, {})
            q = quality_map.get(spec.isin, {})
            rows.append(
                {
                    "company": spec.display_name,
                    "symbol": sym,
                    "isin": spec.isin,
                    "sector": spec.sector,
                    "listing_date": u["listing_date"],
                    "listing_gain_pct": m.get("listing_gain_pct"),
                    "data_coverage_pct": q.get("completeness_pct"),
                    "investor_category_info": "Subscription multiples (DS-09/Groww) + ICDR quota/RHP",
                    "delivery_info": "Available (NSE sec_bhavdata_full)",
                    "financial_info": "Available (Screener / Groww RHP)",
                    "inclusion_status": "INCLUDED",
                    "stratum": spec.listing_stratum,
                    "reason": spec.inclusion_reason,
                }
            )
        else:
            rows.append(
                {
                    "company": u["legal_name"],
                    "symbol": sym,
                    "isin": u["isin"],
                    "sector": "Universe Screened",
                    "listing_date": u["listing_date"],
                    "listing_gain_pct": None,
                    "data_coverage_pct": None,
                    "investor_category_info": "Screened in universe",
                    "delivery_info": "Available on NSE",
                    "financial_info": "Not ingested (outside 20-IPO quota)",
                    "inclusion_status": "EXCLUDED",
                    "stratum": "Unselected universe",
                    "reason": "Outside 20-company stratified quota capacity after filling balanced listing-gain, size, and sector cells.",
                }
            )

    out_path = MANIFESTS_DIR / "company_selection_report.csv"
    pd.DataFrame(rows).to_csv(out_path, index=False)
    return out_path
