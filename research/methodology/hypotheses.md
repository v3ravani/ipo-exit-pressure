# Testable Research Hypotheses (`Phase 0 Specification`)

Each hypothesis below is falsifiable using observable Indian exchange/offer data and explicitly discloses any identification limits arising from unobserved account-level retail sells. Hypotheses that would require private PAN-level daily sell flows have been reformulated to test observable market proxies and predetermined supply covariates (`prd.txt` §0, §8.4).

---

## Hypothesis 1: Disposition-Driven Early Turnover & Listing-Gain Reversal
- **Statement ($H_1$):** Mainboard IPOs with higher issue-to-open listing gains ($\text{LG}_i > 20\%$) exhibit significantly higher Session 0–5 abnormal free-float turnover ($\text{AbnTO}_{i,[0,4]}$) and smaller average trade sizes ($\text{Val}/N^{\text{trd}}$) than flat or discount listings, consistent with SEBI's documented retail disposition effect (`sebi2024`, `odean1998`). Conditional on extreme retail oversubscription ($\text{Sub}^{\text{RII}}_i$), higher initial listing gains are negatively associated with subsequent medium-horizon buy-and-hold abnormal returns ($\text{BHAR}_{i,[5,90]}$) (`derrien2005`, `clarke2016`).
- **Null ($H_{0,1}$):** Post-listing turnover and $\text{BHAR}_{i,[5,90]}$ are invariant to $\text{LG}_i$ and $\text{Sub}^{\text{RII}}_i$ after controlling for market and sector returns.
- **Empirical Test:** Cross-sectional rank/quantile comparisons (median Mann-Whitney / permutation tests given BHAR skewness, `barber1997`) + cross-sectional OLS/robust regressions with `HC3` standard errors.

## Hypothesis 2: Liquidity-Scaled Contemporaneous Price Impact of Selling-Pressure Proxies
- **Statement ($H_2$):** Daily abnormal returns ($\text{AR}_{i,t}$) are negatively associated with directional selling-pressure proxies—specifically signed abnormal delivery shock ($Q^{\text{Deliv}}_{i,t}$) and predetermined SEBI-calibrated exit pressure ($Q^{\text{SEBI}}_{i,t}$)—and this negative price sensitivity ($\lambda_{i,t}$) is strictly steeper (more negative) when Amihud illiquidity ($\text{ILLIQ}_{i,t}$) is higher (`kyle1985`, `amihud2002`).
- **Null ($H_{0,2}$):** Neither selling-pressure proxies nor their interaction with $\text{ILLIQ}_{i,t}$ have significant explanatory power for $\text{AR}_{i,t}$ after controlling for market returns, sector returns, and firm fixed effects.
- **Empirical Test & Endogeneity Control:** Two-way / firm fixed-effects panel regressions (`AR_{i,t} ~ Q_{i,t} + Q_{i,t} * ILLIQ_{i,t-1} + R_{m,t} + R_{s,t} + mu_i`) using lagged illiquidity and predetermined $Q^{\text{SEBI}}_{i,t}$ alongside contemporaneous/lagged $Q^{\text{Deliv}}_{i,t}$ to separate reverse causality from supply pressure.

## Hypothesis 3: Temporary Liquidity Concession vs. Permanent Price Impact
- **Statement ($H_3$):** Under `almgren2001` and `chordia2004`, a measurable fraction of selling-pressure price impact during high-turnover exit windows ($t \in [0, 4]$ and unlock windows) is *transitory*, manifesting as positive next-day or multi-day return reversals following lagged pressure spikes ($Q_{i,t-1}, Q_{i,t-2}$), while persistent sentiment unwind operates gradually over 30–180 sessions.
- **Null ($H_{0,3}$):** Lagged selling-pressure proxies carry zero or negative coefficients in return-reversal specifications (no liquidity-provision bounce).
- **Empirical Test:** Distributed-lag panel regression $\text{AR}_{i,t} = \alpha_i + \beta_0 Q_{i,t} + \sum_{k=1}^{5} \beta_k Q_{i,t-k} + \mathbf{\gamma}'\mathbf{X}_{i,t} + \varepsilon_{i,t}$; test $\beta_0 < 0$ vs. $\sum_{k=1}^{5}\beta_k > 0$ (partial reversal) vs. $\beta_0 + \sum \beta_k < 0$ (net permanent drag).

## Hypothesis 4: Anchor Lock-In Unlock Supply Shocks ($T+30$ and $T+90$)
- **Statement ($H_4$):** Under SEBI's post-April 2022 bifurcated lock-in rule (`sebi2026`), mainboard IPOs experience elevated abnormal delivery volume and negative cumulative abnormal returns around the first 50% anchor unlock window ($T+30 \pm 3$ sessions), with stronger negative pressure in smaller issue-size cohorts and issues with higher anchor share overhang ($N^{\text{Anc}}_i / \text{Float}_i$).
- **Null ($H_{0,4}$):** Cumulative abnormal returns and abnormal turnover in the $T+30$ and $T+90$ unlock windows do not differ significantly from non-unlock placebo windows.
- **Empirical Test:** Event-window CAR/abnormal-turnover comparison across $[T+27, T+33]$ and $[T+87, T+93]$ vs. non-unlock placebo windows $[T+45, T+51]$ and $[T+110, T+116]$, stratified by issue size and anchor allocation.

## Hypothesis 5: Pre-Listing Allocation & Issue Structure Moderation (Fresh vs. OFS, Reg 6(1) vs. 6(2))
- **Statement ($H_5$):** Post-listing volatility and medium-run abnormal returns differ systematically between profitability-route IPOs (Regulation 6(1), $\ge 35\%$ retail quota) and non-profitability-route / high-OFS IPOs (Regulation 6(2), $\le 10\%$ retail quota, $\ge 75\%$ QIB) (`sebi2024`), even after adjusting for broad market and sector movements.
- **Null ($H_{0,5}$):** Issue structure (Reg 6(1) vs. 6(2), OFS share) exhibits no systematic association with post-listing abnormal returns, liquidity, or drawdown.
- **Empirical Test:** Panel interaction terms and subgroup non-parametric tests comparing Reg 6(1) vs. Reg 6(2) and high-OFS ($>50\%$) vs. fresh-capital-heavy IPOs.

## Hypothesis 6: Out-of-Sample Explanatory Stability (Model Discipline Check)
- **Statement ($H_6$):** A parsimonious pooled liquidity-interacted price-impact specification outperforms a naive constant-mean benchmark in explaining out-of-sample return variance during high-pressure event windows, whereas unregularised per-company OLS $\hat{\lambda}_i$ overfits short IPO histories and degrades out-of-sample RMSE.
- **Null ($H_{0,6}$):** Pooled structural specifications yield no out-of-sample improvement over simple market-adjusted or constant-mean baselines.
- **Empirical Test:** Chronological / leave-one-IPO-out cross-validation comparing Layer A/B RMSE, MAE, directional accuracy, and Diebold-Mariano / residual diagnostics. *If $H_6$ is rejected in Phase 2/3, we will report that honestly and simplify the counterfactual baseline accordingly (`prd.txt` §15).*
