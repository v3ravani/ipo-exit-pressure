# Data-Feasibility Report (`Phase 0 Assessment`)

## 1. Executive Feasibility Verdict

Constructing an authentic, reproducible, ISIN-keyed empirical dataset for **15–20 Indian mainboard IPOs** listed on NSE/BSE with full daily post-listing market data, corporate-action adjustment, market/sectoral benchmarks, issue metadata, category oversubscription, pre/post-issue financial fundamentals, and regulatory exit calibration is **FEASIBLE** using verified public sources (`DS-01`–`DS-11`).

However, **direct daily company-level measurement of net retail selling is NOT FEASIBLE** from public Indian exchange data. This single constraint requires explicit methodological redesign so the project remains scientifically rigorous without violating any non-negotiable integrity rule (`prd.txt` §0, §3.5).

---

## 2. Variable Observability Classification

### A. Directly Observable Variables (100% Verifiable from Public Sources)
1. **Listing & Daily Trading Series (`DS-01`, `DS-02`, `DS-04`):** Daily Open, High, Low, Close, VWAP (`AVG_PRICE`), Traded Volume (`TTL_TRD_QNTY`), Traded Value (`TURNOVER_LACS`), Number of Trades (`NO_OF_TRADES`), Deliverable Quantity (`DELIV_QTY`), Delivery Percentage (`DELIV_PER`), ISIN, and Listing Date.
2. **Corporate-Action-Adjusted Prices (`DS-05` cross-checked with `DS-01`):** Split/bonus/dividend events and adjusted closing prices (verified empirically on `NYKAA.NS` 5:1 bonus on `2022-11-10`, where NSE bhavcopy is unadjusted).
3. **Broad & Sectoral Market Benchmarks (`DS-03`, `DS-05`):** Daily index OHLC and percentage returns for `Nifty 50`, `Nifty 500`, and all NSE sectoral indices (`Nifty IT`, `Nifty Bank`, `Nifty Financial Services`, `Nifty Auto`, `Nifty Pharma`, `Nifty FMCG`, `Nifty Consumer Durables`, etc.).
4. **IPO Issue & Allocation Structure (`DS-08`, `DS-09`):** Issue price, price band, total issue size, fresh issue vs. OFS split, Regulation 6(1) vs. 6(2) classification, QIB/NII(s-NII/b-NII)/Retail/Anchor quota structure, and category-wise subscription multiples (`QIB (x)`, `NII (x)`, `Retail (x)`, `Total (x)`).
5. **Quarterly Post-Listing Shareholding & Annual Fundamentals (`DS-08`, `DS-10`):** Revenue, EBITDA, PAT, EPS, P/E at issue, ROE, ROCE, Debt/Equity, Total Assets, Promoter/FII/DII/Public shareholding at quarter-ends (note: quarterly shareholding gives low-frequency institutional vs. public shifts at quarter-ends, *not* daily post-listing flows).
6. **Aggregate Regulatory Exit Benchmarks (`DS-06`, `DS-07`):** SEBI's verified exit fractions across 144 IPOs (Retail/NII/QIB/Individual/MF/Bank exits at `LD`, `1W`, `1M`, `3M`, `6M`, `1Y`, conditional on listing return buckets) and 242 IPOs (Anchor lock-in exits at `T+30`, `T+60`, `T+90`, `T+180`, `T+365`).

### B. Strictly Estimable / Constructed Variables (Must Be Labelled as Estimates)
1. **Daily Selling-Pressure Proxies ($Q_{i,t}$):** Constructed from daily observables (e.g., abnormal turnover relative to public float, signed abnormal delivery volume, Amihud-weighted negative-return volume shock, and pre-specified SEBI-calibrated Week-1 retail exit intensity + $T+30$/$T+90$ anchor unlock supply windows).
2. **Abnormal Returns ($AR_{i,t}$, $CAR_{i,T}$, $BHAR_{i,T}$, $RW_{i,T}$):** Estimated relative to selected broad/sectoral benchmarks.
3. **Price-Impact Sensitivity ($\hat{\lambda}$):** Econometrically estimated panel slope linking pressure proxies to abnormal returns/reversals.
4. **Counterfactual Price Trajectories ($P^{\text{CF}}_{i,t}$) & Uncertainty Bands:** Conditional structural model projections under alternative selling-pressure scenarios with stationary-bootstrap intervals.

### C. Unobservable from Public Data (Disclosed Gaps)
1. **Company-Specific Daily Retail Net Selling (₹ or shares):** Requires PAN-level depository holdings (`CDSL`/`NSDL`) or broker-client order tags; unavailable publicly.
2. **Intraday Bid-Ask Spreads & Level-2 Market Depth (2021–2026):** Requires paid NSE tick-by-tick order-book history (`L2`/`TAQ`); unavailable via free archives. *Consequence:* Bid-ask spread will be omitted rather than approximated with synthetic spreads (`prd.txt` §3.6), while daily High-Low range and Amihud illiquidity serve as verified liquidity proxies.
3. **Grey Market Premium (GMP):** Unregulated informal quotes lacking verifiable provenance; excluded from primary econometric estimation.

---

## 3. Critical Data Risks Identified During Phase 0 Probing

1. **Corporate-Action Discontinuities in Raw NSE Bhavcopy (`NYKAA` Test Case):**
   Our Phase 0 probe confirmed that on `10-Nov-2022`, `sec_bhavdata_full` recorded `PREV_CLOSE = 1060.30` and `CLOSE_PRICE = 188.25` (an apparent `-82.2%` crash that was actually a 5:1 bonus ex-date). *Solution:* Maintain both raw NSE `CLOSE_PRICE` (for exact historical rupee turnover/traded price verification) and an explicit corporate-action-adjusted price factor verified against `DS-05` (`events=splits,div`) and NSE/BSE corporate action notices. Returns and BHARs MUST use adjusted prices!
2. **Symbol Renames & Survivorship Bias (`ZOMATO -> ETERNAL` Test Case):**
   Our probe found `ZOMATO` missing from current `EQUITY_L.csv` and `404` on Yahoo Finance, whereas `ETERNAL` (`INE758T01015`) preserves the complete history back to `23-Jul-2021`. *Solution:* Index every security by immutable **ISIN** + symbol-history mapping table (`old_symbol`, `new_symbol`, `effective_date`) so historical `sec_bhavdata_full` joins never drop renamed firms.
3. **April 1, 2022 Regulatory Regime Break (`sebi2024`):**
   IPOs listed before vs. after April 1, 2022 operate under fundamentally different NII allotment mechanics (pro-rata vs. lottery + s-NII/b-NII split), NBFC funding caps (₹1 Cr limit), and anchor lock-in rules (uniform 30d vs. 50%/50% at 30d/90d). *Solution:* Focus the primary 15–20 IPO featured sample on the **post-April 2022 unified regulatory regime** (or explicitly stratify and include a pre/post regime indicator if 2021–early-2022 iconic tech IPOs like `ETERNAL`/`NYKAA`/`PAYTM` are included for Reg 6(2) diversity).
4. **Chittorgarh Detail-Page Paywall (`IPOMatrix` Gate):**
   Detailed per-category shares-offered/bid tables on some Chittorgarh HTML pages are paywalled, though Report 21 JSON still returns category oversubscription (`QIB (x)`, `sNII (x)`, `bNII (x)`, `Retail (x)`) and Report 82 JSON returns issue size, Fresh/OFS split, and ISIN. *Solution:* Retrieve exact category share allocations directly from each IPO's official **RHP / Prospectus / Basis of Allotment** (`DS-08`) or verified SEBI ICDR Reg 6(1)/6(2) quota rules for the 15–20 featured companies, using Chittorgarh Report 21/82 for universe screening and cross-checks.
5. **NSE Archive Filename & Holiday Handling:**
   `sec_bhavdata_full_DDMMYYYY.csv` and `ind_close_all_DDMMYYYY.csv` return `404` on exchange holidays/weekends. *Solution:* Build an exchange trading-calendar builder (derived from `^NSEI` / `ind_close_all` trading dates) before batch-fetching bhavcopy files.

---

## 4. Feasibility Summary by Deliverable

| Component | Feasibility | Necessary Design Adaptation |
|---|---|---|
| 15–20 Diverse Mainboard IPO Dataset (2021–2025/26) | **High** | Anchor joins on ISIN; pair NSE bhavcopy with Yahoo adjustment factors; cover winners, flat listings, and discount listings across Reg 6(1) & 6(2). |
| Returns, CAR, BHAR, Wealth Relatives, Drawdowns | **High** | Compute in event-time trading sessions (`T=1, 5, 10, 20, 30, 60, 90, 180, 252`) against NIFTY 50, NIFTY 500, and matched NIFTY sector index. |
| Daily Liquidity & Volatility Metrics | **High** (with scope limit) | Implement Amihud ILLIQ, Free-Float Turnover, Abnormal Turnover, High-Low Range, Realised Volatility, Delivery Ratio (`DELIV_PER`). Omit intraday bid-ask spread due to no free L2 archive. |
| Selling-Pressure Estimation | **Moderate (Proxy-Only)** | Construct multi-proxy suite: (i) SEBI-calibrated pre-listing exit-capacity & disposition proxy, (ii) signed abnormal delivery/turnover shocks, (iii) $T+30$/$T+90$ anchor unlock overhangs. Never claim direct retail net sell observation. |
| Counterfactual Valuation Simulation | **Moderate (Conditional Structural)** | Reject Day-0 synthetic control (no pre-listing series) and reject naive per-stock OLS on contemporaneous volume (endogeneity). Use pooled liquidity-interacted price-impact model + stationary bootstrap intervals + placebo/matched baselines. |
