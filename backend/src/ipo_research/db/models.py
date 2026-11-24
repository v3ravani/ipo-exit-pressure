"""Relational SQLAlchemy schema covering all 16 PRD §4.7 entities plus symbol history."""

from __future__ import annotations

from datetime import date, datetime
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base declarative class for all research tables."""


class DataSource(Base):
    """Provenance record for every raw file, API fetch, or regulatory reference."""

    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    source_name: Mapped[str] = mapped_column(String(256))
    provider: Mapped[str] = mapped_column(String(128))
    source_url: Mapped[str] = mapped_column(Text)
    retrieval_timestamp: Mapped[datetime] = mapped_column(DateTime)
    observation_date: Mapped[str | None] = mapped_column(String(64), nullable=True)
    data_period: Mapped[str | None] = mapped_column(String(64), nullable=True)
    original_filename: Mapped[str | None] = mapped_column(String(256), nullable=True)
    sha256_checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    processing_version: Mapped[str] = mapped_column(String(32), default="v1.0.0")
    validation_status: Mapped[str] = mapped_column(String(32), default="verified")
    license_notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Company(Base):
    """Immutable ISIN-keyed issuer master record."""

    __tablename__ = "companies"

    isin: Mapped[str] = mapped_column(String(16), primary_key=True)
    legal_name: Mapped[str] = mapped_column(String(256))
    display_name: Mapped[str] = mapped_column(String(160))
    nse_symbol: Mapped[str] = mapped_column(String(32), index=True)
    bse_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    series: Mapped[str] = mapped_column(String(8), default="EQ")
    sector: Mapped[str] = mapped_column(String(128))
    industry: Mapped[str] = mapped_column(String(160))
    sector_index_name: Mapped[str] = mapped_column(String(128))
    business_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    website_url: Mapped[str | None] = mapped_column(String(256), nullable=True)
    logo_path: Mapped[str | None] = mapped_column(String(256), nullable=True)
    logo_source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_status: Mapped[str] = mapped_column(String(32), default="pending")
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    inclusion_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    ipo: Mapped["IPO"] = relationship(back_populates="company", uselist=False)
    symbol_history: Mapped[list["SymbolHistory"]] = relationship(back_populates="company")


class SymbolHistory(Base):
    """Tracks symbol renames (e.g., ZOMATO -> ETERNAL) so bhavcopy joins never drop rows."""

    __tablename__ = "symbol_history"
    __table_args__ = (UniqueConstraint("isin", "symbol", name="uq_isin_symbol"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), index=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(256), nullable=True)

    company: Mapped["Company"] = relationship(back_populates="symbol_history")


class IPO(Base):
    """Mainboard IPO event-level metadata."""

    __tablename__ = "ipos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), unique=True, index=True)
    exchange: Mapped[str] = mapped_column(String(32), default="NSE, BSE")
    icdr_regulation: Mapped[str] = mapped_column(String(16))  # "6(1)" or "6(2)"
    regime_post_apr2022: Mapped[bool] = mapped_column(Boolean, default=True)
    ipo_open_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    ipo_close_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    allotment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    listing_date: Mapped[date] = mapped_column(Date, index=True)
    price_band_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_band_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    issue_price: Mapped[float] = mapped_column(Float)
    face_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    lot_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    issue_size_cr: Mapped[float] = mapped_column(Float)
    fresh_issue_cr: Mapped[float] = mapped_column(Float, default=0.0)
    ofs_issue_cr: Mapped[float] = mapped_column(Float, default=0.0)
    total_issue_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    post_issue_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    listing_open: Mapped[float | None] = mapped_column(Float, nullable=True)
    listing_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    listing_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    listing_close: Mapped[float | None] = mapped_column(Float, nullable=True)
    listing_gain_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    lead_manager: Mapped[str | None] = mapped_column(String(256), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    company: Mapped["Company"] = relationship(back_populates="ipo")
    allocation: Mapped["IPOAllocation"] = relationship(back_populates="ipo", uselist=False)
    subscription: Mapped["IPOSubscription"] = relationship(back_populates="ipo", uselist=False)


class IPOAllocation(Base):
    """Investor-category share and percentage allocations from official offer documents."""

    __tablename__ = "ipo_allocations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ipo_id: Mapped[int] = mapped_column(ForeignKey("ipos.id"), unique=True, index=True)
    anchor_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    qib_ex_anchor_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    nii_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    snii_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bnii_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    retail_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    employee_other_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    anchor_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    qib_ex_anchor_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    nii_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    retail_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    ipo: Mapped["IPO"] = relationship(back_populates="allocation")


class IPOSubscription(Base):
    """Category-wise IPO oversubscription multiples and application counts."""

    __tablename__ = "ipo_subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ipo_id: Mapped[int] = mapped_column(ForeignKey("ipos.id"), unique=True, index=True)
    qib_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    nii_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    snii_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    bnii_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    retail_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    employee_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_applications: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    ipo: Mapped["IPO"] = relationship(back_populates="subscription")


class DailyPrice(Base):
    """Daily NSE historical prices + corporate-action adjustment factor."""

    __tablename__ = "daily_prices"
    __table_args__ = (UniqueConstraint("isin", "trade_date", name="uq_price_isin_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    session_idx: Mapped[int] = mapped_column(Integer, index=True)  # 0 = listing day
    open_raw: Mapped[float] = mapped_column(Float)
    high_raw: Mapped[float] = mapped_column(Float)
    low_raw: Mapped[float] = mapped_column(Float)
    close_raw: Mapped[float] = mapped_column(Float)
    prev_close_raw: Mapped[float | None] = mapped_column(Float, nullable=True)
    vwap_raw: Mapped[float | None] = mapped_column(Float, nullable=True)
    adj_factor: Mapped[float] = mapped_column(Float, default=1.0)
    close_adj: Mapped[float] = mapped_column(Float)
    traded_qty: Mapped[int] = mapped_column(Integer)
    turnover_inr: Mapped[float] = mapped_column(Float)
    no_of_trades: Mapped[int | None] = mapped_column(Integer, nullable=True)
    daily_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    log_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_code: Mapped[str] = mapped_column(String(64), default="DS-01")


class DailyDelivery(Base):
    """NSE security-wise deliverable quantity and delivery ratio."""

    __tablename__ = "daily_delivery"
    __table_args__ = (UniqueConstraint("isin", "trade_date", name="uq_deliv_isin_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    session_idx: Mapped[int] = mapped_column(Integer, index=True)
    delivery_qty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    delivery_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_code: Mapped[str] = mapped_column(String(64), default="DS-01")


class MarketIndex(Base):
    """Broad Indian market benchmark daily series (Nifty 50, Nifty 500)."""

    __tablename__ = "market_indices"
    __table_args__ = (UniqueConstraint("index_name", "trade_date", name="uq_mkt_idx_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    index_name: Mapped[str] = mapped_column(String(64), index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    open_val: Mapped[float | None] = mapped_column(Float, nullable=True)
    high_val: Mapped[float | None] = mapped_column(Float, nullable=True)
    low_val: Mapped[float | None] = mapped_column(Float, nullable=True)
    close_val: Mapped[float] = mapped_column(Float)
    daily_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_code: Mapped[str] = mapped_column(String(64), default="DS-03")


class SectorIndex(Base):
    """Sectoral NSE index daily series mapped to featured IPOs."""

    __tablename__ = "sector_indices"
    __table_args__ = (UniqueConstraint("index_name", "trade_date", name="uq_sec_idx_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    index_name: Mapped[str] = mapped_column(String(128), index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    close_val: Mapped[float] = mapped_column(Float)
    daily_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_code: Mapped[str] = mapped_column(String(64), default="DS-03")


class FinancialStatement(Base):
    """Pre-IPO and post-IPO financial fundamentals and shareholding disclosures."""

    __tablename__ = "financial_statements"
    __table_args__ = (UniqueConstraint("isin", "period_label", "basis", name="uq_fin_period"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), index=True)
    period_label: Mapped[str] = mapped_column(String(32))  # e.g., FY23, FY24, FY25
    basis: Mapped[str] = mapped_column(String(32), default="Consolidated")
    revenue_cr: Mapped[float | None] = mapped_column(Float, nullable=True)
    ebitda_cr: Mapped[float | None] = mapped_column(Float, nullable=True)
    pat_cr: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_assets_cr: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_liabilities_cr: Mapped[float | None] = mapped_column(Float, nullable=True)
    borrowings_cr: Mapped[float | None] = mapped_column(Float, nullable=True)
    net_worth_cr: Mapped[float | None] = mapped_column(Float, nullable=True)
    eps: Mapped[float | None] = mapped_column(Float, nullable=True)
    roe_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    roce_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    promoter_holding_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    fii_holding_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    dii_holding_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    public_holding_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class CorporateAction(Base):
    """Verified splits, bonus issues, and cash dividends affecting price adjustment."""

    __tablename__ = "corporate_actions"
    __table_args__ = (UniqueConstraint("isin", "ex_date", "action_type", name="uq_ca_isin_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), index=True)
    ex_date: Mapped[date] = mapped_column(Date, index=True)
    action_type: Mapped[str] = mapped_column(String(32))  # split, bonus, dividend
    ratio_or_amount: Mapped[float] = mapped_column(Float)
    description: Mapped[str | None] = mapped_column(String(256), nullable=True)
    source_code: Mapped[str] = mapped_column(String(64), default="DS-05")


class SellingPressureInput(Base):
    """Observed daily microstructure inputs used to build pressure proxies."""

    __tablename__ = "selling_pressure_inputs"
    __table_args__ = (UniqueConstraint("isin", "trade_date", name="uq_sp_in_isin_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    session_idx: Mapped[int] = mapped_column(Integer, index=True)
    tradable_float_shares: Mapped[float | None] = mapped_column(Float, nullable=True)
    turnover_to_float: Mapped[float | None] = mapped_column(Float, nullable=True)
    amihud_illiq: Mapped[float | None] = mapped_column(Float, nullable=True)
    hl_range_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_trade_size_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_anchor_unlock_30d: Mapped[bool] = mapped_column(Boolean, default=False)
    is_anchor_unlock_90d: Mapped[bool] = mapped_column(Boolean, default=False)


class SellingPressureEstimate(Base):
    """Strictly labelled estimated pressure proxies (never presented as observed sells)."""

    __tablename__ = "selling_pressure_estimates"
    __table_args__ = (UniqueConstraint("isin", "trade_date", name="uq_sp_est_isin_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    session_idx: Mapped[int] = mapped_column(Integer, index=True)
    q_sebi_calibrated: Mapped[float] = mapped_column(Float, default=0.0)
    q_signed_deliv_shock: Mapped[float | None] = mapped_column(Float, nullable=True)
    q_abnormal_turnover: Mapped[float | None] = mapped_column(Float, nullable=True)
    ar_nifty500: Mapped[float | None] = mapped_column(Float, nullable=True)
    ar_sector: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_version: Mapped[str] = mapped_column(String(32), default="v1.0.0")


class ModelParameter(Base):
    """Persisted econometric estimates and validation metrics by specification."""

    __tablename__ = "model_parameters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_version: Mapped[str] = mapped_column(String(32), index=True)
    specification_name: Mapped[str] = mapped_column(String(128))
    dataset_version: Mapped[str] = mapped_column(String(32))
    parameter_json: Mapped[str] = mapped_column(Text)
    validation_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SimulationRun(Base):
    """Reproducible audit trail for Simulation Lab counterfactual runs."""

    __tablename__ = "simulation_runs"

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), index=True)
    dataset_version: Mapped[str] = mapped_column(String(32))
    model_version: Mapped[str] = mapped_column(String(32))
    parameters_json: Mapped[str] = mapped_column(Text)
    results_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DataQualityReport(Base):
    """Per-company automated validation metrics and disclosed completeness flags."""

    __tablename__ = "data_quality_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    isin: Mapped[str] = mapped_column(ForeignKey("companies.isin"), unique=True, index=True)
    dataset_version: Mapped[str] = mapped_column(String(32))
    expected_sessions: Mapped[int] = mapped_column(Integer)
    observed_sessions: Mapped[int] = mapped_column(Integer)
    completeness_pct: Mapped[float] = mapped_column(Float)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0)
    ohlc_violations: Mapped[int] = mapped_column(Integer, default=0)
    negative_values: Mapped[int] = mapped_column(Integer, default=0)
    missing_delivery_days: Mapped[int] = mapped_column(Integer, default=0)
    missing_benchmark_days: Mapped[int] = mapped_column(Integer, default=0)
    corporate_action_count: Mapped[int] = mapped_column(Integer, default=0)
    warnings_json: Mapped[str] = mapped_column(Text, default="[]")
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
