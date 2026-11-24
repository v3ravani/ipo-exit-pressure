# Initial Research Methodology (`Phase 0 Design & Critical Evaluation`)

This document specifies the initial empirical, econometric, and counterfactual simulation methodology, including a **critical defensibility audit** of candidate models proposed in `prd.txt` §3.5–3.8 before any production code is written.

---

## 1. Universe Construction & Stratified Sample Selection Protocol

To avoid outcome-based cherry-picking (`prd.txt` §1.5, §4.1), sample selection will proceed in two reproducible stages in Phase 1:

1. **Eligible Mainboard Universe Construction (`2021–2025`):**
   - Extract all NSE/BSE mainboard equity IPOs from Chittorgarh Report 82 (`DS-09`) cross-checked against NSE `EQUITY_L.csv` (`DS-02`) and historical bhavcopy archives (`DS-01`).
   - Strictly **exclude** SME IPOs (NSE Emerge / BSE SME) (`arora2021`), REITs/InvITs, FPOs, and debt issuances.
   - Verify immutable **ISIN** mapping and record any symbol renames (e.g., `ZOMATO` $\to$ `ETERNAL`, `INE758T01015`) or delistings/mergers so survivorship bias is prevented.
   - Tag each IPO by **regulatory regime**: `Pre-Apr-2022` vs. `Post-Apr-2022` (capturing SEBI's April 1, 2022 NII lottery + s-NII/b-NII split + bifurcated 30d/90d anchor lock-in reform).

2. **Featured Sample Selection (`15–20` Mainboard IPOs via Stratified Quota Matrix):**
   Rather than picking famous winners, select 15–20 IPOs across a pre-specified stratification grid requiring $\ge 180$ post-listing trading sessions (with at least 12–15 having $\ge 252$ sessions) and complete RHP/bhavcopy/subscription data:
   - **Listing Outcome Strata:** (a) Strong listing gains ($\text{LG}_i > 30\%$), (b) Moderate gains ($5\% \le \text{LG}_i \le 30\%$), (c) Flat/near-issue ($-5\% < \text{LG}_i < 5\%$), and (d) Listing discounts ($\text{LG}_i \le -5\%$).
   - **Issue Size & Regulatory Route:** Span small/mid mainboard (₹250–1,000 Cr), large (₹1,000–5,000 Cr), and mega ($>$ ₹5,000 Cr) issues, covering both Regulation 6(1) profitability issuers and Regulation 6(2) non-profitability/tech issuers, as well as pure Fresh, mixed, and pure OFS structures.
   - **Sectoral Diversity:** Span Technology/Digital Platforms, Financial Services/NBFCs, Manufacturing/Engineering, Consumer/Retail, Healthcare/Pharma, and Infrastructure/Energy.
   - **Transparency:** Maintain a complete `company_selection_report` recording inclusion/exclusion criteria for every screened candidate (`prd.txt` §4.10).

---

## 2. Return, Benchmark, and Event-Time Conventions

All horizon calculations use **exact NSE trading sessions** $t \in \{0, 1, 2, \dots, T\}$, where $t=0$ is the official listing session (`prd.txt` §3.2–3.4):

1. **Listing-Day Decomposition (`prd.txt` §3.3):**
   - **Issue-to-Open Listing Gain:** $\text{LG}_i = \frac{P^{\text{open}}_{i,0} - P^{\text{issue}}_i}{P^{\text{issue}}_i}$
   - **Listing Open-to-Close Intraday Return:** $R^{\text{intraday}}_{i,0} = \frac{P^{\text{close}}_{i,0} - P^{\text{open}}_{i,0}}{P^{\text{open}}_{i,0}}$
   - **Issue-to-Close Listing Return:** $R^{\text{close}}_{i,0} = \frac{P^{\text{close}}_{i,0} - P^{\text{issue}}_i}{P^{\text{issue}}_i}$
   - **Listing High-Low Range:** $\text{HL}_{i,0} = \frac{H_{i,0} - L_{i,0}}{\text{VWAP}_{i,0}}$

2. **Post-Listing Session Returns ($t \ge 1$):**
   Using corporate-action-adjusted prices $P^{\text{adj}}_{i,t}$ (anchored to NSE `CLOSE_PRICE` on non-ex dates and adjusted via verified split/bonus/dividend factors):
   $$R_{i,t} = \frac{P^{\text{adj}}_{i,t} - P^{\text{adj}}_{i,t-1}}{P^{\text{adj}}_{i,t-1}}, \qquad r_{i,t} = \ln\left(\frac{P^{\text{adj}}_{i,t}}{P^{\text{adj}}_{i,t-1}}\right)$$
   Evaluated over event horizons $T \in \{5, 10, 20, 30, 60, 90, 180, 252\}$ trading sessions, measured both **from $t=0$ close** (secondary-market investor perspective) and **from issue price** (allottee perspective), kept strictly distinct.

3. **Benchmarks & Abnormal Return Metrics:**
   Each IPO is paired with: (i) Broad market benchmark (`Nifty 500`, with `Nifty 50` robustness), and (ii) Closest matching NSE sectoral index from `DS-03` (`Nifty IT`, `Nifty Financial Services`, `Nifty Auto`, `Nifty Pharma`, `Nifty FMCG`, `Nifty Infrastructure`, etc.).
   - $\text{AR}_{i,t} = R_{i,t} - R_{b,t}$ (for $b \in \{\text{Nifty 500}, \text{Nifty 50}, \text{Sector}\}$)
   - $\text{CAR}_{i,T} = \sum_{t=1}^{T} \text{AR}_{i,t}$
   - $\text{BHAR}_{i,T} = \prod_{t=1}^{T}(1 + R_{i,t}) - \prod_{t=1}^{T}(1 + R_{b,t})$
   - $\text{RW}_{i,T} = \frac{\prod_{t=1}^{T}(1 + R_{i,t})}{\prod_{t=1}^{T}(1 + R_{b,t})}$
   Following `barber1997` and `fama1998`, report **both mean and median** BHAR/RW, skewness-adjusted/bootstrap $p$-values, and a calendar-time portfolio check across all active sample IPOs to guard against cross-sectional clustering.

---

## 3. Liquidity & Multi-Proxy Selling-Pressure Architecture

Consistent with `prd.txt` §3.5 and `aggarwal2003`, we strictly separate six distinct economic concepts:
$$\text{Retail Allocation} \neq \text{Retail Subscription} \neq \text{Actual Retail Selling} \neq \text{Total Turnover} \neq \text{Net Selling Pressure} \neq \text{Price Impact}$$

Because PAN-ISIN daily retail selling is unobservable publicly, we evaluate **three complementary proxy classes** rather than relying on a single ad-hoc measure:

1. **Proxy Class A — Predetermined SEBI-Calibrated Exit-Capacity Pressure ($Q^{\text{SEBI}}_{i,t}$):**
   Uses only information fixed at or prior to $t=0$ open (plus statutory anchor unlock dates), avoiding daily return reverse causality:
   - **Week-1 Flipping Wave ($t \in [0, 4]$):** Combines the IPO's actual Retail + NII allotted share weights ($w^{\text{RII}}_i, w^{\text{NII}}_i$) scaled by `sebi2024` empirical 1-week exit rates conditional on listing-gain bucket ($\text{LG}_i > 20\%$ vs. $0\text{--}20\%$ vs. $<0\%$) and pre/post-April 2022 NII regime, distributed over sessions $t=0\dots 4$ via an empirically tested front-loaded decay profile (with sensitivity checks across uniform vs. exponential decay).
   - **Anchor Unlock Waves ($T+30$ and $T+90$):** Scales locked anchor float ($w^{\text{Anc}}_i$) by `sebi2026` cohort exit intensities around the statutory 30-day (50% tranche) and 90-day (50% tranche) unlock dates.
   *Crucial Disclosure:* $Q^{\text{SEBI}}_{i,t}$ is an **aggregate regulatory calibration of expected supply pressure**, NOT an observation of company $i$'s actual investor-level sales.

2. **Proxy Class B — Signed Abnormal Delivery & Turnover Shocks ($Q^{\text{Deliv}}_{i,t}$, $Q^{\text{Turn}}_{i,t}$):**
   Constructed from daily NSE `sec_bhavdata_full`:
   $$Q^{\text{Deliv}}_{i,t} = -\text{sign}(\text{AR}_{i,t}) \cdot \frac{\max\left(0,\, D_{i,t} - \text{Median}(D_{i,[61,120]})\right)}{\text{TradableFloat}_{i,t}}$$
   and an unsigned/lagged abnormal free-float turnover variant $\text{AbnTO}_{i,t} = \text{TO}_{i,t} / \text{Median}(\text{TO}_{i,[61,120]})$. Because contemporaneous $\text{sign}(\text{AR}_{i,t})$ induces mechanical correlation with $\text{AR}_{i,t}$, we test **lagged** ($t-1$), **contemporaneous** (explicitly flagged for simultaneity), and **volume-surprise + intraday open-to-close sign** variants.

3. **Proxy Class C — Microstructure Liquidity & Reversal Diagnostics (`amihud2002`, `pastor2003`):**
   - Daily Amihud illiquidity: $\text{ILLIQ}_{i,t} = \frac{|R_{i,t}|}{\text{Val}_{i,t} / 10^7}$
   - Intraday range volatility: $\text{HL}_{i,t} = \frac{H_{i,t} - L_{i,t}}{\text{VWAP}_{i,t}}$
   - Average trade size: $\text{ATS}_{i,t} = \frac{\text{Val}_{i,t}}{N^{\text{trd}}_{i,t}}$ (lower values during high turnover indicate fragmented retail/small-lot flow).

---

## 4. Critical Defensibility Evaluation of `prd.txt` §3.7–3.8 Candidate Models

Before committing to a final mathematical formulation in Phase 2–3, we audit the candidate equations in `prd.txt` §3.7–3.8 against econometric theory:

### Candidate Panel Specification (`prd.txt` §3.7):
$$\text{AR}_{i,t} = \alpha + \beta_1 \text{PressureProxy}_{i,t} + \beta_2 R_{m,t} + \beta_3 R_{s,t} + \beta_4 \text{Liquidity}_{i,t} + \beta_5 \text{Volatility}_{i,t} + \mu_i + \varepsilon_{i,t}$$

- **Critique 1 (Redundant Market/Sector Terms if Dependent Variable is $\text{AR}_{i,t}$):** If $\text{AR}_{i,t} = R_{i,t} - R_{m,t}$, including $R_{m,t}$ on the RHS estimates $\beta_2 = \beta_{i,m} - 1$ (adjusting for unit-beta restriction). More cleanly, put raw excess/log return $r_{i,t}$ on the LHS and control directly for $r_{m,t}$ and sector-orthogonal residual $r^{\perp}_{s,t}$, or keep $\text{AR}_{i,t}$ on LHS with sector-minus-market spread $(R_{s,t} - R_{m,t})$ on RHS to avoid collinearity between $R_{m,t}$ and $R_{s,t}$!
- **Critique 2 (Contemporaneous Liquidity & Volatility Endogeneity):** Same-day $\text{ILLIQ}_{i,t}$ and $\text{HL}_{i,t}$ both contain contemporaneous $|R_{i,t}|$ or range in their numerators. Using $t$ values on the RHS creates mechanical bias; therefore, **lagged ($t-1$ or rolling $[t-20, t-1]$)** liquidity and volatility controls must be used.
- **Critique 3 (Standard Errors):** Daily equity panels exhibit cross-sectional correlation on calendar dates and serial correlation within IPOs. Use two-way clustered standard errors (firm + calendar date) or Driscoll-Kraay SEs alongside `HC3` checks.

### Candidate Structural Counterfactual (`prd.txt` §3.8):
$$\Delta \log(P_{i,t}) = \mu_{i,t} - \lambda_i Q_{i,t} + \varepsilon_{i,t}, \qquad \log(P^{\text{CF}}_{i,t}) = \log(P^{\text{BASE}}_{i,t}) + \lambda_i [Q^{\text{BASE}}_{i,t} - Q^{\text{CF}}_{i,t}]$$

- **Critique 4 (Firm-Specific $\lambda_i$ Identification Risk):** With $N=15\text{--}20$ IPOs and concentrated selling in only ~5–15 early trading days, estimating an unrestricted separate $\lambda_i$ per company risks noisy sign flips or extreme variance. **Design Decision:** Test a **pooled liquidity-interacted price-impact model** $\lambda_{i,t} = \lambda_0 + \lambda_1 \overline{\text{ILLIQ}}_{i,t-1}$ (with firm random/fixed slopes evaluated in Phase 2–3 against unrestricted $\lambda_i$ via out-of-sample RMSE!).
- **Critique 5 (Pure Permanent Impact Fallacy):** Simply cumulating $\lambda_i [Q^{\text{BASE}}_{i,t} - Q^{\text{CF}}_{i,t}]$ assumes 100% of daily selling pressure creates *permanent* price impact (so lowering selling pressure raises terminal price forever). `almgren2001` and `chordia2004` show price impact has both a **permanent** component ($\lambda_{\text{perm}}$) and a **temporary/reverting** component ($\lambda_{\text{temp}}$, which mean-reverts at rate $\theta$ over subsequent sessions). Our Phase 2/3 engine will explicitly estimate distributed lags of $Q_{i,t}$ so the counterfactual distinguishes temporary liquidity dips from persistent valuation shifts.
- **Critique 6 (Why Pre-Listing Synthetic Control is Rejected):** `abadie2010` requires pre-treatment trajectories prior to $t=0$, which do not exist for IPOs. Counterfactual trajectories will therefore be validated through: (a) **Layer A** walk-forward return prediction, (b) **Layer B** out-of-sample stability of $\hat{\lambda}$ and residual diagnostics, and (c) **Layer C** stationary block bootstrap (`politis1994`) intervals, alternative proxy sensitivity, matched-IPO comparators, and non-unlock placebo window tests.

---

## 5. Summary of Necessary Methodological Changes Relative to `prd.txt` Initial Candidates

1. **LHS/RHS Cleanliness:** Model $r_{i,t}$ (or sector-adjusted return) with lagged $[t-20, t-1]$ liquidity/volatility controls rather than contemporaneous $\text{ILLIQ}_{i,t}$ or collinear $(R_{m,t}, R_{s,t})$.
2. **Pooled Liquidity-Interacted $\lambda_{i,t}$ vs. Noisy $\lambda_i$:** Default to pooled/hierarchical estimation ($\lambda_{i,t} = \lambda_0 + \lambda_1 \overline{\text{ILLIQ}}_{i,t-1}$) unless out-of-sample Layer B tests justify firm-specific heterogeneity.
3. **Permanent + Temporary Impact Decomposition:** Test distributed lags ($t \dots t-5$) so reduced-pressure counterfactuals do not fabricate permanent price gains if observed impact is temporary liquidity noise.
4. **April 2022 Regime Control & SEBI Anchor Unlocks:** Incorporate the `Apr 2022` NII/Anchor regulatory break and `T+30` / `T+90` unlock windows directly alongside Week-1 retail exit pressure.
