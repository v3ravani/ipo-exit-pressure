# Research & Engineering Execution Roadmap

This roadmap sequences Phases 1 through 8 after Phase 0 sign-off. No downstream phase begins until its predecessor's exit gate is verified.

---

## Phase 0 — Research and Feasibility *(Current Milestone — Complete)*
- **Outputs:** `verified_references.bib`, `paper_database.csv` (42 verified entries), `literature_review.md`, `research_gap_matrix.md`, `source_inventory.md`, `feasibility_report.md`, `variable_dictionary.md`, `research_questions.md`, `hypotheses.md`, `initial_methodology.md`, `research_readiness_report.md`, `visual_reference_spec.md`, private GitHub repo `v3ravani/ipo-exit-pressure`.
- **Gate:** Research foundation, SEBI regulatory findings, public data boundaries, and defensible methodology reviewed before writing pipeline or web code.

---

## Phase 1 — Repository & Data Foundation
- **Tasks:**
  1. Construct eligible Indian mainboard IPO universe (`2021–2025`, excluding SMEs/REITs) keyed by ISIN (`DS-02`, `DS-09`).
  2. Apply pre-specified stratified quota matrix to select 15–20 featured IPOs spanning high listing gains, moderate gains, flat listings, and listing discounts across sectors, sizes, and Reg 6(1)/6(2) routes; produce `company_selection_report`.
  3. Build modular ingestion pipeline (`DS-01` NSE `sec_bhavdata_full`, `DS-03` `ind_close_all`, `DS-05` Yahoo corporate actions/cross-checks, `DS-08` RHP/Basis of Allotment exact category share allocations, `DS-10` fundamentals, `DS-11` official logos).
  4. Implement SQLite/PostgreSQL schema (`prd.txt` §4.7) with raw-file SHA-256 provenance manifests and automated quality checks (OHLC invariants, corporate-action discontinuity checks, missing trading sessions, symbol-rename tracking).
- **Exit Gate:** 100% validated real dataset for 15–20 featured IPOs, completeness report, and zero unverified synthetic fills.

---

## Phase 2 — Econometric & Microstructure Research Engine
- **Tasks:**
  1. Implement unit-tested financial calculations: listing gains/intraday/close returns, session-indexed CAR/BHAR/RW, rolling volatility, max drawdown, recovery time, Amihud illiquidity, free-float turnover, abnormal delivery.
  2. Implement Proxy Suite A (SEBI-calibrated Week-1 + $T+30$/$T+90$ unlock pressure), Proxy Suite B (signed/lagged abnormal delivery & turnover), and Proxy Suite C (reversal/trade-size diagnostics).
  3. Estimate panel regressions (`H1`–$H_5$) with firm FE, lagged liquidity/volatility controls, April 2022 regime checks, and clustered standard errors; run residual and multicollinearity diagnostics.
- **Exit Gate:** Independent mathematical unit tests pass; empirical tables and diagnostic reports generated strictly from real data.

---

## Phase 3 — Counterfactual Valuation & Validation Engine
- **Tasks:**
  1. Compare candidate price-impact models: constant-mean/market-adjusted baseline, pooled liquidity-interacted $\hat{\lambda}_{i,t}$ with temporary vs. permanent decay, and matched-IPO comparators.
  2. Implement reproducible counterfactual scenario engine (Observed, Reduced Pressure, Baseline, Increased Pressure, Custom Parameters) with stationary block bootstrap uncertainty intervals (`politis1994`).
  3. Execute 3-layer validation (`Layer A` walk-forward return prediction, `Layer B` parameter stability, `Layer C` sensitivity & non-unlock placebo checks).
- **Exit Gate:** Model comparison report + honest validation report (disclosing out-of-sample error and causal limitations) verified by tests.

---

## Phase 4 — Backend API & Light-Theme Research Website
- **Tasks:**
  1. Build FastAPI backend serving validated research tables, provenance manifests, and real-time reproducible counterfactual simulations (frontend never duplicates financial math).
  2. Build Next.js + TypeScript + Tailwind custom financial-research UI implementing the restrained light-theme design tokens (`#F7F7F3`, `#FFFFFF`, `#292D2C`, `#145C59`, `#315B48`, `#E9EFED`, `#28734F`, `#B34A45`) across all 7 required pages: Overview, IPO Universe, Company Research (`A`–`H`), Simulation Lab, Methodology, Data & Sources, Research Paper.
  3. Integrate verified company logos, exportable simulation runs, and explainability panels.
- **Exit Gate:** Local full-stack application runs cleanly end-to-end on real validated data.

---

## Phase 5 — Playwright Visual & Functional Audit
- **Tasks:** Run headless/headed Playwright suites across `1440×900`, `1366×768`, `768px` tablet, and `390×844` mobile viewports; capture and inspect screenshots across all 7 pages; execute at least two substantive visual/UX refinement iterations; verify zero console/network errors and full simulation roundtrips.
- **Exit Gate:** Visual QA log and automated Playwright E2E suite pass cleanly.

---

## Phase 6 — Academic LaTeX Research Paper
- **Tasks:** Modularize `research/paper/` (`main.tex`, `preamble.tex`, `references.bib`, `sections/`, `figures/`, `tables/`, `appendices/`) matching `docs/visual_reference_spec.md` with academic refinements (`booktabs`, `amsmath`, serif body + sans banners, `#145C59` & `#E9EFED` palette); populate all tables/figures programmatically from Phases 2–3 outputs; compile via GitHub Actions and visually inspect every rendered page.
- **Exit Gate:** Compiled PDF free of undefined citations, overfull boxes, or inconsistencies with the software engine.

---

## Phase 7 & Phase 8 — Free-Tier Public Deployment, CI & Final Audit
- **Tasks:** Evaluate free hosting options (e.g., Vercel/Cloudflare Pages frontend + Render/Fly.io/Railway free backend + Neon/Supabase free Postgres or embedded read-only SQLite if free managed DB limits require), deploy production stack with HTTPS/CORS/health checks, run Playwright audit against the live public URL, verify all GitHub Actions workflows pass, and finalize `README.md` + reproducibility guide.
- **Exit Gate:** Verified public URL, passing CI, and full compliance with `prd.txt` §14 Definition of Done.
