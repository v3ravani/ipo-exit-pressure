"use client";

import { useEffect, useState } from "react";
import { FileDown } from "lucide-react";
import { apiUrl, fetchApi } from "@/lib/api";

interface PaperPayload {
  title: string;
  framework: string;
  author: string;
  version: string;
  pdf_available: boolean;
  pdf_url: string | null;
  latex_location: string;
  bibliography_entries_count: number;
  empirical_ready: boolean;
}

export default function PaperPage() {
  const [data, setData] = useState<PaperPayload | null>(null);

  useEffect(() => {
    fetchApi<PaperPayload>("/api/paper").then(setData).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <section className="border border-hairline bg-surface p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="max-w-3xl">
            <span className="bg-band px-2 py-0.5 font-mono text-[11px] font-medium text-teal">
              ACADEMIC MANUSCRIPT · {data?.framework || "IPO EXIT PRESSURE MODEL"}
            </span>
            <h1 className="mt-2 font-serif text-2xl font-semibold text-ink sm:text-3xl">
              {data?.title || "Beyond Listing-Day Gains: Retail IPO Selling Behaviour and Long-Term Stock Performance in India"}
            </h1>
            <p className="mt-2 text-xs text-muted">
              Author: <strong className="text-ink">{data?.author || "Viraj Ravani"}</strong> · Version{" "}
              <span className="font-mono">{data?.version || "1.0.0"}</span> · Verified Bibliography:{" "}
              <span className="font-mono">{data?.bibliography_entries_count ?? 42}</span> Crossref/SEBI entries · LaTeX
              Source: <code className="bg-paper px-1">{data?.latex_location || "research/paper/"}</code>
            </p>
          </div>

          {data?.pdf_available && data.pdf_url ? (
            <a
              href={apiUrl(data.pdf_url)}
              target="_blank"
              rel="noreferrer"
              className="inline-flex shrink-0 items-center gap-2 border border-teal bg-teal px-4 py-2 text-xs font-medium text-surface hover:bg-accent"
            >
              <FileDown className="h-4 w-4" /> Download Research PDF
            </a>
          ) : (
            <span className="border border-hairline bg-paper px-3 py-2 text-xs text-muted">
              LaTeX Manuscript Ready in Phase 6
            </span>
          )}
        </div>
      </section>

      <section className="border border-hairline bg-surface p-6">
        <h2 className="border-b border-hairline pb-2 font-serif text-base font-semibold text-teal">Abstract</h2>
        <p className="mt-3 text-sm leading-relaxed text-ink">
          This study examines the relationship between listing-day gains, post-listing investor exit pressure, market
          liquidity, and medium-to-long-run stock performance across Indian mainboard Initial Public Offerings (IPOs)
          operating under SEBI&apos;s post-April 2022 regulatory framework. Because company-specific PAN-level depository
          selling flows are confidential, we combine verified daily NSE trading and deliverable-position archives across a
          stratified 20-company sample (screened from 302 eligible mainboard listings) with SEBI DEPA&apos;s aggregate
          benchmarks on Week-1 retail/NII flipping (2024) and staggered T+30/T+90 anchor lock-in exits (2026). We
          evaluate predetermined supply-capacity proxies alongside signed abnormal delivery shocks inside a pooled
          liquidity-interacted price-impact specification with temporary versus permanent return-reversal decomposition
          and stationary block bootstrap uncertainty intervals.
        </p>
      </section>
    </div>
  );
}
