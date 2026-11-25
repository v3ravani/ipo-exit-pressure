"use client";

import { useEffect, useState } from "react";
import { fetchApi } from "@/lib/api";

interface MethodologyPayload {
  dataset_version: string;
  model_version: string;
  empirical_results: Record<string, unknown>;
  validation_report: {
    layer_a_return_prediction?: Record<string, string | number>;
    layer_b_parameter_stability?: Record<string, Record<string, number>>;
    layer_c_counterfactual_robustness?: Record<string, string | number>;
  };
}

export default function MethodologyPage() {
  const [data, setData] = useState<MethodologyPayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchApi<MethodologyPayload>("/api/methodology")
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <div className="border border-neg bg-surface p-5 text-sm text-neg">{error}</div>;
  if (!data) return <div className="h-96 animate-pulse border border-hairline bg-surface" />;

  const { validation_report: val, empirical_results: emp } = data;
  const h1 = (emp.h1_disposition_and_bhar || {}) as Record<string, number | null>;
  const h4 = (emp.h4_anchor_unlocks || {}) as Record<string, Record<string, number> | number | null>;
  const cal = (emp.calendar_time_portfolio_fama1998 || {}) as Record<string, number>;

  return (
    <div className="space-y-6">
      <section className="border border-hairline bg-surface p-6">
        <span className="bg-band px-2 py-0.5 font-mono text-[11px] font-medium text-teal">
          ECONOMETRIC &amp; MICROSTRUCTURE FRAMEWORK
        </span>
        <h1 className="mt-2 font-serif text-2xl font-semibold text-ink">Research Methodology &amp; Validation</h1>
        <p className="mt-2 text-sm leading-relaxed text-muted">
          Dataset {data.dataset_version} · Model {data.model_version}. All metrics are computed in exact NSE trading
          sessions from corporate-action-adjusted prices, strictly separating directly observed exchange records from
          SEBI-calibrated selling-pressure proxies.
        </p>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="border border-hairline bg-surface p-5">
          <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
            1. Core Equations &amp; Proxy Distinction
          </h2>
          <div className="mt-3 space-y-3 text-xs leading-relaxed text-ink">
            <p>
              <strong>Listing Gain vs. Secondary Returns:</strong> Issue-to-open listing gain is defined as{" "}
              <code className="bg-paper px-1">(Open_0 - Issue) / Issue</code>, separated from Day-0 open-to-close drift
              and secondary cumulative/buy-and-hold abnormal returns (<code className="bg-paper px-1">CAR</code>,{" "}
              <code className="bg-paper px-1">BHAR</code>) computed from session 0 close against Nifty 500 and matched
              NSE sectoral indices.
            </p>
            <p>
              <strong>Why Volume ≠ Retail Selling:</strong> Following Aggarwal (2003), total daily NSE volume and
              gross delivery quantity (<code className="bg-paper px-1">DELIV_QTY</code>) are two-sided market-clearing
              aggregates. Our primary predetermined proxy combines SEBI (2024) return-conditioned Week-1 retail/NII exit
              rates with SEBI (2026) T+30/T+90 anchor unlock tranches relative to tradable public float.
            </p>
            <div className="border border-hairline bg-paper p-3 font-mono text-[11px] leading-relaxed text-ink">
              rᵢ,ₜ = αᵢ + βₘ · rₘ,ₜ + βₛ · (rₛ,ₜ − rₘ,ₜ) − (λ₀ + λ₁ · ILLIQᵢ,ₜ₋₁) · Qᵢ,ₜ + θ · Qᵢ,ₜ₋₁ + εᵢ,ₜ
            </div>
            <p className="text-[11px] text-muted">
              Counterfactual trajectories modify active supply intensity Qᵢ,ₜ → Qᶜᶠᵢ,ₜ while holding firm fixed effects,
              market/sector realisations, and idiosyncratic innovations εᵢ,ₜ fixed, bounded by 90% Politis–Romano (1994)
              stationary block bootstrap confidence intervals.
            </p>
          </div>
        </section>

        <section className="border border-hairline bg-surface p-5">
          <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
            2. Empirical Highlights &amp; Calendar-Time Check
          </h2>
          <div className="mt-3 space-y-2 text-xs">
            <div className="flex justify-between border-b border-hairline py-1.5">
              <span className="text-muted">High Gain (&gt;20%) Median W1 Abnormal Turnover</span>
              <span className="font-mono font-medium tabular-nums">{Number(h1.high_lg_median_w1_abn_to ?? 0).toFixed(2)}x</span>
            </div>
            <div className="flex justify-between border-b border-hairline py-1.5">
              <span className="text-muted">Low/Flat (&le;20%) Median W1 Abnormal Turnover</span>
              <span className="font-mono font-medium tabular-nums">{Number(h1.low_lg_median_w1_abn_to ?? 0).toFixed(2)}x</span>
            </div>
            <div className="flex justify-between border-b border-hairline py-1.5">
              <span className="text-muted">Mann-Whitney W1 Turnover p-value</span>
              <span className="font-mono font-medium tabular-nums">{h1.mannwhitney_w1_to_p !== null && h1.mannwhitney_w1_to_p !== undefined ? Number(h1.mannwhitney_w1_to_p).toFixed(4) : "—"}</span>
            </div>
            <div className="flex justify-between border-b border-hairline py-1.5">
              <span className="text-muted">T+30 Unlock Window Mean AR / Abn. Turnover</span>
              <span className="font-mono font-medium tabular-nums">
                {((h4.t30_window as Record<string, number>)?.mean_ar_pct ?? 0).toFixed(2)}% /{" "}
                {((h4.t30_window as Record<string, number>)?.mean_abn_to ?? 0).toFixed(2)}x
              </span>
            </div>
            <div className="flex justify-between border-b border-hairline py-1.5">
              <span className="text-muted">Calendar-Time EW Monthly AR (t-stat)</span>
              <span className="font-mono font-medium tabular-nums">
                {(cal.ew_mean_monthly_ar_pct ?? 0).toFixed(2)}% (t = {(cal.ew_t_stat ?? 0).toFixed(2)})
              </span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-muted">Calendar-Time VW Monthly AR (t-stat)</span>
              <span className="font-mono font-medium tabular-nums">
                {(cal.vw_mean_monthly_ar_pct ?? 0).toFixed(2)}% (t = {(cal.vw_t_stat ?? 0).toFixed(2)})
              </span>
            </div>
          </div>
        </section>
      </div>

      {/* 3-Layer Validation */}
      <section className="border border-hairline bg-surface p-5">
        <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
          3. Three-Layer Model Validation Report
        </h2>
        <div className="mt-4 grid gap-4 md:grid-cols-3 text-xs">
          <div className="border border-hairline bg-paper p-3.5">
            <div className="font-mono text-[11px] font-semibold text-teal">LAYER A — OUT-OF-SAMPLE PREDICTION</div>
            <p className="mt-1 text-muted">{String(val.layer_a_return_prediction?.cv_scheme ?? "")}</p>
            <div className="mt-2 space-y-1 font-mono tabular-nums">
              <div>Baseline RMSE: {val.layer_a_return_prediction?.baseline_rmse_bps} bps</div>
              <div>Structural RMSE: {val.layer_a_return_prediction?.structural_rmse_bps} bps</div>
              <div>Baseline Dir Acc: {val.layer_a_return_prediction?.baseline_dir_acc_pct}%</div>
              <div>Structural Dir Acc: {val.layer_a_return_prediction?.structural_dir_acc_pct}%</div>
            </div>
          </div>

          <div className="border border-hairline bg-paper p-3.5">
            <div className="font-mono text-[11px] font-semibold text-teal">LAYER B — COHORT PARAMETER STABILITY</div>
            <p className="mt-1 text-muted">Early vs. late listing cohorts (chronological split).</p>
            <div className="mt-2 space-y-1 font-mono tabular-nums">
              <div>Full lambda_0: {val.layer_b_parameter_stability?.full_sample?.lambda_0?.toFixed(4)}</div>
              <div>Early lambda_0: {val.layer_b_parameter_stability?.early_cohort?.lambda_0?.toFixed(4)}</div>
              <div>Late lambda_0: {val.layer_b_parameter_stability?.late_cohort?.lambda_0?.toFixed(4)}</div>
              <div>Full theta_rev: {val.layer_b_parameter_stability?.full_sample?.theta_reversal?.toFixed(4)}</div>
            </div>
          </div>

          <div className="border border-hairline bg-paper p-3.5">
            <div className="font-mono text-[11px] font-semibold text-teal">LAYER C — ROBUSTNESS &amp; PLACEBO</div>
            <p className="mt-1 text-muted">{String(val.layer_c_counterfactual_robustness?.causal_disclaimer ?? "")}</p>
            <div className="mt-2 space-y-1 font-mono tabular-nums">
              <div>-50% Pressure Diff: {val.layer_c_counterfactual_robustness?.reduced_50pct_terminal_diff_pct}%</div>
              <div>+50% Pressure Diff: {val.layer_c_counterfactual_robustness?.increased_50pct_terminal_diff_pct}%</div>
              <div>Seasoned Placebo Diff: {val.layer_c_counterfactual_robustness?.placebo_seasoned_window_diff_pct}%</div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
