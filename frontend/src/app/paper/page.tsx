"use client";

import { useEffect, useState } from "react";
import { ExternalLink, FileDown, FileText } from "lucide-react";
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
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchApi<PaperPayload>("/api/paper")
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, []);

  const apiPdfUrl = data?.pdf_available && data.pdf_url ? apiUrl(data.pdf_url) : null;
  const inlinePdfUrl = "/papers/beyond_listing_day_gains.pdf";
  const downloadPdfUrl = apiPdfUrl ? `${apiPdfUrl}?download=1` : inlinePdfUrl;

  return (
    <div className="space-y-6">
      <section className="border border-hairline bg-surface p-5 sm:p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div className="max-w-3xl">
            <span className="bg-band px-2 py-0.5 font-mono text-[11px] font-medium text-teal">
              ACADEMIC MANUSCRIPT · {data?.framework || "IPO EXIT PRESSURE MODEL"}
            </span>
            <h1 className="mt-2 font-serif text-xl font-semibold text-ink sm:text-3xl">
              {data?.title || "Beyond Listing-Day Gains: Retail IPO Selling Behaviour and Long-Term Stock Performance in India"}
            </h1>
            <p className="mt-2 text-xs text-muted">
              Author: <strong className="text-ink">{data?.author || "Viraj Ravani"}</strong> · Affiliation:{" "}
              <span className="text-ink">Independent Capital Markets Research</span> · Version{" "}
              <span className="font-mono">{data?.version || "1.0.0"}</span> · Verified Bibliography:{" "}
              <span className="font-mono">{data?.bibliography_entries_count ?? 42}</span> Crossref/SEBI entries
            </p>
          </div>

          {inlinePdfUrl && downloadPdfUrl ? (
            <div className="flex flex-wrap gap-2">
              <a
                href={inlinePdfUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap border border-hairline bg-paper px-3.5 py-2 text-xs font-medium text-ink hover:border-teal"
              >
                <ExternalLink className="h-3.5 w-3.5" /> Open PDF
              </a>
              <a
                href={downloadPdfUrl}
                download="beyond_listing_day_gains.pdf"
                className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap border border-teal bg-teal px-3.5 py-2 text-xs font-medium text-surface hover:bg-accent"
              >
                <FileDown className="h-3.5 w-3.5" /> Download PDF
              </a>
            </div>
          ) : (
            <span className="border border-hairline bg-paper px-3 py-2 text-xs text-muted">
              {error ? "Paper service unavailable" : "Loading manuscript status..."}
            </span>
          )}
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 border-t border-hairline pt-4 sm:grid-cols-4">
          <MetaCard label="Format & Length" value="12-Page Two-Column PDF" />
          <MetaCard label="Empirical Coverage" value="20 IPOs / 11,016 Sessions" />
          <MetaCard label="Generated Assets" value="5 Vector Figures · 6 Tables" />
          <MetaCard label="LaTeX Source" value={data?.latex_location || "research/paper/"} mono />
        </div>
      </section>

      {error && (
        <div className="border border-neg bg-surface p-4 text-xs text-neg">
          Unable to verify paper PDF metadata: {error}
        </div>
      )}

      {/* Embedded Inline PDF Viewer */}
      <section className="border border-hairline bg-surface p-4 sm:p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-hairline pb-2">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-teal" />
            <h2 className="font-serif text-base font-semibold text-teal">Compiled Research Paper Reader</h2>
          </div>
          {inlinePdfUrl && (
            <span className="font-mono text-[11px] text-muted">
              Source: beyond_listing_day_gains.pdf (LaTeX + BibTeX)
            </span>
          )}
        </div>

        {inlinePdfUrl ? (
          <div className="space-y-3">
            <div className="w-full overflow-hidden border border-hairline bg-paper">
              <iframe
                src={`${inlinePdfUrl}#view=FitH`}
                title="Compiled Research Paper PDF Viewer"
                className="h-[62vh] min-h-[460px] w-full border-0 sm:h-[80vh]"
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 border border-hairline bg-paper px-3 py-2 text-xs text-muted">
              <span>
                If your mobile browser disables inline PDF rendering, open the compiled manuscript directly in a new tab or download it.
              </span>
              <div className="flex gap-2">
                <a
                  href={inlinePdfUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="font-medium text-teal underline"
                >
                  Open in New Tab
                </a>
                {downloadPdfUrl && (
                  <a href={downloadPdfUrl} download="beyond_listing_day_gains.pdf" className="font-medium text-teal underline">
                    Download PDF
                  </a>
                )}
              </div>
            </div>
          </div>
        ) : (
          <div className="border border-hairline bg-paper p-8 text-center text-xs text-muted">
            Loading compiled PDF viewer...
          </div>
        )}
      </section>

      <section className="border border-hairline bg-surface p-5 sm:p-6">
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

function MetaCard({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="border border-hairline bg-paper px-3 py-2">
      <div className="text-[11px] uppercase tracking-wide text-muted">{label}</div>
      <div className={`mt-0.5 text-xs font-medium text-ink ${mono ? "font-mono" : ""}`}>{value}</div>
    </div>
  );
}
