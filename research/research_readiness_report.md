# Phase 0 Research-Readiness Report

**Project:** Beyond Listing-Day Gains: Retail IPO Selling Behaviour and Long-Term Stock Performance in India  
**Gate:** Exit Evaluation for Phase 0 (`Research and Feasibility`) $\to$ Phase 1 (`Repository and Data Foundation`)  
**Date:** 2026-11-24

This report directly addresses the seven readiness criteria in `prd.txt` §2.7 and documents what is feasible, what is not, what requires further investigation in Phase 1, and which methodological changes are mandatory before coding.

---

## 1. Answers to the Seven Mandatory Readiness Questions (`prd.txt` §2.7)

### Q1. What has existing research already established?
- **Global IPO dynamics:** IPOs exhibit substantial short-run underpricing followed by long-run underperformance concentrated in high-sentiment cohorts and small issuers (`ritter1991`, `loughran1995`, `brav2000`, `derrien2005`, `ljungqvist2006`), though measurement is highly sensitive to BHAR skewness, benchmark choice, and event-time vs. calendar-time aggregation (`barber1997`, `fama1998`).
- **Volume $\neq$ Flipping:** Using proprietary clearing/depository registries, `aggarwal2003` and `ellis2006` prove that Day-1 volume is dominated by secondary market-making and churning—allottee flipping is ~19% of Day-1 volume. Meanwhile, `odean1998` and `bayley2006` prove retail investors exhibit a strong disposition effect (selling winners faster than losers), while `barber2008` show non-allottee retail traders are net *buyers* on high-attention days.
- **Indian institutional context:** India's transparent live bookbuilding (`neupane2012`, `khurshed2014`), mandatory non-discretionary quotas (`bubna2011`), and sentiment-driven retail oversubscription (`clarke2016`) generate strong initial returns followed by post-listing reversals (`sahoo2010`), while SME IPOs behave distinctly from mainboard issues (`arora2021`).
- **Official SEBI 2024 & 2026 evidence:** Across 144 mainboard IPOs (Apr 2021–Dec 2023), `sebi2024` proves 53.9% of non-anchor shares exit in Week 1 (Individuals 50.2%, Retail quota 42.7%, NII 63.3%, MFs 3.3%), with individual Week-1 exit jumping from 23.3% (negative return) to 67.6% ($>20\%$ gain, $r=0.70$), and reveals the April 1, 2022 NII lottery + NBFC cap reform cut big-ticket NII flipping from ~70% to ~25%. Complementarily, `sebi2026` (242 mainboard IPOs, Apr 2022–Oct 2025) proves anchor exits rise from 3.2% ($T+30$) to 17.3% ($T+90$) and 50.7% ($T+365$), with $>10\%$ 30-day anchor exits associating with −3.5% mean (−6.0% median) price declines over $T+29 \to T+33$.

### Q2. What exactly is the research gap?
As detailed in `research/literature/research_gap_matrix.md`, six literature-backed gaps remain:
1. SEBI (`sebi2024`, `sebi2026`) reports aggregate cross-sectional snapshots without modelling daily aftermarket price impact, liquidity absorption, or counterfactual price trajectories across trading sessions.
2. Academic Indian IPO studies (`sahoo2010`, `clarke2016`) precede the post-2021 retail demat boom, Regulation 6(2) new-age tech listings, and the April 2022 NII/Anchor regime shift, and have not tested daily NSE delivery data (`DELIV_QTY`/`DELIV_PER`) alongside free-float turnover.
3. No unified empirical framework connects *Week-1 retail/NII flipping* (`sebi2024`) with *T+30/T+90 anchor unlock supply shocks* (`sebi2026`) and *temporary vs. permanent microstructure price impact* (`almgren2001`, `chordia2004`).

### Q3. What can be measured using actual Indian market data?
Our Phase 0 endpoint probes (`source_inventory.md`) verified HTTP 200 access to:
- **Daily NSE Equity Bhavcopy (`sec_bhavdata_full`, 2021–2026):** Open, High, Low, Close, VWAP, Traded Quantity, Turnover, Number of Trades, Delivery Quantity, and Delivery Percentage.
- **Corporate-Action Adjustment (`Yahoo v8 chart API` + NSE/BSE notices):** Verified splits/bonuses/dividends and adjusted closes (tested on `NYKAA` 5:1 bonus) + ISIN mapping (`EQUITY_L.csv`, handling `ZOMATO` $\to$ `ETERNAL`).
- **Official NSE Benchmarks (`ind_close_all`, 2021–2026):** 128 daily indices including `Nifty 50`, `Nifty 500`, and sectoral indices (`Nifty IT`, `Nifty Bank`, `Nifty Auto`, `Nifty Pharma`, `Nifty Financial Services`, etc.).
- **IPO Metadata, Subscriptions & Fundamentals (`Chittorgarh JSON Reports 82 & 21`, `SEBI RHP/Offer Documents`, `Screener.in`):** Issue price, price band, Fresh vs. OFS split, category oversubscriptions (`QIB`, `sNII`, `bNII`, `Retail`), pre/post financials, and quarterly institutional/public shareholding.

### Q4. What cannot be directly observed?
1. **Company-specific daily net retail selling** (requires confidential PAN-ISIN CDSL/NSDL holdings).
2. **Historical intraday bid-ask spreads and Level-2 order-book depth** (requires commercial NSE tick archives).
3. **Pre-listing secondary trading baselines** (IPOs have no pre-$t=0$ stock price series).

### Q5. Which hypotheses can genuinely be tested?
All six hypotheses in `research/methodology/hypotheses.md` ($H_1$–$H_6$) are strictly testable with public Indian data:
- $H_1$: Listing gains & retail oversubscription vs. Week-1 abnormal turnover, trade size, and medium-run BHARs.
- $H_2$: Liquidity-scaled panel association between selling-pressure proxies ($Q^{\text{SEBI}}_{i,t}, Q^{\text{Deliv}}_{i,t}$) and daily abnormal returns.
- $H_3$: Temporary reversal vs. permanent price impact across distributed lags ($t \dots t-5$).
- $H_4$: Abnormal turnover and CAR around statutory $T+30$ and $T+90$ anchor unlock windows vs. placebo windows.
- $H_5$: Differences across Regulation 6(1) vs. 6(2) and high-OFS vs. fresh-capital issues.
- $H_6$: Out-of-sample stability of pooled $\hat{\lambda}_{i,t}$ vs. naive per-firm $\hat{\lambda}_i$ and constant-mean baselines.

### Q6. Which methodology is appropriate?
- **Universe & Sample:** ISIN-keyed mainboard universe (`2021–2025`), stratified 15–20 IPO sample spanning gains, flat listings, and discounts (primarily post-April 2022 regime, or explicitly regime-controlled).
- **Performance:** Exact trading-session event time, corporate-action-adjusted returns, CAR, BHAR (mean + median), Relative Wealth, and calendar-time robustness against `Nifty 500`, `Nifty 50`, and matched sectoral indices.
- **Econometric Estimation:** Pooled panel with firm fixed effects, lagged $[t-20, t-1]$ Amihud illiquidity and volatility controls, predetermined SEBI-calibrated Week-1 + $T+30$/$T+90$ supply covariates alongside lagged/signed delivery shocks, and two-way clustered standard errors.

### Q7. What is required to make a defensible counterfactual estimate?
1. Reject pre-listing synthetic control (`abadie2010` fails without pre-listing series) and reject unregularised firm-by-firm OLS $\hat{\lambda}_i$ on contemporaneous volume (severe endogeneity and small-$N$ overfitting).
2. Estimate a **pooled liquidity-interacted structural price-impact model** ($\lambda_{i,t} = \lambda_0 + \lambda_1 \overline{\text{ILLIQ}}_{i,t-1}$) with **permanent vs. temporary decay separation** (`almgren2001`).
3. Compute **stationary block bootstrap** uncertainty bands (`politis1994`) preserving return/turnover autocorrelation.
4. Validate across three independent layers (Layer A return prediction, Layer B parameter stability/placebo checks, Layer C proxy sensitivity), and label all counterfactual trajectories explicitly as *conditional structural scenario simulations*, never observed history.

---

## 2. Feasibility & Risk Matrix for Phase 1 Readiness

| Area | Status | Action Required in Phase 1 |
|---|---|---|
| Historical daily OHLCV, delivery, and trade counts (`DS-01`) | **Feasible** | Build trading-calendar-aware archive downloader with SHA-256 checksums and raw file preservation. |
| Corporate-action adjustment & symbol-rename mapping (`DS-02`, `DS-05`) | **Feasible** | Build ISIN-keyed master + symbol-history table (`ZOMATO -> ETERNAL`) + split/bonus validation against `sec_bhavdata_full`. |
| Broad & sectoral NIFTY benchmarks (`DS-03`) | **Feasible** | Map each featured IPO to exact `ind_close_all` sectoral index name and cross-check against `^NSEI`/`^CRSLDX`. |
| Detailed IPO category share counts (behind Chittorgarh `IPOMatrix` gate) | **Requires Phase 1 verification** | Extract exact allotted share counts per category (`QIB`, `Anchor`, `sNII`, `bNII`, `Retail`) from SEBI RHP / Basis of Allotment PDFs (`DS-08`) for the 15–20 featured companies. |
| Company logos (`prd.txt` §4.11) | **Requires Phase 1 verification** | Source directly from official company websites / IR media kits with attribution manifest (never use unverified aggregators or generated SVGs). |
| Public API blocks (`www.nseindia.com`, `api.bseindia.com` 403) | **Infeasible directly** | Bypassed cleanly via official `nsearchives.nseindia.com` static CSV/ZIP archives (`HTTP 200`). |
| Daily company-level retail net sells & L2 bid-ask spreads | **Infeasible (Non-public)** | Explicitly disclosed in methodology, UI, and paper; replaced by multi-proxy suite and daily Amihud/High-Low liquidity metrics. |
