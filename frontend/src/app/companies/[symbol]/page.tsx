"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartFrame } from "@/components/ChartFrame";
import { CompanyLogo } from "@/components/CompanyLogo";
import { fetchApi, formatInr, formatPct } from "@/lib/api";
import type { DailySeriesRow, SimulationResponse } from "@/lib/types";

interface CompanyDetailPayload {
  header: {
    isin: string;
    symbol: string;
    legal_name: string;
    display_name: string;
    sector: string;
    industry: string;
    sector_index_name: string;
    exchange: string;
    listing_date: string;
    issue_price: number;
    logo_url: string | null;
    website_url: string | null;
  };
  overview: {
    business_description: string | null;
    inclusion_reason: string;
    icdr_regulation: string;
    regime_post_apr2022: boolean;
  };
  ipo_info: {
    ipo_open_date: string | null;
    ipo_close_date: string | null;
    allotment_date: string | null;
    price_band_low: number | null;
    price_band_high: number | null;
    issue_price: number;
    face_value: number | null;
    lot_size: number | null;
    issue_size_cr: number;
    fresh_issue_cr: number;
    ofs_issue_cr: number;
    total_issue_shares: number | null;
    post_issue_shares: number | null;
    allocation: {
      anchor_pct: number | null;
      qib_ex_anchor_pct: number | null;
      nii_pct: number | null;
      retail_pct: number | null;
      source_note: string | null;
    };
    subscription: {
      qib_x: number | null;
      nii_x: number | null;
      retail_x: number | null;
      employee_x: number | null;
      total_x: number | null;
    };
  };
  summary_metrics: Record<string, number | string | null>;
  daily_series: DailySeriesRow[];
  financial_statements: Array<Record<string, string | number | null>>;
  corporate_actions: Array<{
    ex_date: string;
    action_type: string;
    ratio_or_amount: number;
    description: string;
  }>;
  counterfactual_preview: {
    horizon_sessions: number;
    model_version: string;
    spec_name: string;
    reduced_50pct: SimulationResponse;
    increased_50pct: SimulationResponse;
  };
  diagnostics: {
    quality_report: {
      expected_sessions: number | null;
      observed_sessions: number | null;
      completeness_pct: number | null;
      ohlc_violations: number | null;
      missing_delivery_days: number | null;
      warnings: string[];
    };
    model_params: Record<string, number>;
  };
  sources: Array<{ label: string; url: string | null }>;
}

type ChartMode = "price" | "return" | "indexed" | "volume" | "deliv_qty" | "deliv_pct";
type SessionWindow = "all" | "w1" | "30d" | "90d" | "180d" | "252d";

export default function CompanyResearchPage({ params }: { params: Promise<{ symbol: string }> }) {
  const { symbol } = use(params);
  const [data, setData] = useState<CompanyDetailPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<ChartMode>("indexed");
  const [sessionWindow, setSessionWindow] = useState<SessionWindow>("all");

  useEffect(() => {
    fetchApi<CompanyDetailPayload>(`/api/companies/${encodeURIComponent(symbol)}`)
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, [symbol]);

  if (error) return <div className="border border-neg bg-surface p-6 text-sm text-neg">{error}</div>;
  if (!data) return <div className="h-96 animate-pulse border border-hairline bg-surface" />;

  const { header, overview, ipo_info, summary_metrics: sm, daily_series, counterfactual_preview, diagnostics } = data;

  const maxSessionLimit: Record<SessionWindow, number> = {
    all: Number.MAX_SAFE_INTEGER,
    w1: 5,
    "30d": 30,
    "90d": 90,
    "180d": 180,
    "252d": 252,
  };
  const filteredSeries = daily_series.filter((r) => r.session_idx <= maxSessionLimit[sessionWindow]);

  // Merge counterfactual preview series for Section F chart
  const cfChartData = counterfactual_preview.reduced_50pct.series.map((pt, i) => ({
    session_idx: pt.session_idx,
    trade_date: pt.trade_date,
    observed: pt.observed_price,
    reduced_50: pt.counterfactual_price,
    increased_50: counterfactual_preview.increased_50pct.series[i]?.counterfactual_price ?? pt.observed_price,
    ci_band: [pt.ci_low_90, pt.ci_high_90],
  }));

  const modeLabels: Record<ChartMode, string> = {
    price: "Adjusted Close (₹)",
    return: "Daily Return (%)",
    indexed: "Indexed (100 = Day 0 Close)",
    volume: "Traded Shares",
    deliv_qty: "Delivery Shares",
    deliv_pct: "Delivery %",
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <section className="border border-hairline bg-surface p-5">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-4">
            <CompanyLogo symbol={header.symbol} displayName={header.display_name} logoUrl={header.logo_url} size="lg" />
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="font-serif text-2xl font-semibold text-ink">{header.display_name}</h1>
                <span className="border border-hairline bg-band px-2 py-0.5 font-mono text-xs font-medium text-teal">
                  {header.symbol}
                </span>
              </div>
              <p className="mt-1 text-xs text-muted">
                {header.legal_name} · {header.sector} ({header.industry}) · ISIN{" "}
                <span className="font-mono text-ink">{header.isin}</span>
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              href={`/simulation-lab?symbol=${header.symbol}`}
              className="border border-teal bg-teal px-3.5 py-2 text-xs font-medium text-surface hover:bg-accent"
            >
              Simulate in Lab
            </Link>
            <Link href="/universe" className="border border-hairline bg-paper px-3.5 py-2 text-xs text-ink">
              All IPOs
            </Link>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 border-t border-hairline pt-4 sm:grid-cols-3 lg:grid-cols-6">
          <StatBox label="Listing Date" value={header.listing_date} />
          <StatBox label="Issue Price" value={formatInr(header.issue_price, 2)} />
          <StatBox label="Listing Gain (Open)" value={formatPct(sm.listing_gain_pct as number)} tone={(sm.listing_gain_pct as number) >= 0 ? "pos" : "neg"} />
          <StatBox label="90d BHAR vs Nifty500" value={formatPct(sm.bhar_90_mkt_pct as number)} tone={(sm.bhar_90_mkt_pct as number) >= 0 ? "pos" : "neg"} />
          <StatBox label="Max Drawdown" value={formatPct(sm.max_drawdown_pct as number)} tone="neg" />
          <StatBox label="Sessions Observed" value={`${diagnostics.quality_report.observed_sessions} (${diagnostics.quality_report.completeness_pct}%)`} />
        </div>
      </section>

      {/* Sections A & B */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="border border-hairline bg-surface p-5">
          <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
            Section A — Company Overview &amp; Selection Rationale
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-ink">
            {overview.business_description || "Official business profile retrieved from exchange/offer filings."}
          </p>
          <div className="mt-4 border border-hairline bg-paper p-3 text-xs text-muted">
            <span className="font-medium text-ink">Stratified Inclusion Basis:</span> {overview.inclusion_reason}
          </div>
          <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted">
            <span>ICDR Route: <strong className="text-ink">Reg {overview.icdr_regulation}</strong></span>
            <span>Sector Benchmark: <strong className="text-ink">{header.sector_index_name}</strong></span>
            <span>Post-Apr 2022 Regime: <strong className="text-ink">{overview.regime_post_apr2022 ? "Yes" : "No"}</strong></span>
          </div>
        </section>

        <section className="border border-hairline bg-surface p-5">
          <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
            Section B — Issue Structure, Category Allocation &amp; Subscription
          </h2>
          <div className="mt-3 grid grid-cols-1 gap-x-4 gap-y-2 text-xs sm:grid-cols-2">
            <RowKV k="Total Issue Size" v={`₹${ipo_info.issue_size_cr.toLocaleString("en-IN")} Cr`} />
            <RowKV
              k="Fresh / OFS Split"
              v={`₹${ipo_info.fresh_issue_cr.toLocaleString("en-IN", { maximumFractionDigits: 2 })} / ₹${ipo_info.ofs_issue_cr.toLocaleString("en-IN", { maximumFractionDigits: 2 })} Cr`}
            />
            <RowKV k="Price Band" v={ipo_info.price_band_low ? `₹${ipo_info.price_band_low}–₹${ipo_info.price_band_high}` : "—"} />
            <RowKV k="Lot Size" v={ipo_info.lot_size ? `${ipo_info.lot_size} shares` : "—"} />
            <RowKV k="QIB Subscription" v={ipo_info.subscription.qib_x ? `${ipo_info.subscription.qib_x.toFixed(2)}x` : "—"} />
            <RowKV k="NII Subscription" v={ipo_info.subscription.nii_x ? `${ipo_info.subscription.nii_x.toFixed(2)}x` : "—"} />
            <RowKV k="Retail Subscription" v={ipo_info.subscription.retail_x ? `${ipo_info.subscription.retail_x.toFixed(2)}x` : "—"} />
            <RowKV k="Total Subscription" v={ipo_info.subscription.total_x ? `${ipo_info.subscription.total_x.toFixed(2)}x` : "—"} />
          </div>
          <div className="mt-3 border-t border-hairline pt-2.5 text-[11px] text-muted">
            Quota Split: Anchor {ipo_info.allocation.anchor_pct}% · QIB ex-Anchor {ipo_info.allocation.qib_ex_anchor_pct}% · NII{" "}
            {ipo_info.allocation.nii_pct}% · Retail {ipo_info.allocation.retail_pct}% ({ipo_info.allocation.source_note})
          </div>
        </section>
      </div>

      {/* Section C: Interactive Historical Price & Delivery Chart */}
      <ChartFrame
        figureNumber="Section C"
        title={`Historical Performance & Delivery Activity — ${header.symbol}`}
        subtitle="Switch between corporate-action-adjusted prices, daily returns, indexed benchmark comparisons, and NSE deliverable positions."
        units={modeLabels[mode]}
        period={`${filteredSeries[0]?.trade_date} to ${filteredSeries[filteredSeries.length - 1]?.trade_date}`}
        sourceNote="NSE sec_bhavdata_full & ind_close_all; splits/bonuses verified via Yahoo Finance events."
        rightSlot={
          <div className="flex flex-col items-start gap-1.5 sm:items-end">
            <div className="flex flex-wrap gap-1">
              {(Object.keys(modeLabels) as ChartMode[]).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMode(m)}
                  className={`border px-2 py-0.5 text-[11px] ${
                    mode === m ? "border-teal bg-teal text-surface" : "border-hairline bg-paper text-ink"
                  }`}
                >
                  {m === "price"
                    ? "Price"
                    : m === "return"
                    ? "% Return"
                    : m === "indexed"
                    ? "Indexed vs Bench"
                    : m === "volume"
                    ? "Volume"
                    : m === "deliv_qty"
                    ? "Delivery Qty"
                    : "Delivery %"}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-1">
              <span className="mr-1 font-mono text-[10px] uppercase text-muted">Window:</span>
              {(["all", "w1", "30d", "90d", "180d", "252d"] as SessionWindow[]).map((w) => (
                <button
                  key={w}
                  type="button"
                  onClick={() => setSessionWindow(w)}
                  className={`border px-1.5 py-0.5 font-mono text-[10px] uppercase ${
                    sessionWindow === w ? "border-teal bg-band font-medium text-teal" : "border-hairline bg-paper text-muted hover:text-ink"
                  }`}
                >
                  {w === "all" ? "All" : w}
                </button>
              ))}
            </div>
          </div>
        }
      >
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            {mode === "indexed" ? (
              <LineChart data={filteredSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                <XAxis dataKey="session_idx" tick={{ fontSize: 11, fill: "#747B75" }} />
                <YAxis tick={{ fontSize: 11, fill: "#747B75" }} />
                <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
                <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine y={100} stroke="#747B75" strokeDasharray="2 2" />
                <Line type="monotone" dataKey="stock_idx_100" name={`${header.symbol} (Adj)`} stroke="#145C59" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="mkt_idx_100" name="Nifty 500" stroke="#747B75" strokeDasharray="4 3" strokeWidth={1.6} dot={false} />
                <Line type="monotone" dataKey="sector_idx_100" name={header.sector_index_name} stroke="#315B48" strokeDasharray="2 2" strokeWidth={1.6} dot={false} />
              </LineChart>
            ) : mode === "price" ? (
              <LineChart data={filteredSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                <XAxis dataKey="trade_date" tick={{ fontSize: 10, fill: "#747B75" }} minTickGap={40} />
                <YAxis tick={{ fontSize: 11, fill: "#747B75" }} />
                <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
                <Line type="monotone" dataKey="close_adj" name="Adjusted Close (₹)" stroke="#145C59" strokeWidth={2} dot={false} />
              </LineChart>
            ) : mode === "return" || mode === "deliv_pct" ? (
              <BarChart data={filteredSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                <XAxis dataKey="session_idx" tick={{ fontSize: 11, fill: "#747B75" }} />
                <YAxis tick={{ fontSize: 11, fill: "#747B75" }} unit="%" />
                <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
                <Bar
                  dataKey={mode === "return" ? "daily_return_pct" : "delivery_pct"}
                  name={mode === "return" ? "Daily Return (%)" : "Delivery %"}
                  fill="#145C59"
                />
              </BarChart>
            ) : (
              <BarChart data={filteredSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                <XAxis dataKey="session_idx" tick={{ fontSize: 11, fill: "#747B75" }} />
                <YAxis tick={{ fontSize: 11, fill: "#747B75" }} />
                <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
                <Bar
                  dataKey={mode === "volume" ? "traded_qty" : "delivery_qty"}
                  name={mode === "volume" ? "Traded Volume" : "Delivery Quantity"}
                  fill="#315B48"
                />
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      </ChartFrame>

      {/* Sections D & E */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="border border-hairline bg-surface p-5">
          <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
            Section D — Aftermarket Returns &amp; Liquidity Profile
          </h2>
          <div className="mt-3 grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
            <RowKV k="Listing Open-to-Close" v={formatPct(sm.listing_open_to_close_pct as number)} />
            <RowKV k="Listing Issue-to-Close" v={formatPct(sm.listing_issue_to_close_pct as number)} />
            <RowKV k="5-Session Return" v={formatPct(sm.ret_5_pct as number)} />
            <RowKV k="30-Session Return" v={formatPct(sm.ret_30_pct as number)} />
            <RowKV k="90-Session Return" v={formatPct(sm.ret_90_pct as number)} />
            <RowKV k="180-Session Return" v={formatPct(sm.ret_180_pct as number)} />
            <RowKV k="252-Session Return" v={formatPct(sm.ret_252_pct as number)} />
            <RowKV k="Median Amihud ILLIQ" v={`${sm.median_amihud_illiq} %/₹Cr`} />
          </div>
        </section>

        <section className="border border-hairline bg-surface p-5">
          <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
            Section E — Selling-Pressure Analysis (Observed vs. Estimated)
          </h2>
          <div className="mt-3 space-y-2.5 text-xs">
            <div className="border border-hairline bg-paper p-3">
              <div className="font-medium text-ink">Directly Observed Exchange Inputs</div>
              <div className="mt-1 grid grid-cols-2 gap-2 text-muted">
                <span>Week-1 Abnormal Turnover: <strong className="font-mono text-ink">{sm.w1_abnormal_turnover}x</strong></span>
                <span>Week-1 Avg Delivery %: <strong className="font-mono text-ink">{sm.w1_avg_delivery_pct ?? "—"}%</strong></span>
              </div>
            </div>
            <div className="border border-hairline bg-band p-3">
              <div className="font-medium text-teal">Estimated Proxy Construction (Not Direct Retail Sells)</div>
              <p className="mt-1 leading-relaxed text-ink">
                Because company-level CDSL/NSDL PAN holdings are non-public, daily selling-pressure intensity combines
                (1) SEBI (2024) return-conditioned retail/NII Week-1 exit propensity with (2) SEBI (2026) T+30/T+90
                anchor unlock schedules, cross-checked against signed abnormal NSE delivery shocks.
              </p>
            </div>
          </div>
        </section>
      </div>

      {/* Section F: Counterfactual Preview */}
      <ChartFrame
        figureNumber="Section F"
        title={`Counterfactual Price Trajectory Preview (${counterfactual_preview.horizon_sessions} Sessions)`}
        subtitle="Comparing observed adjusted closing price against reduced (-50%) and increased (+50%) estimated exit-pressure scenarios with 90% stationary-bootstrap band."
        units="INR (₹)"
        period={`Sessions 0–${counterfactual_preview.horizon_sessions}`}
        sourceNote={`Model ${counterfactual_preview.model_version} (${counterfactual_preview.spec_name}).`}
        methodNote="Hypothetical counterfactual curves are conditional model simulations, not observed historical prices."
      >
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={cfChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
              <XAxis dataKey="session_idx" tick={{ fontSize: 11, fill: "#747B75" }} />
              <YAxis tick={{ fontSize: 11, fill: "#747B75" }} domain={["auto", "auto"]} />
              <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
              <Legend verticalAlign="top" height={42} wrapperStyle={{ fontSize: 11 }} />
              <Area type="monotone" dataKey="ci_band" name="90% Bootstrap Band (-50%)" fill="#DCE5E1" stroke="#9EA7A2" strokeWidth={0.5} />
              <Line type="monotone" dataKey="observed" name="Observed Historical (₹)" stroke="#292D2C" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="reduced_50" name="Reduced Pressure (-50%)" stroke="#28734F" strokeDasharray="5 3" strokeWidth={1.8} dot={false} />
              <Line type="monotone" dataKey="increased_50" name="Increased Pressure (+50%)" stroke="#B34A45" strokeDasharray="2 2" strokeWidth={1.8} dot={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </ChartFrame>

      {/* Sections G & H */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="border border-hairline bg-surface p-5">
          <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
            Section G — Diagnostics &amp; Data Quality Checks
          </h2>
          <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
            <RowKV k="Expected / Observed Sessions" v={`${diagnostics.quality_report.observed_sessions} / ${diagnostics.quality_report.expected_sessions}`} />
            <RowKV k="OHLC Violations" v={String(diagnostics.quality_report.ohlc_violations ?? 0)} />
            <RowKV k="Missing Delivery Days" v={String(diagnostics.quality_report.missing_delivery_days ?? 0)} />
            <RowKV k="Corporate Actions Logged" v={String(data.corporate_actions.length)} />
          </div>
          {diagnostics.quality_report.warnings.length > 0 && (
            <ul className="mt-3 list-disc space-y-1 pl-4 text-[11px] text-muted">
              {diagnostics.quality_report.warnings.map((w, i) => <li key={i}>{w}</li>)}
            </ul>
          )}
        </section>

        <section className="border border-hairline bg-surface p-5">
          <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">
            Section H — Verified Primary Sources
          </h2>
          <ul className="mt-3 space-y-2 text-xs">
            {data.sources.map((s, i) => (
              <li key={i} className="flex items-center justify-between border-b border-hairline pb-1.5 last:border-b-0">
                <span className="text-ink">{s.label}</span>
                {s.url ? (
                  <a href={s.url} target="_blank" rel="noreferrer" className="shrink-0 whitespace-nowrap font-mono text-[11px] text-teal underline">
                    Source Link
                  </a>
                ) : (
                  <span className="text-muted">Archive</span>
                )}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}

function StatBox({ label, value, tone = "neutral" }: { label: string; value: string; tone?: "neutral" | "pos" | "neg" }) {
  const c = tone === "pos" ? "text-pos" : tone === "neg" ? "text-neg" : "text-ink";
  return (
    <div className="border border-hairline bg-paper px-3 py-2">
      <div className="text-[11px] text-muted">{label}</div>
      <div className={`mt-0.5 font-mono text-sm font-semibold tabular-nums ${c}`}>{value}</div>
    </div>
  );
}

function RowKV({ k, v }: { k: string; v: string }) {
  return (
    <div className="flex items-center justify-between gap-2 border-b border-hairline py-1">
      <span className="text-muted">{k}</span>
      <span className="text-right font-mono font-medium tabular-nums text-ink">{v}</span>
    </div>
  );
}
