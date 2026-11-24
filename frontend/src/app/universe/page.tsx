"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowUpDown, Search } from "lucide-react";
import { CompanyLogo } from "@/components/CompanyLogo";
import { fetchApi, formatInr, formatPct } from "@/lib/api";
import type { UniverseCompany } from "@/lib/types";

type SortKey =
  | "listing_date"
  | "issue_price"
  | "listing_gain_pct"
  | "ret_30_pct"
  | "ret_90_pct"
  | "ret_180_pct"
  | "latest_post_listing_return_pct"
  | "issue_size_cr";

export default function UniversePage() {
  const [companies, setCompanies] = useState<UniverseCompany[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [sectorFilter, setSectorFilter] = useState("ALL");
  const [yearFilter, setYearFilter] = useState("ALL");
  const [gainFilter, setGainFilter] = useState("ALL");
  const [sizeFilter, setSizeFilter] = useState("ALL");
  const [perfFilter, setPerfFilter] = useState("ALL");
  const [sortKey, setSortKey] = useState<SortKey>("listing_date");
  const [sortAsc, setSortAsc] = useState(false);

  useEffect(() => {
    fetchApi<{ companies: UniverseCompany[] }>("/api/universe")
      .then((res) => setCompanies(res.companies))
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const sectors = useMemo(() => ["ALL", ...Array.from(new Set(companies.map((c) => c.sector))).sort()], [companies]);
  const years = useMemo(
    () => ["ALL", ...Array.from(new Set(companies.map((c) => String(c.listing_year)))).sort()],
    [companies]
  );

  const filtered = useMemo(() => {
    return companies
      .filter((c) => {
        const q = search.trim().toLowerCase();
        if (q && !c.display_name.toLowerCase().includes(q) && !c.symbol.toLowerCase().includes(q) && !c.sector.toLowerCase().includes(q)) {
          return false;
        }
        if (sectorFilter !== "ALL" && c.sector !== sectorFilter) return false;
        if (yearFilter !== "ALL" && String(c.listing_year) !== yearFilter) return false;
        if (gainFilter === "STRONG" && c.listing_gain_pct <= 30) return false;
        if (gainFilter === "MOD" && (c.listing_gain_pct < 5 || c.listing_gain_pct > 30)) return false;
        if (gainFilter === "FLAT" && (c.listing_gain_pct <= -5 || c.listing_gain_pct >= 5)) return false;
        if (gainFilter === "DISC" && c.listing_gain_pct > -5) return false;
        if (sizeFilter === "SMALL" && c.issue_size_cr >= 1000) return false;
        if (sizeFilter === "LARGE" && (c.issue_size_cr < 1000 || c.issue_size_cr > 5000)) return false;
        if (sizeFilter === "MEGA" && c.issue_size_cr <= 5000) return false;
        if (perfFilter === "POS90" && (c.bhar_90_mkt_pct === null || c.bhar_90_mkt_pct <= 0)) return false;
        if (perfFilter === "NEG90" && (c.bhar_90_mkt_pct === null || c.bhar_90_mkt_pct > 0)) return false;
        return true;
      })
      .sort((a, b) => {
        const va = a[sortKey];
        const vb = b[sortKey];
        if (va === null || va === undefined) return 1;
        if (vb === null || vb === undefined) return -1;
        if (va < vb) return sortAsc ? -1 : 1;
        if (va > vb) return sortAsc ? 1 : -1;
        return 0;
      });
  }, [companies, search, sectorFilter, yearFilter, gainFilter, sizeFilter, perfFilter, sortKey, sortAsc]);

  const toggleSort = (k: SortKey) => {
    if (sortKey === k) setSortAsc((v) => !v);
    else {
      setSortKey(k);
      setSortAsc(false);
    }
  };

  if (error) return <div className="border border-neg bg-surface p-5 text-sm text-neg">{error}</div>;

  return (
    <div className="space-y-5">
      <section className="border border-hairline bg-surface p-5">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <span className="bg-band px-2 py-0.5 font-mono text-[11px] font-medium text-teal">
              STRATIFIED MAINBOARD SAMPLE
            </span>
            <h1 className="mt-1.5 font-serif text-2xl font-semibold text-ink">Indian Mainboard IPO Research Universe</h1>
            <p className="mt-1 text-xs text-muted">
              Click any row to open its full historical, liquidity, selling-pressure, and counterfactual dossier.
            </p>
          </div>
          <div className="font-mono text-xs text-muted tabular-nums">
            Showing {filtered.length} of {companies.length} featured IPOs
          </div>
        </div>

        {/* Filters */}
        <div className="mt-4 grid gap-2.5 border-t border-hairline pt-4 sm:grid-cols-2 lg:grid-cols-6">
          <label className="relative flex items-center">
            <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-muted" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search symbol or company..."
              className="w-full border border-hairline bg-paper py-1.5 pl-8 pr-2 text-xs text-ink focus:border-teal focus:outline-none"
            />
          </label>
          <select aria-label="Sector filter" value={sectorFilter} onChange={(e) => setSectorFilter(e.target.value)} className="border border-hairline bg-paper px-2.5 py-1.5 text-xs text-ink">
            {sectors.map((s) => <option key={s} value={s}>{s === "ALL" ? "All Sectors" : s}</option>)}
          </select>
          <select aria-label="Year filter" value={yearFilter} onChange={(e) => setYearFilter(e.target.value)} className="border border-hairline bg-paper px-2.5 py-1.5 text-xs text-ink">
            {years.map((y) => <option key={y} value={y}>{y === "ALL" ? "All Listing Years" : y}</option>)}
          </select>
          <select aria-label="Listing gain filter" value={gainFilter} onChange={(e) => setGainFilter(e.target.value)} className="border border-hairline bg-paper px-2.5 py-1.5 text-xs text-ink">
            <option value="ALL">All Listing Outcomes</option>
            <option value="STRONG">Strong Gain (&gt;+30%)</option>
            <option value="MOD">Moderate (+5% to +30%)</option>
            <option value="FLAT">Flat (-5% to +5%)</option>
            <option value="DISC">Listing Discount (&le;-5%)</option>
          </select>
          <select aria-label="Issue size filter" value={sizeFilter} onChange={(e) => setSizeFilter(e.target.value)} className="border border-hairline bg-paper px-2.5 py-1.5 text-xs text-ink">
            <option value="ALL">All Issue Sizes</option>
            <option value="SMALL">Small (&lt; ₹1,000 Cr)</option>
            <option value="LARGE">Large (₹1,000–5,000 Cr)</option>
            <option value="MEGA">Mega (&gt; ₹5,000 Cr)</option>
          </select>
          <select aria-label="Performance filter" value={perfFilter} onChange={(e) => setPerfFilter(e.target.value)} className="border border-hairline bg-paper px-2.5 py-1.5 text-xs text-ink">
            <option value="ALL">All 90d BHAR</option>
            <option value="POS90">90d Outperformer (&gt;0%)</option>
            <option value="NEG90">90d Underperformer (&le;0%)</option>
          </select>
        </div>
      </section>

      <section className="overflow-x-auto border border-hairline bg-surface">
        {loading ? (
          <div className="p-8 text-center text-sm text-muted">Loading validated NSE IPO dataset...</div>
        ) : filtered.length === 0 ? (
          <div className="p-8 text-center text-sm text-muted">
            No companies match the active filters.{" "}
            <button
              type="button"
              onClick={() => {
                setSearch("");
                setSectorFilter("ALL");
                setYearFilter("ALL");
                setGainFilter("ALL");
                setSizeFilter("ALL");
                setPerfFilter("ALL");
              }}
              className="ml-1 font-medium text-teal underline"
            >
              Reset filters
            </button>
          </div>
        ) : (
          <table className="w-full min-w-[1040px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-hairline bg-band text-[11px] font-medium uppercase tracking-wide text-teal">
                <th className="px-3 py-2.5">Company</th>
                <th className="px-3 py-2.5">Sector</th>
                <th className="cursor-pointer px-3 py-2.5" onClick={() => toggleSort("listing_date")}>
                  <span className="inline-flex items-center gap-1">Listing Date <ArrowUpDown className="h-3 w-3" /></span>
                </th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort("issue_price")}>Issue Price</th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort("issue_size_cr")}>Size (₹ Cr)</th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort("listing_gain_pct")}>Listing Gain</th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort("ret_30_pct")}>30d Ret</th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort("ret_90_pct")}>90d Ret</th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort("ret_180_pct")}>180d Ret</th>
                <th className="cursor-pointer px-3 py-2.5 text-right" onClick={() => toggleSort("latest_post_listing_return_pct")}>Latest Post-IPO</th>
                <th className="px-3 py-2.5 text-right">Completeness</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {filtered.map((c) => (
                <tr key={c.isin} className="hover:bg-paper">
                  <td className="px-3 py-2.5">
                    <Link href={`/companies/${c.symbol}`} className="flex items-center gap-2.5">
                      <CompanyLogo symbol={c.symbol} displayName={c.display_name} logoUrl={c.logo_url} size="sm" />
                      <div>
                        <div className="font-medium text-ink hover:text-teal">{c.display_name}</div>
                        <div className="font-mono text-[10px] text-muted">{c.symbol} · Reg {c.icdr_regulation}</div>
                      </div>
                    </Link>
                  </td>
                  <td className="px-3 py-2.5 text-muted">{c.sector}</td>
                  <td className="whitespace-nowrap px-3 py-2.5 font-mono tabular-nums text-ink">{c.listing_date}</td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums">{formatInr(c.issue_price, 0)}</td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums">{c.issue_size_cr.toLocaleString("en-IN", { maximumFractionDigits: 0 })}</td>
                  <td className={`px-3 py-2.5 text-right font-mono font-medium tabular-nums ${c.listing_gain_pct >= 0 ? "text-pos" : "text-neg"}`}>
                    {formatPct(c.listing_gain_pct)}
                  </td>
                  <td className={`px-3 py-2.5 text-right font-mono tabular-nums ${(c.ret_30_pct ?? 0) >= 0 ? "text-pos" : "text-neg"}`}>
                    {formatPct(c.ret_30_pct)}
                  </td>
                  <td className={`px-3 py-2.5 text-right font-mono tabular-nums ${(c.ret_90_pct ?? 0) >= 0 ? "text-pos" : "text-neg"}`}>
                    {formatPct(c.ret_90_pct)}
                  </td>
                  <td className={`px-3 py-2.5 text-right font-mono tabular-nums ${(c.ret_180_pct ?? 0) >= 0 ? "text-pos" : "text-neg"}`}>
                    {formatPct(c.ret_180_pct)}
                  </td>
                  <td className={`px-3 py-2.5 text-right font-mono font-medium tabular-nums ${c.latest_post_listing_return_pct >= 0 ? "text-pos" : "text-neg"}`}>
                    {formatPct(c.latest_post_listing_return_pct)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums text-muted">
                    {c.completeness_pct !== null ? `${c.completeness_pct.toFixed(1)}%` : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
