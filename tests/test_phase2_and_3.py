"""Mathematical and statistical unit tests for Phase 2 & 3 calculations (PRD §10.1 & §10.3)."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest
from ipo_research.analysis.liquidity import (
    compute_liquidity_series,
    compute_tradable_float,
)
from ipo_research.analysis.pressure_proxies import (
    WEEK1_KERNEL_FRONTLOADED,
    compute_pressure_proxies,
    sebi_week1_exit_rates,
)
from ipo_research.analysis.returns import (
    compute_drawdown_and_recovery,
    compute_horizon_metrics,
    compute_listing_metrics,
)
from ipo_research.models.counterfactual import (
    StructuralImpactModel,
    simulate_counterfactual,
    stationary_bootstrap_indices,
)


def test_listing_metrics_exact_numbers() -> None:
    m = compute_listing_metrics(issue_price=100.0, open_p=140.0, high_p=150.0, low_p=130.0, close_p=133.0, vwap=140.0)
    assert m["listing_gain_pct"] == pytest.approx(40.0)
    assert m["listing_open_to_close_pct"] == pytest.approx(-5.0)
    assert m["listing_issue_to_close_pct"] == pytest.approx(33.0)
    assert m["listing_hl_range_pct"] == pytest.approx((20.0 / 140.0) * 100.0)


def test_car_bhar_rw_known_numerical_example() -> None:
    """Verify CAR, BHAR, and Relative Wealth against hand-computed numerical benchmark."""
    dates = [dt.date(2024, 1, 1) + dt.timedelta(days=i) for i in range(4)]
    # Session 0 close=100; Session 1 +10% (110), Session 2 -10% (99), Session 3 +10% (108.9)
    # Stock compounded = 1.1 * 0.9 * 1.1 = 1.089 (+8.9%)
    # Market = +2%, +2%, +2% -> compounded = 1.02^3 = 1.061208 (+6.1208%)
    p_df = pd.DataFrame(
        {
            "trade_date": dates,
            "session_idx": [0, 1, 2, 3],
            "adj_factor": [1.0, 1.0, 1.0, 1.0],
            "close_adj": [100.0, 110.0, 99.0, 108.9],
            "daily_return": [np.nan, 0.10, -0.10, 0.10],
            "log_return": [np.nan, np.log(1.1), np.log(0.9), np.log(1.1)],
        }
    )
    mkt_df = pd.DataFrame({"trade_date": dates, "daily_return": [0.0, 0.02, 0.02, 0.02]})
    sec_df = pd.DataFrame({"trade_date": dates, "daily_return": [0.0, 0.01, 0.01, 0.01]})

    _, summ = compute_horizon_metrics(p_df, mkt_df, sec_df, issue_price=80.0, horizons=[3])
    h3 = summ[3]
    assert h3["available"] is True
    assert h3["post_listing_return_pct"] == pytest.approx(8.9, abs=1e-6)
    assert h3["car_mkt_pct"] == pytest.approx((0.08 - 0.12 + 0.08) * 100.0, abs=1e-6)
    assert h3["bhar_mkt_pct"] == pytest.approx((1.089 - 1.02**3) * 100.0, abs=1e-4)
    assert h3["rw_mkt"] == pytest.approx(1.089 / (1.02**3), abs=1e-6)


def test_drawdown_and_recovery() -> None:
    s = pd.Series([100.0, 120.0, 90.0, 105.0, 125.0])
    _dd, max_dd, rec = compute_drawdown_and_recovery(s)
    assert max_dd == pytest.approx(-25.0)
    assert rec == 2  # trough at idx 2 (90), recovers >=120 at idx 4 (125) -> 4-2 = 2


def test_tradable_float_anchor_unlock_schedule() -> None:
    ldt = dt.date(2024, 1, 1)
    assert compute_tradable_float(1000.0, 300.0, ldt, dt.date(2024, 1, 10), True) == pytest.approx(700.0)
    assert compute_tradable_float(1000.0, 300.0, ldt, dt.date(2024, 2, 5), True) == pytest.approx(850.0)
    assert compute_tradable_float(1000.0, 300.0, ldt, dt.date(2024, 4, 15), True) == pytest.approx(1000.0)


def test_sebi_proxy_and_counterfactual_determinism() -> None:
    assert sum(WEEK1_KERNEL_FRONTLOADED) == pytest.approx(1.0)
    r_high, _ = sebi_week1_exit_rates(25.0, True)
    r_neg, _ = sebi_week1_exit_rates(-5.0, True)
    assert r_high > r_neg

    dates = [dt.date(2024, 1, 1) + dt.timedelta(days=i) for i in range(15)]
    df = pd.DataFrame(
        {
            "trade_date": dates,
            "session_idx": list(range(15)),
            "open_raw": [100.0] * 15,
            "high_raw": [105.0] * 15,
            "low_raw": [95.0] * 15,
            "close_raw": [100.0 * (0.995**i) for i in range(15)],
            "vwap_raw": [100.0] * 15,
            "adj_factor": [1.0] * 15,
            "close_adj": [100.0 * (0.995**i) for i in range(15)],
            "traded_qty": [100000] * 15,
            "turnover_inr": [1e7] * 15,
            "no_of_trades": [1000] * 15,
            "daily_return": [np.nan] + [-0.005] * 14,
            "log_return": [np.nan] + [np.log(0.995)] * 14,
            "mkt_return": [0.0] * 15,
            "sector_return": [0.0] * 15,
            "ar_mkt": [np.nan] + [-0.005] * 14,
            "delivery_qty": [50000] * 15,
        }
    )
    liq = compute_liquidity_series(df, dates[0], 1_000_000.0, 300_000.0, True)
    prox = compute_pressure_proxies(liq, dates[0], 30.0, 35.0, 15.0, 30.0, 1_000_000.0, True)

    model = StructuralImpactModel(
        model_version="test",
        spec_name="pooled_liquidity_interacted",
        alpha_0=0.0,
        beta_mkt=1.0,
        beta_sec_spread=0.2,
        lambda_0=0.05,
        lambda_illiq=0.0,
        theta_reversal=0.01,
        residual_std=0.01,
        n_obs=100,
        n_firms=5,
        firm_alpha={"TESTISIN": 0.0},
    )
    res1 = simulate_counterfactual(prox, model, isin="TESTISIN", horizon_sessions=14, pressure_multiplier=0.5, n_bootstrap=50, seed=123)
    res2 = simulate_counterfactual(prox, model, isin="TESTISIN", horizon_sessions=14, pressure_multiplier=0.5, n_bootstrap=50, seed=123)
    res_inc = simulate_counterfactual(prox, model, isin="TESTISIN", horizon_sessions=14, pressure_multiplier=1.5, n_bootstrap=50, seed=123)

    # Reproducibility & monotonic direction when lambda > theta
    assert res1["terminal_counterfactual_price"] == res2["terminal_counterfactual_price"]
    assert res1["terminal_counterfactual_price"] > res1["terminal_observed_price"]
    assert res_inc["terminal_counterfactual_price"] < res_inc["terminal_observed_price"]

    idx = stationary_bootstrap_indices(20, 5.0, np.random.default_rng(7))
    assert len(idx) == 20 and idx.min() >= 0 and idx.max() < 20
