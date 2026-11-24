# Beyond Listing-Day Gains: Retail IPO Selling Behaviour and Long-Term Stock Performance in India

**Analytical Framework:** IPO Exit Pressure & Counterfactual Valuation Model  
**Market Scope:** Indian Mainboard IPOs (Post-April 2022 SEBI Regime, NSE & BSE)  
**Repository Visibility:** Private (`v3ravani/ipo-exit-pressure`)

---

## Project Summary

This project delivers an end-to-end empirical research study, reproducible historical data pipeline, structural econometric and counterfactual valuation engine, FastAPI + Next.js interactive web platform, and compiled two-column academic LaTeX manuscript examining how post-listing investor exit pressure interacts with market liquidity and medium-term stock performance in Indian mainboard IPOs.

### Non-Negotiable Integrity Guarantees
1. **Zero synthetic market data:** All daily OHLCV, deliverable-position, index, corporate-action, and primary-offer records come from verified exchange/regulatory archives with SHA-256 provenance manifests.
2. **Strict Observed vs. Estimated separation:** Daily exchange volume and gross `DELIV_QTY` are market-clearing aggregates and never conflated with direct PAN-level retail sales. `Q_SEBI` is explicitly tagged as a predetermined SEBI-calibrated supply proxy.
3. **Econometric humility:** Correlation and conditional counterfactual trajectories are disclosed with standard errors, LOOCV metrics, cohort stability checks, and seasoned placebo diagnostics (`0.00%`).

---

## Repository Architecture

```text
ipo-exit-pressure/
├── backend/
│   ├── pyproject.toml
│   └── src/ipo_research/
│       ├── db/            # 16-table SQLAlchemy ORM + provenance & quality schema
│       ├── ingestion/     # NSE archives, Yahoo CA, Chittorgarh/Groww/Screener, logos
│       ├── analysis/      # Returns, CAR/BHAR, Amihud ILLIQ, SEBI/delivery proxies, H1-H5
│       ├── models/        # Structural counterfactual engine + stationary block bootstrap
│       ├── validation/    # Completeness, OHLC invariant, and audit quality checks
│       └── api/           # FastAPI application owning all analytics & /api/paper/pdf
├── frontend/              # Next.js 15 + TypeScript + Tailwind + Recharts light-theme UI
├── research/
│   ├── literature/        # 42 Crossref/SEBI-verified BibTeX references & review
│   ├── data/ & methodology/
│   └── paper/             # LaTeX source, generated tables/figures, beyond_listing_day_gains.pdf
├── scripts/               # generate_paper_assets.py (zero-transcription table/plot sync)
├── tests/                 # Pytest unit, pipeline, econometric, and FastAPI integration tests
├── deploy/                # Docker, Render, Vercel, and deployment documentation
└── docs/                  # Visual reference spec & Playwright multi-viewport QA evidence
```

---

## Quickstart (Local Full-Stack)

### 1. Backend & Dataset Pipeline
```bash
pip install -e "./backend[dev]"
python -m ipo_research.ingestion.pipeline
python -m ipo_research.analysis.runner
pytest -v tests
uvicorn ipo_research.api.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend Application
```bash
cd frontend
npm install
npm run typecheck && npm run build
npm run start -- --port 3000
```

### 3. Research Paper Assets & PDF Compilation
```bash
python scripts/generate_paper_assets.py
cd research/paper
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

---

## Key Empirical Highlights (20 Stratified IPOs / 11,016 Daily Firm-Sessions)

- **Skewness & Secondary Performance:** Issue-to-open listing gain averages `+29.86%` (`median +6.64%`), while 10 of 20 listings underperform Nifty 500 at 90 trading sessions (`median 90d BHAR +1.24%`; Fama 1998 calendar-time VW monthly alpha `+0.60%`, `t = 0.55`).
- **Wave-1 Disposition Activity (`H1`):** Strong listing-gain IPOs (`>20%`) show higher median Week-1 abnormal float turnover (`29.96x` vs. `23.52x`, `p = 0.105`).
- **Wave-2 Anchor Unlock Surges (`H4`):** Mean abnormal turnover jumps to `6.26x` (`median 2.44x`) in `T+30` anchor lock-in unlock windows vs. `1.83x` (`median 1.28x`) in seasoned placebo windows (`p = 5.53e-10`).
- **Transitory Liquidity Impact (`H3` & Layer B):** Distributed-lag estimates find significant contemporaneous impact (`coef = -0.9249`, `p = 0.041`) followed by lag-1 reversal (`+1.6927`, `p = 0.077`) and consistent liquidity amplification across early (`+0.5957`) and late (`+0.6008`) cohorts.
- **ICDR Regime Divergence (`H5`):** Reg 6(2) alternate-route IPOs (`n=5`) experience deeper median maximum drawdowns (`-70.54%`) than Reg 6(1) profitability issuers (`-45.56%`).
