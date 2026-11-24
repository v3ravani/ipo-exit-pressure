"""Unit and data-validation tests for Phase 1 ingestion and corporate actions."""

from __future__ import annotations

import datetime as dt

import pandas as pd
import pytest

from ipo_research.ingestion.corporate_actions import (
    CorporateActionEvent,
    compute_split_adjustment_factors,
)


def test_split_adjustment_factor_continuous_return() -> None:
    """Verify backward split factor preserves continuous returns across a 5:1 bonus ex-date."""
    dates = [dt.date(2022, 11, 9), dt.date(2022, 11, 10), dt.date(2022, 11, 11)]
    df = pd.DataFrame(
        {
            "trade_date": dates,
            "CLOSE_PRICE": [1080.0, 180.0, 198.0],  # 6:1 split on 2022-11-10 -> 1080/6 = 180 (0% jump)
        }
    )
    events = [
        CorporateActionEvent(
            ex_date=dt.date(2022, 11, 10),
            action_type="split",
            ratio_or_amount=6.0,
            description="5:1 bonus",
        )
    ]
    factors = compute_split_adjustment_factors(df, events)
    adj_close = df["CLOSE_PRICE"] * factors
    assert adj_close.iloc[0] == pytest.approx(180.0)
    assert adj_close.iloc[1] == pytest.approx(180.0)
    assert adj_close.iloc[2] == pytest.approx(198.0)


def test_no_split_returns_unit_factors() -> None:
    """Ensure dividends alone do not rescale split-adjustment factors."""
    df = pd.DataFrame({"trade_date": [dt.date(2024, 6, 1), dt.date(2024, 6, 2)]})
    events = [
        CorporateActionEvent(
            ex_date=dt.date(2024, 6, 2),
            action_type="dividend",
            ratio_or_amount=5.0,
            description="Dividend INR 5",
        )
    ]
    factors = compute_split_adjustment_factors(df, events)
    assert list(factors) == [1.0, 1.0]
