"use client";

import { useEffect, useState } from "react";
import { fetchApi } from "@/lib/api";

interface SourcesPayload {
  dataset_version: string;
  source_manifest: Array<{
    source_code: string;
    source_name: string;
    provider: string;
    source_url: string;
    retrieval_timestamp: string;
    sha256_checksum: string | null;
    validation_status: string;
    license_notes: string | null;
  }>;
  logo_manifest: Array<{
    symbol: string;
    company: string;
    original_source: string;
    attribution: string;
    verification_status: string;
  }>;
  data_quality_reports: Array<{
    symbol: string;
    expected_sessions: number;
    observed_sessions: number;
    completeness_pct: number;
    ohlc_violations: number;
    missing_delivery_days: number;
    corporate_action_count: number;
    warnings: string[];
  }>;
}

export default function SourcesPage() {
  const [data, setData] = useState<SourcesPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showAllSources, setShowAllSources] = useState(false);

  useEffect(() => {
    fetchApi<SourcesPayload>("/api/sources")
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <div className="border border-neg bg-surface p-5 text-sm text-neg">{error}</div>;
  if (!data) return <div className="h-96 animate-pulse border border-hairline bg-surface" />;

  return (
    <div className="space-y-6">
      <section className="border border-hairline bg-surface p-6">
        <span className="bg-band px-2 py-0.5 font-mono text-[11px] font-medium text-teal">
          PROVENANCE &amp; QUALITY AUDITS
        </span>
        <h1 className="mt-2 font-serif text-2xl font-semibold text-ink">Data Sources, Completeness &amp; Licensing</h1>
        <p className="mt-1 text-xs text-muted">
          Dataset version {data.dataset_version}. Every market record is traceable to raw cached files with SHA-256
          checksums and disclosed completeness diagnostics.
        </p>
      </section>

      <section className="overflow-x-auto border border-hairline bg-surface p-5">
        <h2 className="mb-3 font-serif text-base font-semibold text-teal">Per-Company Data Quality &amp; Completeness</h2>
        <table className="w-full min-w-[780px] border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-hairline bg-band text-[11px] uppercase text-teal">
              <th className="px-3 py-2">Symbol</th>
              <th className="px-3 py-2 text-right">Observed / Expected</th>
              <th className="px-3 py-2 text-right">Completeness</th>
              <th className="px-3 py-2 text-right">OHLC Errors</th>
              <th className="px-3 py-2 text-right">Missing Deliv</th>
              <th className="px-3 py-2 text-right">Corp. Actions</th>
              <th className="px-3 py-2">Disclosed Warnings</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-hairline">
            {data.data_quality_reports.map((q) => (
              <tr key={q.symbol}>
                <td className="px-3 py-2 font-mono font-medium text-ink">{q.symbol}</td>
                <td className="px-3 py-2 text-right font-mono tabular-nums">{q.observed_sessions} / {q.expected_sessions}</td>
                <td className="px-3 py-2 text-right font-mono tabular-nums">{q.completeness_pct.toFixed(2)}%</td>
                <td className="px-3 py-2 text-right font-mono tabular-nums">{q.ohlc_violations}</td>
                <td className="px-3 py-2 text-right font-mono tabular-nums">{q.missing_delivery_days}</td>
                <td className="px-3 py-2 text-right font-mono tabular-nums">{q.corporate_action_count}</td>
                <td className="px-3 py-2 text-[11px] text-muted">{q.warnings.length ? q.warnings.join(" ") : "None"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="overflow-x-auto border border-hairline bg-surface p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-serif text-base font-semibold text-teal">
            Source Provenance Manifest ({data.source_manifest.length} Verified Records)
          </h2>
          {data.source_manifest.length > 30 && (
            <button
              type="button"
              onClick={() => setShowAllSources((v) => !v)}
              className="border border-hairline bg-paper px-2.5 py-1 text-xs text-ink hover:border-teal"
            >
              {showAllSources ? "Show First 30" : `Show All (${data.source_manifest.length})`}
            </button>
          )}
        </div>
        <table className="w-full min-w-[780px] border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-hairline bg-band text-[11px] uppercase text-teal">
              <th className="px-3 py-2">Code</th>
              <th className="px-3 py-2">Source Name</th>
              <th className="px-3 py-2">Provider</th>
              <th className="px-3 py-2">Retrieval Date</th>
              <th className="px-3 py-2">Checksum (Prefix)</th>
              <th className="px-3 py-2">URL</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-hairline">
            {(showAllSources ? data.source_manifest : data.source_manifest.slice(0, 30)).map((s) => (
              <tr key={s.source_code}>
                <td className="px-3 py-2 font-mono text-[11px] text-ink">{s.source_code}</td>
                <td className="px-3 py-2 text-ink">{s.source_name}</td>
                <td className="px-3 py-2 text-muted">{s.provider}</td>
                <td className="px-3 py-2 font-mono text-[11px] text-muted">{s.retrieval_timestamp.slice(0, 10)}</td>
                <td className="px-3 py-2 font-mono text-[11px] text-muted">{s.sha256_checksum ? s.sha256_checksum.slice(0, 12) : "batch"}</td>
                <td className="px-3 py-2">
                  <a href={s.source_url} target="_blank" rel="noreferrer" className="font-mono text-[11px] text-teal underline">
                    Open
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="overflow-x-auto border border-hairline bg-surface p-5">
        <h2 className="mb-3 font-serif text-base font-semibold text-teal">Company Logo Attribution Manifest</h2>
        <table className="w-full min-w-[680px] border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-hairline bg-band text-[11px] uppercase text-teal">
              <th className="px-3 py-2">Symbol</th>
              <th className="px-3 py-2">Company</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Attribution</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-hairline">
            {data.logo_manifest.map((l) => (
              <tr key={l.symbol}>
                <td className="px-3 py-2 font-mono font-medium text-ink">{l.symbol}</td>
                <td className="px-3 py-2 text-ink">{l.company}</td>
                <td className="px-3 py-2 font-mono text-[11px] text-muted">{l.verification_status}</td>
                <td className="px-3 py-2 text-muted">{l.attribution}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
