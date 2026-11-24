"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartFrame } from "@/components/ChartFrame";
import { fetchApi, formatPct } from "@/lib/api";
import type { OverviewResponse } from "@/lib/types";

export default function OverviewPage() {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchApi<OverviewResponse>("/api/overview")
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="border border-neg bg-surface p-6 text-sm text-neg">
        Unable to load research overview: {error}
      </div>
    );
  }

  if (!data) {
    return (
      <div className="space-y-4">
        <div className="h-24 animate-pulse border border-hairline bg-surface" />
        <div className="grid gap-4 md:grid-cols-2">
          <div className="h-72 animate-pulse border border-hairline bg-surface" />
          <div className="h-72 animate-pulse border border-hairline bg-surface" />
        </div>
      </div>
    );
  }

  const { kpis } = data;

  return (
    <div className="space-y-6">
      {/* Header Band */}
      <section className="border border-hairline bg-surface p-5 sm:p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div className="max-w-3xl">
            <div className="inline-block bg-band px-2.5 py-0.5 font-mono text-[11px] font-medium uppercase tracking-wider text-teal">
              Empirical Indian Mainboard IPO Study
            </div>
            <h1 className="mt-2 font-serif text-2xl font-semibold tracking-tight text-ink sm:text-3xl">
              Beyond Listing-Day Gains: Retail IPO Selling Behaviour &amp; Aftermarket Performance
            </h1>
            <p className="mt-2 text-sm leading-relaxed text-muted">
              An evidence-based empirical investigation combining NSE daily equity and deliverable-position archives,
              SEBI DEPA regulatory exit benchmarks (2024, 2026), and a pooled liquidity-interacted counterfactual
              valuation framework across {kpis.featured_companies} stratified mainboard listings screened from{" "}
              {kpis.universe_screened} eligible issues.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              href="/simulation-lab"
              className="border border-teal bg-teal px-4 py-2 text-sm font-medium text-surface hover:bg-accent"
            >
              Open Simulation Lab
            </Link>
            <Link
              href="/universe"
              className="border border-hairline bg-paper px-4 py-2 text-sm font-medium text-ink hover:border-teal"
            >
              Explore IPO Universe
            </Link>
          </div>
        </div>

        {/* KPI Strip */}
        <div className="mt-6 grid grid-cols-2 gap-3 border-t border-hairline pt-5 sm:grid-cols-4 lg:grid-cols-8">
          <KpiCell label="Eligible Universe" value={`${kpis.universe_screened}`} sub="Mainboard IPOs" />
          <KpiCell label="Featured Sample" value={`${kpis.featured_companies}`} sub="Stratified cohort" />
          <KpiCell label="Median Listing Gain" value={formatPct(kpis.median_listing_gain_pct)} tone={kpis.median_listing_gain_pct >= 0 ? "pos" : "neg"} sub={`Mean ${formatPct(kpis.mean_listing_gain_pct)}`} />
          <KpiCell label="Median 30d BHAR" value={formatPct(kpis.median_bhar_30_pct)} tone={kpis.median_bhar_30_pct >= 0 ? "pos" : "neg"} sub="vs Nifty 500" />
          <KpiCell label="Median 90d BHAR" value={formatPct(kpis.median_bhar_90_pct)} tone={kpis.median_bhar_90_pct >= 0 ? "pos" : "neg"} sub="vs Nifty 500" />
          <KpiCell label="90d Outperformers" value={`${kpis.positive_aftermarket_90d}`} tone="pos" sub="Positive BHAR" />
          <KpiCell label="90d Underperformers" value={`${kpis.negative_aftermarket_90d}`} tone="neg" sub="Negative BHAR" />
          <KpiCell label="Data Completeness" value={`${kpis.dataset_completeness_pct.toFixed(1)}%`} sub={kpis.observation_period} />
        </div>
      </section>

      {/* Charts 1 & 2 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartFrame
          figureNumber="Chart 1"
          title="Distribution of Issue-to-Open Listing Gains"
          subtitle="Stratified sample spans strong listing pops, moderate gains, flat opens, and listing discounts."
          units="% Return"
          period={kpis.observation_period}
          sourceNote="NSE sec_bhavdata_full Day-0 open vs. verified issue price."
          methodNote="Listing Gain = (Open_0 - Issue Price) / Issue Price; distinct from Open-to-Close intraday drift."
        >
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.listing_distribution} margin={{ top: 10, right: 12, left: 0, bottom: 38 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                <XAxis dataKey="symbol" angle={-40} textAnchor="end" interval={0} tick={{ fontSize: 10, fill: "#747B75" }} />
                <YAxis tick={{ fontSize: 11, fill: "#747B75" }} unit="%" />
                <Tooltip
                  formatter={(v: number) => [`${v > 0 ? "+" : ""}${v.toFixed(2)}%`, "Listing Gain"]}
                  contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }}
                />
                <ReferenceLine y={0} stroke="#292D2C" strokeWidth={1} />
                <Bar dataKey="listing_gain_pct" name="Listing Gain (%)">
                  {data.listing_distribution.map((entry) => (
                    <Cell key={entry.symbol} fill={entry.listing_gain_pct >= 0 ? "#28734F" : "#B34A45"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartFrame>

        <ChartFrame
          figureNumber="Chart 2 & 5"
          title="Aftermarket Cumulative Return vs. Nifty 500 Benchmark"
          subtitle="Median and equal-weighted mean post-listing cumulative returns from Day-0 close (Sessions 0–180)."
          units="% Cumulative"
          period="Sessions 0–180"
          sourceNote="NSE sec_bhavdata_full (corporate-action adjusted) & NSE ind_close_all (Nifty 500)."
          methodNote="Secondary-investor baseline starts at 0% at Day-0 close; BHAR divergence highlights skewness between mean and median."
        >
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.cumulative_trajectories} margin={{ top: 4, right: 16, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                <XAxis dataKey="session_idx" tick={{ fontSize: 11, fill: "#747B75" }} label={{ value: "Trading Sessions Post-Listing", position: "insideBottom", offset: -10, fontSize: 11, fill: "#747B75" }} />
                <YAxis tick={{ fontSize: 11, fill: "#747B75" }} unit="%" />
                <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
                <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine y={0} stroke="#747B75" strokeDasharray="2 2" />
                <Line type="monotone" dataKey="median_stock_idx" name="Median IPO Return (%)" stroke="#145C59" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="mean_stock_idx" name="Mean IPO Return (%)" stroke="#315B48" strokeWidth={1.8} strokeDasharray="5 3" dot={false} />
                <Line type="monotone" dataKey="median_mkt_idx" name="Matched Nifty 500 (%)" stroke="#747B75" strokeWidth={1.6} strokeDasharray="2 2" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </ChartFrame>
      </div>

      {/* Charts 3 & 4 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartFrame
          figureNumber="Chart 3"
          title="Sector Comparison: Median 30d and 90d Market-Adjusted BHAR"
          subtitle="Buy-and-hold abnormal return relative to Nifty 500 grouped by primary issuer sector."
          units="% BHAR"
          period="Sessions 30 & 90"
          sourceNote="NSE Daily Prices & Nifty 500 Benchmark."
          methodNote="Small sector cell counts (n=1 to n=5) reflect sample stratification; interpret as descriptive cohort patterns."
        >
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.sector_comparison} margin={{ top: 4, right: 12, left: 0, bottom: 12 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                <XAxis dataKey="sector" angle={-28} textAnchor="end" interval={0} height={68} tick={{ fontSize: 10, fill: "#747B75" }} />
                <YAxis tick={{ fontSize: 11, fill: "#747B75" }} unit="%" />
                <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
                <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine y={0} stroke="#292D2C" />
                <Bar dataKey="median_bhar30_pct" name="Median 30d BHAR (%)" fill="#145C59" />
                <Bar dataKey="median_bhar90_pct" name="Median 90d BHAR (%)" fill="#315B48" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartFrame>

        <ChartFrame
          figureNumber="Chart 4"
          title="Listing-Day Gain vs. 90-Session Abnormal Return (BHAR)"
          subtitle="Testing whether larger initial listing pops associate with stronger post-listing mean reversion."
          units="% Return vs % BHAR"
          period="Session 0 vs Session 90"
          sourceNote="NSE Day-0 Bhavcopy & 90-Session Post-Listing Series."
          methodNote="Horizontal zero line separates 90d market outperformers from underperformers."
        >
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 10, right: 16, left: 0, bottom: 22 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                <XAxis type="number" dataKey="listing_gain_pct" name="Listing Gain" unit="%" tick={{ fontSize: 11, fill: "#747B75" }} label={{ value: "Issue-to-Open Listing Gain (%)", position: "insideBottom", offset: -10, fontSize: 11, fill: "#747B75" }} />
                <YAxis type="number" dataKey="bhar_90_mkt_pct" name="90d BHAR" unit="%" tick={{ fontSize: 11, fill: "#747B75" }} />
                <Tooltip
                  cursor={{ strokeDasharray: "3 3" }}
                  formatter={(v: number, name: string) => [`${v > 0 ? "+" : ""}${v.toFixed(2)}%`, name]}
                  labelFormatter={(_, payload) => payload?.[0]?.payload?.symbol || ""}
                  contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }}
                />
                <ReferenceLine y={0} stroke="#747B75" strokeDasharray="3 3" />
                <ReferenceLine x={0} stroke="#747B75" strokeDasharray="3 3" />
                <Scatter name="Featured IPOs" data={data.listing_vs_aftermarket} fill="#145C59" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </ChartFrame>
      </div>

      {/* Chart 6: Selling Pressure Proxy & Abnormal Turnover */}
      <ChartFrame
        figureNumber="Chart 6"
        title="Estimated Selling-Pressure Intensity (SEBI-Calibrated) & Observed Abnormal Turnover"
        subtitle="Comparing predetermined Week-1 / T+30 / T+90 supply pressure estimates (% of tradable float) against observed median abnormal turnover."
        units="% Float / Ratio (x)"
        period="Sessions 0–95"
        sourceNote="Estimated from SEBI (2024, 2026) exit benchmarks + Observed NSE volume relative to steady-state float turnover."
        methodNote="Q_SEBI is an explicitly labelled proxy for expected allottee supply, NOT observed company-specific retail net selling."
      >
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={data.pressure_profile} margin={{ top: 4, right: 18, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
              <XAxis dataKey="session_idx" tick={{ fontSize: 11, fill: "#747B75" }} label={{ value: "Sessions Post-Listing (W1: 0–4 · ~T+30: 21 · ~T+90: 63)", position: "insideBottom", offset: -10, fontSize: 10, fill: "#747B75" }} />
              <YAxis yAxisId="left" tick={{ fontSize: 11, fill: "#145C59" }} unit="%" />
              <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11, fill: "#B34A45" }} unit="x" />
              <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
              <Legend verticalAlign="top" height={40} wrapperStyle={{ fontSize: 11 }} />
              <Bar yAxisId="left" dataKey="mean_q_sebi" name="Est. SEBI-Calibrated Pressure (% Float)" fill="#145C59" opacity={0.8} />
              <Line yAxisId="right" type="monotone" dataKey="median_abn_to" name="Observed Median Abnormal Turnover (x)" stroke="#B34A45" strokeWidth={2} dot={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </ChartFrame>
    </div>
  );
}

function KpiCell({
  label,
  value,
  sub,
  tone = "neutral",
}: {
  label: string;
  value: string;
  sub: string;
  tone?: "neutral" | "pos" | "neg";
}) {
  const color = tone === "pos" ? "text-pos" : tone === "neg" ? "text-neg" : "text-ink";
  return (
    <div className="border border-hairline bg-paper px-3 py-2.5">
      <div className="text-[11px] font-medium uppercase tracking-wide text-muted">{label}</div>
      <div className={`mt-1 font-mono text-lg font-semibold tabular-nums ${color}`}>{value}</div>
      <div className="mt-0.5 text-[11px] leading-tight text-muted">{sub}</div>
    </div>
  );
}
