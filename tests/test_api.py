"""FastAPI integration tests covering health, overview, universe, company detail, simulation, and error handling."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from ipo_research.api.main import app
from ipo_research.config import PROCESSED_DATA_DIR

client = TestClient(app)


def test_health_endpoint() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "dataset_version" in body


def test_missing_company_returns_404() -> None:
    if not (PROCESSED_DATA_DIR / "company_summary.csv").exists():
        pytest.skip("Dataset not yet built")
    resp = client.get("/api/companies/NONEXISTENT_SYMBOL")
    assert resp.status_code == 404


def test_invalid_simulation_params_return_422() -> None:
    resp = client.post(
        "/api/simulate",
        json={"symbol": "TATATECH", "horizon_sessions": 9999, "pressure_multiplier": -1.0},
    )
    assert resp.status_code == 422


def test_full_api_workflows_when_dataset_ready() -> None:
    health_j = client.get("/api/health").json()
    if not (PROCESSED_DATA_DIR / "company_summary.csv").exists() or health_j.get("featured_companies", 0) == 0:
        pytest.skip("Full SQLite database not populated in CI environment")

    ov = client.get("/api/overview")
    assert ov.status_code == 200
    ov_j = ov.json()
    assert ov_j["kpis"]["featured_companies"] == 20
    assert len(ov_j["listing_distribution"]) == 20

    uni = client.get("/api/universe")
    assert uni.status_code == 200
    assert uni.json()["count"] == 20

    comp = client.get("/api/companies/TATATECH")
    assert comp.status_code == 200
    assert comp.json()["header"]["symbol"] == "TATATECH"

    sim = client.post(
        "/api/simulate",
        json={
            "symbol": "TATATECH",
            "horizon_sessions": 60,
            "pressure_multiplier": 0.4,
            "pressure_duration_sessions": 5,
            "liquidity_sensitivity_mult": 1.0,
            "model_spec": "pooled_liquidity_interacted",
            "n_bootstrap": 100,
        },
    )
    assert sim.status_code == 200
    sim_j = sim.json()
    assert len(sim_j["scenario_table"]) == 4
    run_id = sim_j["run_id"]

    repro = client.get(f"/api/simulations/{run_id}")
    assert repro.status_code == 200
    assert repro.json()["run_id"] == run_id

    meth = client.get("/api/methodology")
    assert meth.status_code == 200
    assert "validation_report" in meth.json()

    srcs = client.get("/api/sources")
    assert srcs.status_code == 200
    assert len(srcs.json()["data_quality_reports"]) == 20


def test_paper_endpoints_serve_pdf_inline_and_download() -> None:
    meta = client.get("/api/paper")
    assert meta.status_code == 200
    body = meta.json()
    if not body.get("pdf_available"):
        pytest.skip("Compiled PDF not present")

    inline_resp = client.get("/api/paper/pdf")
    assert inline_resp.status_code == 200
    assert inline_resp.headers["content-type"].startswith("application/pdf")
    assert "inline" in inline_resp.headers.get("content-disposition", "")
    assert inline_resp.content[:4] == b"%PDF"

    dl_resp = client.get("/api/paper/pdf?download=1")
    assert dl_resp.status_code == 200
    assert "attachment" in dl_resp.headers.get("content-disposition", "")
