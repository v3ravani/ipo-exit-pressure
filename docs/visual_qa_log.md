# Visual & Functional QA Audit Log (Phase 5)

**Application:** Beyond Listing-Day Gains — IPO Exit Pressure & Counterfactual Valuation Platform  
**Design Baseline:** Aligned with `Algorithmic_Dependency_India.pdf` restrained academic editorial palette (`#F7F7F3` paper ground, `#FFFFFF` cards, `#292D2C` ink, `#145C59` primary deep teal, `#315B48` slate-green secondary, `#E9EFED` soft band, `#28734F` / `#B34A45` muted status tones).  
**Viewports Tested:** `1440x900` (Desktop), `1366x768` (Laptop), `768x1024` (Tablet), `390x844` (Mobile).  
**Routes Audited (32 renders/pass):** `/`, `/universe`, `/companies/TATATECH`, `/companies/IREDA`, `/simulation-lab`, `/methodology`, `/sources`, `/paper`.

---

## Round 1 Findings (Visual Inspection of Rendered Screenshots)

1. **Overview Chart 3 (Sector Comparison) — Legend / Axis Overlap (Desktop, Tablet, Mobile):**
   - Rotated sector names (`Logistics & Tech`, `Energy & Renewables`, `Information Technology`) overlapped `<Legend />` positioned at chart bottom.
2. **Overview Charts 2 & 5 and Chart 6 — Axis Label / Legend Collision & Mobile Clipping:**
   - `"Trading Sessions Post-Listing"` touched bottom-placed `<Legend />` items on desktop and mobile; long Chart 6 X-axis title clipped near edges at `390px`.
3. **Overview KPI Cell #8 (`Data Completeness`) — Date Ellipsis:**
   - `truncate` utility clipped `"2023-11-29 to 2026-11-23"` with `"..."` on desktop and tablet.
4. **Simulation Lab — Dropdown Text Truncation & Support B Tick Spacing:**
   - 6-column control row compressed `IPO Company` (`"TATATECH — Tata Technc..."`) and `Model Spec` (`"Pooled Liquidity-Interacte..."`) selects; `Export JSON` wrapped across 2 lines; `-40` tick on Support B hugged left chart edge; CI band legend fill (`#E9EFED`) was too faint.
5. **Company Detail (`/companies/[symbol]`) & Universe (`/universe`) Micro-Typography:**
   - `Fresh / OFS Split` lacked locale comma formatting; `"Source Link"` wrapped onto 2 lines on `390px` mobile; ISO listing dates split mid-hyphen (`2025-08-\n05`) in narrow mobile table columns.

---

## Fixes Applied & Verified in Round 2 + Final Pass

- **Multi-series chart legends repositioned above plot area (`verticalAlign="top"`):** Applied across Overview Charts 2 & 5, Chart 3 (`height={68}` rotated labels, `h-80`), Chart 6, Company Section C & Section F, and Simulation Lab Main & Support A charts, with expanded mobile clearance (`height={40..46}`).
- **Simulation Lab 12-column responsive control grid (`lg:grid-cols-12`):** Expanded `IPO Company` and `Model Spec` selectors to `lg:col-span-4` on row 1, sliders neatly aligned below, `whitespace-nowrap` on `Export JSON`, and `margin.left: 8` on Support B.
- **Locale number & mobile table typography polish:** Added `toLocaleString("en-IN")` to Fresh/OFS split, removed `truncate` on Overview KPI subtext, added `whitespace-nowrap` on `/universe` date column and `/companies/[symbol]` source links, and updated CI Area fill/stroke (`#DCE5E1` / `#9EA7A2`) for legibility.

---

## Round 2 / Final Automated & Visual Verification Summary

- **Technical Checks (32 viewport × route combinations):**
  - Uncaught `pageerror` count: `0`
  - `console.error` count: `0`
  - Unhandled HTTP `>= 400` responses (excluding `/api/paper/pdf` pre-Phase 6 compilation check): `0`
  - Horizontal overflow (`scrollWidth > innerWidth + 1`) across all 4 viewports: `0`
  - Broken company logos (`naturalWidth === 0`): `0` across all 17 verified logos (`/universe`, `/companies/*`)
- **Functional Tests (`1440x900`):**
  - `/universe`: 20 featured rows loaded; live search `"IREDA"` filtered cleanly to `Indian Renewable Energy Dev. Agency Ltd` (`₹32`, `2,150 Cr`, `+56.25%`); Sector filter `"Financial Services"` filtered cleanly to `5` rows.
  - `/companies/TATATECH`: All chart mode toggles interactive (`Delivery Qty`, `Delivery %`, etc. rendered SVG charts cleanly).
  - `/simulation-lab`: Switching from `TATATECH` (`run_id: f5d35a87ee4252d0`) to `IREDA` generated reproducible run `50c96719ad74a2df`; entering `f5d35a87ee4252d0` and clicking `Load Run` reproduced `"Counterfactual Valuation Trajectory — Tata Technologies Ltd (TATATECH)"` identically.
- **Evidence Screenshots Saved:** `docs/qa_screenshots/` (`desktop_1440__overview.png`, `desktop_1440__universe.png`, `desktop_1440__company_tatatech.png`, `desktop_1440__simulation_lab.png`, `mobile_390__overview.png`, `mobile_390__simulation_lab.png`).
