# Research Questions

## 1. Central Research Question

> **How is post-listing investor exit behaviour—particularly retail and non-institutional flipping following listing gains alongside staggered institutional anchor unlocks—associated with listing-day price discovery, aftermarket liquidity, and medium-to-long-term stock performance in Indian mainboard IPOs, and how might observed post-listing price trajectories differ under alternative, economically disciplined selling-pressure scenarios?**

---

## 2. Focused Sub-Questions (Mapped to Observable Indian Data)

Because PAN-level depository holdings (`CDSL`/`NSDL`) are confidential (`feasibility_report.md`), every sub-question below is explicitly formulated so it can be investigated rigorously using verified public Indian exchange, regulatory, and primary-offer datasets without fabricating investor-level sell flows:

1. **RQ1 (Listing Gains vs. Aftermarket Trajectory):** Across Indian mainboard IPOs, how do issue-to-open listing gains ($\text{LG}_i$) and listing-day intraday reversals relate to cumulative and buy-and-hold abnormal returns ($\text{CAR}_{i,T}$, $\text{BHAR}_{i,T}$) over $T \in \{5, 10, 20, 30, 60, 90, 180, 252\}$ trading sessions relative to broad (`Nifty 50`, `Nifty 500`) and sectoral benchmarks?
2. **RQ2 (Primary Demand Composition & Post-Listing Returns):** How do pre-listing investor-category demand and allocation structure—specifically Retail oversubscription ($\text{Sub}^{\text{RII}}_i$), NII oversubscription ($\text{Sub}^{\text{NII}}_i$), QIB oversubscription ($\text{Sub}^{\text{QIB}}_i$), Offer-for-Sale share ($S^{\text{OFS}}_i / S^{\text{tot}}_i$), and Regulation 6(1) vs. 6(2) eligibility—relate to post-listing return drift and drawdown severity?
3. **RQ3 (Selling-Pressure Proxies & Aftermarket Liquidity):** How do observable secondary-market trading proxies—abnormal free-float turnover ($\text{AbnTO}_{i,t}$), signed abnormal delivery volume ($Q^{\text{Deliv}}_{i,t}$), average trade size ($\text{Val}_{i,t} / N^{\text{trd}}_{i,t}$), and SEBI-calibrated disposition-pressure intensity ($Q^{\text{SEBI}}_{i,t}$)—co-move with daily Amihud illiquidity ($\text{ILLIQ}_{i,t}$) and realised return volatility?
4. **RQ4 (Two-Wave Supply Structure: Week-1 Retail Flipping vs. T+30/T+90 Anchor Unlocks):** Controlling for broad market and sector returns, do post-listing abnormal returns and liquidity shocks cluster asymmetrically around (a) Sessions $t \in [0, 5]$ (where `sebi2024` documents 50.2% individual and 63.3% NII exits) and (b) the $T+30$ and $T+90$ anchor lock-in unlock windows (where `sebi2026` documents staggered FPI/MF institutional supply)?
5. **RQ5 (Temporary Liquidity Pressure vs. Permanent Repricing):** Does elevated post-listing selling-pressure intensity generate purely transitory price concessions that revert over subsequent trading sessions (`chordia2004`, `almgren2001`), or is it associated with persistent medium-term price underperformance (`derrien2005`, `clarke2016`)?
6. **RQ6 (Structural Counterfactual Sensitivity & Uncertainty):** When price-impact sensitivity ($\hat{\lambda}_{i,t}$) is estimated via a pooled, liquidity-interacted panel framework, how sensitive are simulated price trajectories to alternative selling-pressure intensity, duration, and liquidity scenarios—and how wide are stationary-bootstrap uncertainty bands (`politis1994`) relative to baseline noise?
