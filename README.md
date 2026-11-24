# Beyond Listing-Day Gains: Retail IPO Selling Behaviour and Long-Term Stock Performance in India

**Analytical Framework:** IPO Exit Pressure & Counterfactual Valuation Model  
**Market Scope:** Indian Mainboard IPOs (NSE & BSE)  
**Repository Status:** Private — Phase 0 (Research & Feasibility)

---

## Project Overview

This repository houses an empirical financial research paper, reproducible data-engineering and econometric pipeline, counterfactual simulation engine, and interactive research web application investigating how post-listing investor exit behaviour—particularly retail flipping and staggered institutional lock-in unlocks—relates to listing-day price discovery, aftermarket liquidity, and medium-to-long-run stock performance in Indian mainboard IPOs.

### Non-Negotiable Research Principles

1. **No fabricated data or synthetic market observations:** All historical prices, delivery statistics, index series, and issue metadata originate from verified Indian market and regulatory sources.
2. **Strict distinction between observed and estimated quantities:** Public market-clearing volume and delivery quantities are never misrepresented as direct investor-category net retail selling.
3. **Econometric humility:** Correlation and reduced-form price-impact parameters are not presented as causal proof without explicit identification strategies and robustness diagnostics.
4. **Reproducibility:** Every dataset, model specification, simulation run, and paper figure/table is versioned and traced back to raw source manifests.

---

## Repository Structure

```text
ipo-exit-pressure/
├── research/
│   ├── literature/          # Verified bibliography, literature database, critical review, gap matrix
│   ├── methodology/         # Research questions, testable hypotheses, variable dictionary, model design
│   ├── data/                # Source inventory and empirical data-feasibility assessment
│   ├── research_readiness_report.md
│   └── execution_roadmap.md
├── docs/
│   └── visual_reference_spec.md
├── data/                    # (Phase 1+) Raw manifests, schemas, validated processed datasets
├── backend/                 # (Phase 2–4) Research engine, counterfactual model, FastAPI service
├── frontend/                # (Phase 4–5) Next.js light-theme research workspace & Simulation Lab
└── .github/                 # CI/CD workflows (to be expanded as code phases begin)
```

---

## Current Phase: Phase 0 — Research & Feasibility

Phase 0 deliverables focus exclusively on literature verification, regulatory evidence synthesis (including SEBI's September 2024 and August 2026 IPO studies), empirical endpoint probing, variable definitions, and methodological defensibility prior to writing production pipeline or UI code.
