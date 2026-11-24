# Research & Engineering Execution Roadmap

This roadmap tracks verified execution across Phases 0 through 8.

---

## Status Summary

| Phase | Milestone | Status | Key Outputs |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Research & Feasibility | Complete | `verified_references.bib` (42), literature review, gap matrix, hypotheses, source feasibility, methodology |
| **Phase 1** | Data Pipeline & Quality Store | Complete | 302 screened IPOs, 20 featured IPOs (`11,016` daily rows, `100.0%` completeness), 16-table SQLite schema, 17 logos |
| **Phase 2** | Econometric & Proxy Engine | Complete | Corporate-action adjusted returns, CAR/BHAR, Amihud ILLIQ, `Q_SEBI`, `Q_Deliv`, `H1–H5`, Fama (1998) CTP |
| **Phase 3** | Counterfactual & 3-Layer Validation | Complete | Pooled liquidity model, Politis–Romano stationary bootstrap, LOOCV (`Layer A`), cohort stability (`Layer B`), placebo (`Layer C`) |
| **Phase 4** | FastAPI & Next.js Platform | Complete | All 7 pages + `/api/*` endpoints + `/api/paper/pdf` + `pytest` integration tests |
| **Phase 5** | Playwright Visual & Functional QA | Complete | 32 viewport×route checks (`1440px`, `1366px`, `768px`, `390px`), `0` errors/overflows, `docs/visual_qa_log.md` |
| **Phase 6** | LaTeX Research Paper | Complete | `research/paper/main.tex` (14 sections + appendix), 5 vector PDF plots, 5 `booktabs` tables, 12-page `beyond_listing_day_gains.pdf` |
| **Phase 7 & 8** | CI, Deployment & Final Audit | CI Automated / Hosting Pending Auth | GitHub Actions (`backend-and-model`, `frontend-checks`, `latex-paper`), `deploy/` manifests ready (`Render` + `Vercel` await account OAuth/token) |

---

## Remaining Hosting Authorization Step

No hosting tokens (`VERCEL_TOKEN`, `RENDER_API_KEY`, `FLY_API_TOKEN`, `RAILWAY_TOKEN`, `CLOUDFLARE_API_TOKEN`) are configured in the workspace environment, and interactive OAuth login is required to publish public URLs from the private GitHub repository cleanly without exposing credentials. See `deploy/DEPLOYMENT.md` for one-step Render + Vercel linking instructions.
