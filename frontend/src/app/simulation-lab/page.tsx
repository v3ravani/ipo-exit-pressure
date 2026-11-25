"use client";

import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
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
import { ChevronDown, ChevronUp, Download, Play, RotateCcw } from "lucide-react";
import { ChartFrame } from "@/components/ChartFrame";
import { fetchApi, formatInr, formatPct } from "@/lib/api";
import type { SimulationResponse, UniverseCompany } from "@/lib/types";

function SimulationLabContent() {
  const searchParams = useSearchParams();
  const initialSym = searchParams.get("symbol") || "TATATECH";

  const [companies, setCompanies] = useState<UniverseCompany[]>([]);
  const [symbol, setSymbol] = useState(initialSym);
  const [horizon, setHorizon] = useState(90);
  const [pressureMult, setPressureMult] = useState(0.5);
  const [duration, setDuration] = useState(5);
  const [liqMult, setLiqMult] = useState(1.0);
  const [modelSpec, setModelSpec] = useState<"pooled_liquidity_interacted" | "market_adjusted_baseline">(
    "pooled_liquidity_interacted"
  );
  const [viewMode, setViewMode] = useState<"price" | "indexed">("price");
  const [showExplain, setShowExplain] = useState(true);
  const [reproRunId, setReproRunId] = useState("");

  const [sim, setSim] = useState<SimulationResponse | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runSimulation = useCallback(
    async (
      symArg: string,
      hArg: number,
      pArg: number,
      dArg: number,
      lArg: number,
      specArg: "pooled_liquidity_interacted" | "market_adjusted_baseline"
    ) => {
      setRunning(true);
      setError(null);
      try {
        const res = await fetchApi<SimulationResponse>("/api/simulate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            symbol: symArg,
            horizon_sessions: hArg,
            pressure_multiplier: pArg,
            pressure_duration_sessions: dArg,
            liquidity_sensitivity_mult: lArg,
            model_spec: specArg,
            n_bootstrap: 300,
          }),
        });
        setSim(res);
        setReproRunId(res.run_id);
      } catch (e) {
        setError((e as Error).message);
      } finally {
        setRunning(false);
      }
    },
    []
  );

  useEffect(() => {
    fetchApi<{ companies: UniverseCompany[] }>("/api/universe")
      .then((res) => setCompanies(res.companies))
      .catch(() => {});
    runSimulation(initialSym, 90, 0.5, 5, 1.0, "pooled_liquidity_interacted");
  }, [initialSym, runSimulation]);

  const chartData = useMemo(() => {
    if (!sim) return [];
    const base0 = sim.series[0]?.observed_price || 1;
    return sim.series.map((pt) => {
      const factor = viewMode === "indexed" ? 100.0 / base0 : 1.0;
      return {
        session_idx: pt.session_idx,
        trade_date: pt.trade_date,
        observed: Number((pt.observed_price * factor).toFixed(2)),
        baseline_model: Number((pt.baseline_model_price * factor).toFixed(2)),
        user_cf: Number((pt.counterfactual_price * factor).toFixed(2)),
        reduced_50: Number((pt.reduced_50pct_price * factor).toFixed(2)),
        increased_50: Number((pt.increased_50pct_price * factor).toFixed(2)),
        ci_band: [Number((pt.ci_low_90 * factor).toFixed(2)), Number((pt.ci_high_90 * factor).toFixed(2))],
        q_base_pct: Number((pt.q_base * 100).toFixed(3)),
        q_cf_pct: Number((pt.q_cf * 100).toFixed(3)),
        price_diff_inr: pt.price_diff_inr,
      };
    });
  }, [sim, viewMode]);

  const handleLoadRun = async () => {
    if (!reproRunId.trim()) return;
    setRunning(true);
    setError(null);
    try {
      const saved = await fetchApi<SimulationResponse>(`/api/simulations/${encodeURIComponent(reproRunId.trim())}`);
      setSim(saved);
      setSymbol(saved.symbol);
      setHorizon(saved.parameters.horizon_sessions);
      setPressureMult(saved.parameters.pressure_multiplier);
      setDuration(saved.parameters.pressure_duration_sessions);
      setLiqMult(saved.parameters.liquidity_sensitivity_mult);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setRunning(false);
    }
  };

  const handleExportJson = () => {
    if (!sim) return;
    const blob = new Blob([JSON.stringify(sim, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `simulation_${sim.symbol}_${sim.run_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <section className="border border-hairline bg-surface p-5">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <span className="bg-band px-2 py-0.5 font-mono text-[11px] font-medium text-teal">
              COUNTERFACTUAL VALUATION WORKSPACE
            </span>
            <h1 className="mt-1.5 font-serif text-2xl font-semibold text-ink">Simulation Lab</h1>
            <p className="mt-1 text-xs text-muted">
              Vary SEBI-calibrated exit-pressure intensity, active duration, and Amihud liquidity sensitivity to inspect
              model-implied price trajectories and 90% stationary-bootstrap uncertainty intervals.
            </p>
          </div>
          {sim && (
            <div className="flex items-center gap-2">
              <span className="border border-hairline bg-paper px-2.5 py-1 font-mono text-[11px] text-muted">
                Run ID: <strong className="text-ink">{sim.run_id}</strong>
              </span>
              <button
                type="button"
                onClick={handleExportJson}
                className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap border border-hairline bg-paper px-3 py-1.5 text-xs text-ink hover:border-teal"
              >
                <Download className="h-3.5 w-3.5" /> Export JSON
              </button>
            </div>
          )}
        </div>

        {/* Parameter Controls */}
        <div className="mt-5 grid gap-4 border-t border-hairline pt-4 sm:grid-cols-2 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <label className="block text-[11px] font-medium uppercase tracking-wide text-muted">IPO Company</label>
            <select
              aria-label="Company selector"
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="mt-1 w-full border border-hairline bg-paper px-2.5 py-1.5 text-xs text-ink"
            >
              {companies.map((c) => (
                <option key={c.symbol} value={c.symbol}>
                  {c.symbol} — {c.display_name}
                </option>
              ))}
            </select>
          </div>

          <div className="lg:col-span-4">
            <label className="block text-[11px] font-medium uppercase tracking-wide text-muted">Model Spec</label>
            <select
              aria-label="Model specification"
              value={modelSpec}
              onChange={(e) => setModelSpec(e.target.value as "pooled_liquidity_interacted" | "market_adjusted_baseline")}
              className="mt-1 w-full border border-hairline bg-paper px-2.5 py-1.5 text-xs text-ink"
            >
              <option value="pooled_liquidity_interacted">Pooled Liquidity-Interacted</option>
              <option value="market_adjusted_baseline">Market-Adjusted Baseline</option>
            </select>
          </div>

          <div className="lg:col-span-4">
            <label className="block text-[11px] font-medium uppercase tracking-wide text-muted">
              Horizon: <span className="font-mono text-ink">{horizon} sessions</span>
            </label>
            <input
              aria-label="Simulation horizon"
              type="range"
              min={20}
              max={250}
              step={10}
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
              className="mt-2 w-full accent-teal"
            />
          </div>

          <div className="lg:col-span-4">
            <label className="block text-[11px] font-medium uppercase tracking-wide text-muted">
              Pressure Mult: <span className="font-mono text-ink">{pressureMult.toFixed(2)}x</span>
            </label>
            <input
              aria-label="Pressure multiplier"
              type="range"
              min={0}
              max={2.5}
              step={0.1}
              value={pressureMult}
              onChange={(e) => setPressureMult(Number(e.target.value))}
              className="mt-2 w-full accent-teal"
            />
          </div>

          <div className="lg:col-span-4">
            <label className="block text-[11px] font-medium uppercase tracking-wide text-muted">
              Early Duration: <span className="font-mono text-ink">{duration} sessions</span>
            </label>
            <input
              aria-label="Pressure duration"
              type="range"
              min={1}
              max={20}
              step={1}
              value={duration}
              onChange={(e) => setDuration(Number(e.target.value))}
              className="mt-2 w-full accent-teal"
            />
          </div>

          <div className="lg:col-span-4">
            <label className="block text-[11px] font-medium uppercase tracking-wide text-muted">
              Liquidity Mult: <span className="font-mono text-ink">{liqMult.toFixed(2)}x</span>
            </label>
            <input
              aria-label="Liquidity sensitivity"
              type="range"
              min={0.5}
              max={2.0}
              step={0.1}
              value={liqMult}
              onChange={(e) => setLiqMult(Number(e.target.value))}
              className="mt-2 w-full accent-teal"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-hairline pt-3">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={running}
              onClick={() => runSimulation(symbol, horizon, pressureMult, duration, liqMult, modelSpec)}
              className="inline-flex items-center gap-1.5 border border-teal bg-teal px-4 py-1.5 text-xs font-medium text-surface hover:bg-accent disabled:opacity-60"
            >
              <Play className="h-3.5 w-3.5" /> {running ? "Simulating..." : "Run Simulation"}
            </button>
            <button
              type="button"
              onClick={() => {
                setPressureMult(0.5);
                setDuration(5);
                setLiqMult(1.0);
                runSimulation(symbol, horizon, 0.5, 5, 1.0, modelSpec);
              }}
              className="inline-flex items-center gap-1 border border-hairline bg-paper px-3 py-1.5 text-xs text-ink"
            >
              <RotateCcw className="h-3 w-3" /> Reset Preset
            </button>
            <div className="flex flex-wrap items-center gap-1.5 sm:border-l sm:border-hairline sm:pl-2">
              {[
                { label: "Zero Exit (0.0x)", p: 0.0, d: 5, l: 1.0 },
                { label: "Baseline (1.0x)", p: 1.0, d: 5, l: 1.0 },
                { label: "Stress (+50%)", p: 1.5, d: 10, l: 1.5 },
              ].map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  onClick={() => {
                    setPressureMult(preset.p);
                    setDuration(preset.d);
                    setLiqMult(preset.l);
                    runSimulation(symbol, horizon, preset.p, preset.d, preset.l, modelSpec);
                  }}
                  className="border border-hairline bg-paper px-2 py-1 text-[11px] text-muted hover:border-teal hover:text-ink"
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <input
              type="text"
              value={reproRunId}
              onChange={(e) => setReproRunId(e.target.value)}
              placeholder="Paste Run ID to reproduce"
              className="w-40 border border-hairline bg-paper px-2 py-1 font-mono text-xs text-ink"
            />
            <button
              type="button"
              onClick={handleLoadRun}
              className="border border-hairline bg-paper px-2.5 py-1 text-xs text-ink hover:border-teal"
            >
              Load Run
            </button>
          </div>
        </div>
      </section>

      {error && <div className="border border-neg bg-surface p-4 text-xs text-neg">{error}</div>}

      {sim && (
        <>
          <ChartFrame
            figureNumber="Simulation Main"
            title={`Counterfactual Valuation Trajectory — ${sim.display_name} (${sim.symbol})`}
            subtitle="Observed adjusted price vs. model-simulated Reduced (-50%), Increased (+50%), and User-Defined exit-pressure scenarios."
            units={viewMode === "price" ? "INR (₹)" : "Indexed (100 = Day 0)"}
            period={`Sessions 0–${sim.effective_horizon}`}
            sourceNote={`Backend Engine ${sim.model_version} · Dataset ${sim.dataset_version}`}
            methodNote={sim.explainability.disclaimer}
            rightSlot={
              <div className="flex gap-1">
                <button
                  type="button"
                  onClick={() => setViewMode("price")}
                  className={`border px-2 py-0.5 text-[11px] ${viewMode === "price" ? "border-teal bg-teal text-surface" : "border-hairline bg-paper text-ink"}`}
                >
                  INR Price
                </button>
                <button
                  type="button"
                  onClick={() => setViewMode("indexed")}
                  className={`border px-2 py-0.5 text-[11px] ${viewMode === "indexed" ? "border-teal bg-teal text-surface" : "border-hairline bg-paper text-ink"}`}
                >
                  Indexed (100)
                </button>
              </div>
            }
          >
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={chartData} margin={{ top: 4, right: 12, left: 6, bottom: 6 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                  <XAxis dataKey="session_idx" tick={{ fontSize: 11, fill: "#747B75" }} />
                  <YAxis tick={{ fontSize: 11, fill: "#747B75" }} domain={["auto", "auto"]} />
                  <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 12 }} />
                  <Legend verticalAlign="top" height={46} wrapperStyle={{ fontSize: 11 }} />
                  <Area type="monotone" dataKey="ci_band" name="90% Stationary Bootstrap Band" fill="#DCE5E1" stroke="#9EA7A2" strokeWidth={0.5} />
                  <Line type="monotone" dataKey="observed" name="Observed Historical" stroke="#292D2C" strokeWidth={2.2} dot={false} />
                  <Line type="monotone" dataKey="user_cf" name={`User Scenario (${sim.parameters.pressure_multiplier.toFixed(2)}x)`} stroke="#145C59" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="reduced_50" name="Reduced (-50%)" stroke="#28734F" strokeDasharray="5 3" strokeWidth={1.6} dot={false} />
                  <Line type="monotone" dataKey="increased_50" name="Increased (+50%)" stroke="#B34A45" strokeDasharray="2 2" strokeWidth={1.6} dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </ChartFrame>

          <div className="grid gap-6 lg:grid-cols-2">
            <ChartFrame
              figureNumber="Support A"
              title="Baseline vs. Counterfactual Selling-Pressure Intensity"
              units="% of Tradable Float"
              period={`Sessions 0–${sim.effective_horizon}`}
              sourceNote="SEBI-calibrated Week-1 disposition + T+30/T+90 anchor unlock intensity."
            >
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                    <XAxis dataKey="session_idx" tick={{ fontSize: 10, fill: "#747B75" }} />
                    <YAxis tick={{ fontSize: 10, fill: "#747B75" }} unit="%" />
                    <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 11 }} />
                    <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="q_base_pct" name="Baseline Q (%)" fill="#747B75" />
                    <Bar dataKey="q_cf_pct" name="User Q_CF (%)" fill="#145C59" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartFrame>

            <ChartFrame
              figureNumber="Support B"
              title="Counterfactual Minus Observed Price Differential"
              units="INR (₹)"
              period={`Sessions 0–${sim.effective_horizon}`}
              sourceNote="Computed by FastAPI counterfactual engine."
            >
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 8, right: 12, left: 8, bottom: 6 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7E1" />
                    <XAxis dataKey="session_idx" tick={{ fontSize: 10, fill: "#747B75" }} />
                    <YAxis tick={{ fontSize: 10, fill: "#747B75" }} />
                    <Tooltip contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #E5E7E1", fontSize: 11 }} />
                    <ReferenceLine y={0} stroke="#292D2C" />
                    <Line type="monotone" dataKey="price_diff_inr" name="CF - Observed (₹)" stroke="#315B48" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </ChartFrame>
          </div>

          {/* Scenario Comparison Table */}
          <section className="overflow-x-auto border border-hairline bg-surface p-5">
            <h2 className="mb-3 font-serif text-base font-semibold text-teal">Scenario Comparison Table</h2>
            <table className="w-full min-w-[700px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-hairline bg-band text-[11px] uppercase text-teal">
                  <th className="px-3 py-2">Scenario</th>
                  <th className="px-3 py-2 text-right">Pressure Mult</th>
                  <th className="px-3 py-2 text-right">Terminal Price</th>
                  <th className="px-3 py-2 text-right">Diff vs Observed</th>
                  <th className="px-3 py-2 text-right">% Diff</th>
                  <th className="px-3 py-2 text-right">90% Bootstrap Interval</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {sim.scenario_table.map((row) => (
                  <tr key={row.scenario}>
                    <td className="px-3 py-2 font-medium text-ink">{row.scenario}</td>
                    <td className="px-3 py-2 text-right font-mono tabular-nums">{row.assumed_pressure_mult.toFixed(2)}x</td>
                    <td className="px-3 py-2 text-right font-mono tabular-nums">{formatInr(row.terminal_price)}</td>
                    <td className={`px-3 py-2 text-right font-mono tabular-nums ${row.diff_from_observed_inr >= 0 ? "text-pos" : "text-neg"}`}>
                      {row.diff_from_observed_inr >= 0 ? "+" : ""}{formatInr(row.diff_from_observed_inr)}
                    </td>
                    <td className={`px-3 py-2 text-right font-mono tabular-nums ${row.diff_pct >= 0 ? "text-pos" : "text-neg"}`}>
                      {formatPct(row.diff_pct)}
                    </td>
                    <td className="px-3 py-2 text-right font-mono tabular-nums text-muted">
                      [{formatInr(row.ci_low_90)}, {formatInr(row.ci_high_90)}]
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {/* Explainability Panel */}
          <section className="border border-hairline bg-surface p-5">
            <button
              type="button"
              onClick={() => setShowExplain((v) => !v)}
              className="flex w-full items-center justify-between text-left"
            >
              <span className="font-serif text-base font-semibold text-teal">
                Methodology &amp; Parameter Explainability
              </span>
              {showExplain ? <ChevronUp className="h-4 w-4 text-teal" /> : <ChevronDown className="h-4 w-4 text-teal" />}
            </button>
            {showExplain && (
              <div className="mt-3 space-y-3 border-t border-hairline pt-3 text-xs">
                <div className="border border-hairline bg-paper p-3 font-mono text-[11px] text-ink">
                  {sim.explainability.equation}
                </div>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
                  {Object.entries(sim.explainability.estimated_params).map(([k, v]) => (
                    <div key={k} className="border border-hairline bg-paper p-2">
                      <div className="text-[10px] uppercase text-muted">{k}</div>
                      <div className="font-mono text-xs font-semibold tabular-nums text-ink">{String(v)}</div>
                    </div>
                  ))}
                </div>
                <p className="text-muted">{sim.explainability.disclaimer}</p>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}

export default function SimulationLabPage() {
  return (
    <Suspense fallback={<div className="h-96 animate-pulse border border-hairline bg-surface" />}>
      <SimulationLabContent />
    </Suspense>
  );
}
