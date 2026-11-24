"""Pydantic request and response models for the research API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SimulationRequest(BaseModel):
    """Input configuration for reproducible counterfactual simulation."""

    symbol: str = Field(..., description="NSE trading symbol of featured IPO")
    horizon_sessions: int = Field(90, ge=15, le=365, description="Post-listing trading sessions")
    pressure_multiplier: float = Field(0.5, ge=0.0, le=3.0, description="Multiplier on active selling pressure (0.5 = 50% reduction)")
    pressure_duration_sessions: int = Field(5, ge=1, le=30, description="Initial active selling window in trading sessions")
    liquidity_sensitivity_mult: float = Field(1.0, ge=0.25, le=2.5, description="Multiplier on estimated price-impact slope")
    model_spec: str = Field("pooled_liquidity_interacted", pattern="^(pooled_liquidity_interacted|market_adjusted_baseline)$")
    n_bootstrap: int = Field(300, ge=50, le=1000)
