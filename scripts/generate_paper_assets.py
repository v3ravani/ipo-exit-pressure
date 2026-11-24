"""Programmatic generator for LaTeX booktabs tables and vector PDF figures from verified processed datasets."""

from __future__ import annotations

import json
import sqlite3

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from ipo_research.config import PROCESSED_DATA_DIR, RESEARCH_DIR
from ipo_research.models.counterfactual import (
    StructuralImpactModel,
    simulate_counterfactual,
)

PAPER_DIR = RESEARCH_DIR / "paper"
FIG_DIR = PAPER_DIR / "figures"
TAB_DIR = PAPER_DIR / "tables"
FIG_DIR.mkdir(parents=True, exist_ok=True)
TAB_DIR.mkdir(parents=True, exist_ok=True)

# Reference aesthetic palette matching Algorithmic_Dependency_India.pdf & PRD §5.2
TEAL = "#145C59"
FOREST = "#315B48"
BAND = "#E9EFED"
INK = "#292D2C"
MUTED = "#747B75"
RULE = "#D8DBD4"
POS = "#28734F"
NEG = "#B34A45"

mpl.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "font.size": 8.5,
        "axes.edgecolor": RULE,
        "axes.linewidth": 0.7,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
        "axes.grid": True,
        "grid.color": "#ECEEE9",
        "grid.linestyle": "--",
        "grid.linewidth": 0.6,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
    }
)


def _tex_escape(s: str) -> str:
    return (
        str(s)
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("_", r"\_")
        .replace("#", r"\#")
    )


def _fmt_p(p: float | None) -> str:
    if p is None or pd.isna(p):
        return "---"
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def _stars(p: float | None) -> str:
    if p is None or pd.isna(p):
        return ""
    if p < 0.01:
        return "$^{***}$"
    if p < 0.05:
        return "$^{**}$"
    if p < 0.10:
        return "$^{*}$"
    return ""


def generate_figures(summary: pd.DataFrame, panel: pd.DataFrame, emp: dict) -> None:
    """Create 5 publication-grade vector PDF figures from verified data."""
    # Figure 1: Issue-to-Open Listing Gain Distribution (20 IPOs)
    s_sorted = summary.sort_values("listing_gain_pct", ascending=False).copy()
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    colors = [POS if v >= 0 else NEG for v in s_sorted["listing_gain_pct"]]
    ax.bar(range(len(s_sorted)), s_sorted["listing_gain_pct"], color=colors, width=0.72)
    ax.axhline(0, color=INK, linewidth=0.8)
    ax.set_xticks(range(len(s_sorted)))
    ax.set_xticklabels(s_sorted["symbol"], rotation=42, ha="right", fontsize=7.5)
    ax.set_ylabel("Listing Gain (%)")
    ax.set_title(
        "Issue-to-Open Listing Gains Across Stratified Sample (N = 20)",
        fontsize=9.5,
        fontweight="bold",
        color=TEAL,
        loc="left",
        pad=8,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.savefig(FIG_DIR / "fig1_listing_distribution.pdf")
    plt.close(fig)

    # Figure 2: Cumulative Aftermarket Return vs Matched Nifty 500 (Sessions 0..180)
    sub = panel[panel["session_idx"] <= 180].copy()
    sub["stock_ret_cum"] = (sub["stock_cum_factor"] - 1.0) * 100.0
    sub["mkt_ret_cum"] = (sub["mkt_cum_factor"] - 1.0) * 100.0
    agg = (
        sub.groupby("session_idx")
        .agg(
            median_stock=("stock_ret_cum", "median"),
            mean_stock=("stock_ret_cum", "mean"),
            median_mkt=("mkt_ret_cum", "median"),
        )
        .reset_index()
    )
    fig, ax = plt.subplots(figsize=(6.8, 3.0))
    ax.axhline(0, color=MUTED, linestyle=":", linewidth=0.8)
    ax.plot(agg["session_idx"], agg["median_stock"], color=TEAL, linewidth=1.8, label="Median IPO Cumulative Return (%)")
    ax.plot(agg["session_idx"], agg["mean_stock"], color=FOREST, linewidth=1.5, linestyle="--", label="Mean IPO Cumulative Return (%)")
    ax.plot(agg["session_idx"], agg["median_mkt"], color=MUTED, linewidth=1.4, linestyle=":", label="Matched Nifty 500 (%)")
    ax.set_xlabel("Trading Sessions Post-Listing (Day-0 Close = 0%)")
    ax.set_ylabel("Cumulative Return (%)")
    ax.set_title(
        "Post-Listing Cumulative Return vs. Matched Nifty 500 (Sessions 0–180)",
        fontsize=9.5,
        fontweight="bold",
        color=TEAL,
        loc="left",
        pad=8,
    )
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.savefig(FIG_DIR / "fig2_aftermarket_trajectories.pdf")
    plt.close(fig)

    # Figure 3: SEBI-Calibrated Pressure Proxy Q_SEBI vs Observed Median Abnormal Turnover (Sessions 0..95)
    sub_p = panel[panel["session_idx"] <= 95].copy()
    p_agg = (
        sub_p.groupby("session_idx")
        .agg(
            q_sebi_pct=("q_sebi_calibrated", lambda s: float(s.mean()) * 100.0),
            abn_to=("abnormal_turnover", "median"),
        )
        .reset_index()
    )
    fig, ax1 = plt.subplots(figsize=(7.2, 2.9))
    ax1.bar(p_agg["session_idx"], p_agg["q_sebi_pct"], color=TEAL, alpha=0.78, label="Est. SEBI-Calibrated Pressure (% Float, Left)")
    ax1.set_xlabel("Trading Sessions Post-Listing (W1: 0–4; ~T+30: 21; ~T+90: 63)")
    ax1.set_ylabel("Est. Q_SEBI (% Float)", color=TEAL)
    ax1.tick_params(axis="y", labelcolor=TEAL)
    ax1.spines["top"].set_visible(False)

    ax2 = ax1.twinx()
    ax2.plot(p_agg["session_idx"], p_agg["abn_to"], color=NEG, linewidth=1.6, label="Observed Median Abnormal Turnover (x, Right)")
    ax2.set_ylabel("Median Abnormal Turnover (x)", color=NEG)
    ax2.tick_params(axis="y", labelcolor=NEG)
    ax2.spines["top"].set_visible(False)
    ax2.grid(False)

    for marker_x, txt_lbl in [(21, "T+30 (~21)"), (63, "T+90 (~63)")]:
        ax1.axvline(marker_x, color=MUTED, linestyle="--", linewidth=0.7)
        ax1.text(marker_x + 0.8, ax1.get_ylim()[1] * 0.82, txt_lbl, fontsize=7, color=MUTED)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, frameon=False, fontsize=7.5, loc="upper right")
    ax1.set_title(
        "Predetermined Selling-Pressure Intensity vs. Observed Abnormal Turnover",
        fontsize=9.5,
        fontweight="bold",
        color=TEAL,
        loc="left",
        pad=8,
    )
    fig.savefig(FIG_DIR / "fig3_selling_pressure_turnover.pdf")
    plt.close(fig)

    # Figure 4: H4 Anchor Lock-In Expiry Event Comparison
    h4 = emp["h4_anchor_unlocks"]
    cats = ["T+30 Unlock\n(n=74)", "T+90 Unlock\n(n=89)", "Placebo\n(n=171)"]
    mean_to = [h4["t30_window"]["mean_abn_to"], h4["t90_window"]["mean_abn_to"], h4["placebo_window"]["mean_abn_to"]]
    med_to = [h4["t30_window"]["median_abn_to"], h4["t90_window"]["median_abn_to"], h4["placebo_window"]["median_abn_to"]]
    mean_ar = [h4["t30_window"]["mean_ar_pct"], h4["t90_window"]["mean_ar_pct"], h4["placebo_window"]["mean_ar_pct"]]
    med_ar = [h4["t30_window"]["median_ar_pct"], h4["t90_window"]["median_ar_pct"], h4["placebo_window"]["median_ar_pct"]]

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(7.2, 2.7))
    x = np.arange(len(cats))
    w = 0.34
    ax_l.bar(x - w / 2, mean_to, w, color=TEAL, label="Mean Abnormal Turnover")
    ax_l.bar(x + w / 2, med_to, w, color=FOREST, label="Median Abnormal Turnover")
    ax_l.set_xticks(x)
    ax_l.set_xticklabels(cats, fontsize=7.2)
    ax_l.set_ylabel("Turnover Ratio (x)")
    ax_l.set_title("A. Abnormal Turnover (MW p = 5.53e-10)", fontsize=8.5, fontweight="bold", color=TEAL, loc="left")
    ax_l.legend(frameon=False, fontsize=7, loc="upper right")
    ax_l.spines["top"].set_visible(False)
    ax_l.spines["right"].set_visible(False)

    ax_r.axhline(0, color=INK, linewidth=0.7)
    ax_r.bar(x - w / 2, mean_ar, w, color=TEAL, label="Mean Daily AR (%)")
    ax_r.bar(x + w / 2, med_ar, w, color=NEG, label="Median Daily AR (%)")
    ax_r.set_xticks(x)
    ax_r.set_xticklabels(cats, fontsize=7.2)
    ax_r.set_ylabel("Abnormal Return (%)")
    ax_r.set_title("B. Window Abnormal Returns (%)", fontsize=8.5, fontweight="bold", color=TEAL, loc="left")
    ax_r.legend(frameon=False, fontsize=7, loc="upper right")
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_anchor_unlock_events.pdf")
    plt.close(fig)

    # Figure 5: Counterfactual Scenario Showcase (TATATECH & IREDA)
    conn = sqlite3.connect(str(PROCESSED_DATA_DIR / "ipo_research.db"))
    mp_row = conn.execute(
        "SELECT parameter_json FROM model_parameters WHERE specification_name='pooled_liquidity_interacted' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    mp = json.loads(mp_row[0])
    model = StructuralImpactModel(
        model_version="v1.0.0-pooled-liq",
        spec_name="pooled_liquidity_interacted",
        alpha_0=mp["alpha_0"],
        beta_mkt=mp["beta_mkt"],
        beta_sec_spread=mp["beta_sec_spread"],
        lambda_0=mp["lambda_0"],
        lambda_illiq=mp["lambda_illiq"],
        theta_reversal=mp["theta_reversal"],
        residual_std=mp["residual_std"],
        n_obs=mp["n_obs"],
        n_firms=mp["n_firms"],
        firm_alpha=mp.get("firm_alpha", {}),
    )

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.85))
    for ax, (sym, title_lbl) in zip(axes, [("TATATECH", "A. Tata Technologies Ltd (Pure OFS)"), ("IREDA", "B. IREDA Ltd (PSU Hybrid)")], strict=True):
        f_df = panel[panel["symbol"] == sym].sort_values("session_idx").copy()
        isin_val = str(f_df["isin"].iloc[0])
        res_red = simulate_counterfactual(
            f_df, model, isin=isin_val, pressure_multiplier=0.5, horizon_sessions=90, n_bootstrap=250, seed=42
        )
        res_inc = simulate_counterfactual(
            f_df, model, isin=isin_val, pressure_multiplier=1.5, horizon_sessions=90, n_bootstrap=250, seed=42
        )
        s = res_red["series"]
        sx = [r["session_idx"] for r in s]
        obs = [r["observed_price"] for r in s]
        red = [r["counterfactual_price"] for r in s]
        lo = [r["ci_low_90"] for r in s]
        hi = [r["ci_high_90"] for r in s]
        inc = [r["counterfactual_price"] for r in res_inc["series"]]

        ax.fill_between(sx, lo, hi, color=BAND, alpha=0.9, label="90% Bootstrap Band (-50%)")
        ax.plot(sx, obs, color=INK, linewidth=1.6, label="Observed Adjusted (INR)")
        ax.plot(sx, red, color=POS, linewidth=1.3, linestyle="--", label="Reduced Pressure (-50%)")
        ax.plot(sx, inc, color=NEG, linewidth=1.3, linestyle=":", label="Increased Pressure (+50%)")
        ax.set_xlabel("Sessions Post-Listing")
        ax.set_ylabel("Price (INR)")
        ax.set_title(title_lbl, fontsize=8.5, fontweight="bold", color=TEAL, loc="left")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if sym == "TATATECH":
            ax.legend(frameon=False, fontsize=6.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig5_counterfactual_showcase.pdf")
    plt.close(fig)


def generate_tables(summary: pd.DataFrame, panel: pd.DataFrame, emp: dict, val: dict) -> None:
    """Generate 5 booktabs LaTeX tables directly from verified processed CSV/JSON outputs."""
    # Table 1: 20-Company Stratified Sample Overview
    s = summary.sort_values("listing_gain_pct", ascending=False).copy()
    t1 = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Stratified Sample of 20 Post-April 2022 Indian Mainboard IPOs (Screened from 302 Eligible Issues)}",
        r"\label{tab:sample_overview}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{4.5pt}",
        r"\begin{tabular}{llccrrrrrrr}",
        r"\toprule",
        r"\textbf{Symbol} & \textbf{Sector} & \textbf{ICDR} & \textbf{Listed} & \textbf{Price} & \textbf{Size} & \textbf{LG (\%)} & \textbf{90d BHAR} & \textbf{180d Ret} & \textbf{Max DD} & \textbf{Sess.} \\",
        r" &  &  &  & \textbf{(INR)} & \textbf{(INR Cr)} & \textbf{(Open)} & \textbf{(\%)} & \textbf{(\%)} & \textbf{(\%)} & \textbf{(\#)} \\",
        r"\midrule",
    ]
    for _, r in s.iterrows():
        t1.append(
            f"\\texttt{{{_tex_escape(r['symbol'])}}} & {_tex_escape(r['sector'][:18])} & {r['icdr_regulation']} & {r['listing_date']} & "
            f"{r['issue_price']:,.0f} & {r['issue_size_cr']:,.0f} & {r['listing_gain_pct']:+.2f} & "
            f"{r['bhar_90_mkt_pct']:+.2f} & {r['ret_180_pct']:+.2f} & {r['max_drawdown_pct']:.2f} & {int(r['observed_sessions'])} \\\\"
        )
    t1.extend([r"\bottomrule", r"\end{tabular}", r"\end{table*}"])
    (TAB_DIR / "tab1_sample_overview.tex").write_text("\n".join(t1), encoding="utf-8")

    # Table 2: Panel & Cross-Sectional Summary Statistics
    stats_rows = [
        ("Issue Size (INR Cr)", summary["issue_size_cr"], 20, "Cross-Section"),
        ("Issue-to-Open Listing Gain (%)", summary["listing_gain_pct"], 20, "Cross-Section"),
        ("Retail Subscription (x)", summary["retail_x"], 20, "Cross-Section"),
        ("Week-1 Abnormal Turnover (x)", summary["w1_abnormal_turnover"], 20, "Cross-Section"),
        ("90-Session Market BHAR (%)", summary["bhar_90_mkt_pct"], 20, "Cross-Section"),
        ("Daily Stock Return (%)", panel["daily_return"] * 100.0, len(panel), "Daily Panel"),
        ("Daily Nifty 500 Return (%)", panel["mkt_return"] * 100.0, len(panel), "Daily Panel"),
        ("NSE Delivery Percentage (%)", panel["delivery_pct"].dropna(), panel["delivery_pct"].notna().sum(), "Daily Panel"),
        ("Amihud ILLIQ (%/INR Cr)", panel["amihud_illiq"].dropna(), panel["amihud_illiq"].notna().sum(), "Daily Panel"),
        ("Est. Q_SEBI Proxy (% Float)", panel["q_sebi_calibrated"] * 100.0, len(panel), "Daily Proxy"),
    ]
    t2 = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Descriptive Statistics of Primary Offer and Daily Secondary Panel Variables}",
        r"\label{tab:var_summary}",
        r"\scriptsize",
        r"\begin{tabular}{lrrrr}",
        r"\toprule",
        r"\textbf{Variable (Units)} & \textbf{N} & \textbf{Mean} & \textbf{SD} & \textbf{Median} \\",
        r"\midrule",
    ]
    for lbl, ser, n_obs, _ in stats_rows:
        t2.append(
            f"{_tex_escape(lbl)} & {n_obs:,} & {float(ser.mean()):.3f} & {float(ser.std()):.3f} & {float(ser.median()):.3f} \\\\"
        )
    t2.extend([r"\bottomrule", r"\end{tabular}", r"\end{table*}"])
    (TAB_DIR / "tab2_variable_summary.tex").write_text("\n".join(t2), encoding="utf-8")

    # Table 3: H2 Panel Regressions Comparing Predetermined, Lagged Delivery, and Contemp Delivery
    h2 = emp["h2_panel_price_impact"]
    sebi = h2["sebi_predetermined_spec"]
    lag1 = h2["signed_deliv_lag1_spec"]
    cont = h2["signed_deliv_contemp_spec_endogeneity_flagged"]

    def _cell(spec: dict, key: str) -> str:
        c = spec["coefficients"].get(key)
        if not c:
            return "---"
        p = c["p_value"]
        se = c.get("se_cluster") or c.get("se_hc3")
        return f"{c['coef']:.4f}{_stars(p)} ({se:.4f})"

    t3 = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{H2 Panel Fixed-Effects Regressions of Daily Post-Listing Return on Exit-Pressure Proxies}",
        r"\label{tab:h2_regressions}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{5pt}",
        r"\begin{tabular}{lccc}",
        r"\toprule",
        r"\textbf{Regressor (Firm FE, Firm-Clustered SEs)} & \textbf{(1) SEBI Predetermined} & \textbf{(2) Lag-1 Signed Deliv.} & \textbf{(3) Contemp. Deliv. (Flagged)} \\",
        r"\midrule",
        f"$Q^{{\\text{{SEBI}}}}_{{i,t}}$ & {_cell(sebi, 'q_sebi_calibrated')} & --- & --- \\\\",
        f"$Q^{{\\text{{SEBI}}}}_{{i,t}} \\times \\text{{ILLIQ}}_{{i,t-1}}$ & {_cell(sebi, 'q_sebi_x_illiq_w')} & --- & --- \\\\",
        f"Signed Deliv. Shock ($t-1$) & --- & {_cell(lag1, 'q_signed_deliv_shock_lag1_w')} & --- \\\\",
        f"Signed Deliv. Shock ($t$, endog.) & --- & --- & {_cell(cont, 'q_signed_deliv_shock_w')} \\\\",
        f"Nifty 500 Return ($r_{{m,t}}$) & {_cell(sebi, 'mkt_return')} & {_cell(lag1, 'mkt_return')} & {_cell(cont, 'mkt_return')} \\\\",
        f"Sector Spread ($r_{{s,t}}-r_{{m,t}}$) & {_cell(sebi, 'sec_spread')} & {_cell(lag1, 'sec_spread')} & {_cell(cont, 'sec_spread')} \\\\",
        f"Lagged Amihud ILLIQ & {_cell(sebi, 'amihud_20d_lag_w')} & {_cell(lag1, 'amihud_20d_lag_w')} & {_cell(cont, 'amihud_20d_lag_w')} \\\\",
        f"Lagged H-L Range & {_cell(sebi, 'hl_range_lag_w')} & {_cell(lag1, 'hl_range_lag_w')} & {_cell(cont, 'hl_range_lag_w')} \\\\",
        r"\midrule",
        f"Observations / Firms & {sebi['n_obs']:,} / {sebi['n_firms']} & {lag1['n_obs']:,} / {lag1['n_firms']} & {cont['n_obs']:,} / {cont['n_firms']} \\\\",
        f"Adjusted $R^2$ & {sebi['r2_adj']:.4f} & {lag1['r2_adj']:.4f} & {cont['r2_adj']:.4f} \\\\",
        f"Durbin--Watson & {sebi['durbin_watson']:.3f} & {lag1['durbin_watson']:.3f} & {cont['durbin_watson']:.3f} \\\\",
        f"Max Substantive VIF & {max(sebi['vifs'].values()):.3f} & {max(lag1['vifs'].values()):.3f} & {max(cont['vifs'].values()):.3f} \\\\",
        r"\bottomrule",
        r"\multicolumn{4}{l}{\tiny Note: Standard errors clustered by firm in parentheses. $^{***}p<0.01$, $^{**}p<0.05$, $^{*}p<0.10$. Model (3) is flagged for return-sign simultaneity.} \\",
        r"\end{tabular}",
        r"\end{table*}",
    ]
    (TAB_DIR / "tab3_h1_h2_regressions.tex").write_text("\n".join(t3), encoding="utf-8")

    # Table 4: H1, H3, H4, H5 & Calendar-Time Results Summary
    h1 = emp["h1_disposition_and_bhar"]
    h3 = emp["h3_distributed_lag_reversal"]
    h4 = emp["h4_anchor_unlocks"]
    h5 = emp["h5_icdr_regime_comparison"]
    ctp = emp["calendar_time_portfolio_fama1998"]

    t4 = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Summary of H1, H3, H4, H5 and Calendar-Time Portfolio Empirical Tests}",
        r"\label{tab:hyp_tests}",
        r"\scriptsize",
        r"\begin{tabular}{llr}",
        r"\toprule",
        r"\textbf{Hypothesis / Test} & \textbf{Statistic / Contrast} & \textbf{Value} \\",
        r"\midrule",
        f"H1: W1 Abn. Turnover & High ($>$20\\%, $n$={h1['high_lg_count']}) vs Low ($n$={h1['low_lg_count']}) Med. & {h1['high_lg_median_w1_abn_to']:.2f}x vs {h1['low_lg_median_w1_abn_to']:.2f}x (p={h1['mannwhitney_w1_to_p']:.4f}) \\\\",
        f"H1: 90d BHAR & High vs Low Listing Gain Median & {h1['high_lg_median_bhar90']:+.2f}\\% vs {h1['low_lg_median_bhar90']:+.2f}\\% (p={h1['mannwhitney_bhar90_p']:.4f}) \\\\",
        f"H3: Contemp. Impact & $\\beta_0$ on $Q^{{\\text{{SEBI}}}}_{{i,t}}$ & {h3['contemporaneous_beta0']:.4f} (p={h3['coefficients']['q_sebi_calibrated']['p_value']:.4f}) \\\\",
        f"H3: Reversal Lags 1--5 & Cumulative $\\sum_{{k=1}}^5 \\beta_k$ / Net Impact & {h3['cumulative_reversal_lags1_5']:+.4f} / {h3['net_permanent_effect']:+.4f} \\\\",
        f"H4: T+30 vs Placebo AR & Mean AR Diff (p-value) & {h4['t30_window']['mean_ar_pct']:+.2f}\\% vs {h4['placebo_window']['mean_ar_pct']:+.2f}\\% (p={h4['t30_vs_placebo_ar_pvalue']:.4f}) \\\\",
        f"H4: T+30 vs Placebo TO & Mean Abnormal Turnover (p-value) & {h4['t30_window']['mean_abn_to']:.2f}x vs {h4['placebo_window']['mean_abn_to']:.2f}x (p={h4['t30_vs_placebo_to_pvalue']:.2e}) \\\\",
        f"H5: ICDR 6(1) vs 6(2) & Median 180d Ret / Max DD & {h5['reg_6_1']['median_bhar180_pct']:+.2f}\\% / {h5['reg_6_1']['median_max_dd_pct']:.2f}\\% vs {h5['reg_6_2']['median_bhar180_pct']:+.2f}\\% / {h5['reg_6_2']['median_max_dd_pct']:.2f}\\% \\\\",
        f"Fama (1998) EW / VW & Mean Monthly AR ($N$={ctp['n_months']} mo) & {ctp['ew_mean_monthly_ar_pct']:+.2f}\\% (t={ctp['ew_t_stat']:.2f}) / {ctp['vw_mean_monthly_ar_pct']:+.2f}\\% (t={ctp['vw_t_stat']:.2f}) \\\\",
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table*}",
    ]
    (TAB_DIR / "tab4_h3_h4_h5_results.tex").write_text("\n".join(t4), encoding="utf-8")

    # Table 5: Three-Layer Validation Table
    la = val["layer_a_return_prediction"]
    lb = val["layer_b_parameter_stability"]
    lc = val["layer_c_counterfactual_robustness"]
    t5 = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Three-Layer Model Validation Diagnostics (LOOCV, Cohort Stability, and Placebo)}",
        r"\label{tab:validation_layers}",
        r"\scriptsize",
        r"\begin{tabular}{llrr}",
        r"\toprule",
        r"\textbf{Layer} & \textbf{Metric / Specification} & \textbf{Baseline / Full} & \textbf{Structural / Subsample} \\",
        r"\midrule",
        f"Layer A (LOOCV) & Out-of-Sample MAE (bps, N={la['n_test_obs']:,}) & {la['baseline_mae_bps']:.2f} & {la['structural_mae_bps']:.2f} \\\\",
        f"Layer A (LOOCV) & Out-of-Sample RMSE (bps) & {la['baseline_rmse_bps']:.2f} & {la['structural_rmse_bps']:.2f} \\\\",
        f"Layer A (LOOCV) & Directional Accuracy (\\%) & {la['baseline_dir_acc_pct']:.2f}\\% & {la['structural_dir_acc_pct']:.2f}\\% \\\\",
        f"Layer B (Stability) & $\\lambda_0$ (Full vs Early/Late Cohort) & {lb['full_sample']['lambda_0']:.4f} & {lb['early_cohort']['lambda_0']:.4f} / {lb['late_cohort']['lambda_0']:.4f} \\\\",
        f"Layer B (Stability) & $\\lambda_{{\\text{{ILLIQ}}}}$ (Full vs Early/Late Cohort) & {lb['full_sample']['lambda_illiq']:.4f} & {lb['early_cohort']['lambda_illiq']:.4f} / {lb['late_cohort']['lambda_illiq']:.4f} \\\\",
        f"Layer C (Robustness) & $-50\\%$ vs $+50\\%$ Terminal Price Diff & {lc['reduced_50pct_terminal_diff_pct']:+.2f}\\% & {lc['increased_50pct_terminal_diff_pct']:+.2f}\\% \\\\",
        f"Layer C (Placebo) & Seasoned Window ($t\\ge 150$) Placebo Diff & \\multicolumn{{2}}{{r}}{{{lc['placebo_seasoned_window_diff_pct']:.2f}\\%}} \\\\",
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table*}",
    ]
    (TAB_DIR / "tab5_validation_three_layer.tex").write_text("\n".join(t5), encoding="utf-8")


def main() -> None:
    summary = pd.read_csv(PROCESSED_DATA_DIR / "company_summary.csv")
    panel = pd.read_csv(PROCESSED_DATA_DIR / "daily_research_panel.csv")
    panel["trade_date"] = pd.to_datetime(panel["trade_date"]).dt.date
    emp = json.loads((PROCESSED_DATA_DIR / "empirical_results.json").read_text(encoding="utf-8"))
    val = json.loads((PROCESSED_DATA_DIR / "validation_report.json").read_text(encoding="utf-8"))

    generate_figures(summary, panel, emp)
    generate_tables(summary, panel, emp, val)
    print("Generated 5 vector PDF figures and 5 verified booktabs LaTeX tables in research/paper/.")


if __name__ == "__main__":
    main()
