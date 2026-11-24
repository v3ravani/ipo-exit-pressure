"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X } from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "Overview" },
  { href: "/universe", label: "IPO Universe" },
  { href: "/companies/TATATECH", label: "Company Research" },
  { href: "/simulation-lab", label: "Simulation Lab" },
  { href: "/methodology", label: "Methodology" },
  { href: "/paper", label: "Research Paper" },
  { href: "/sources", label: "Data & Sources" },
];

export function Navbar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  const isActive = (href: string) => {
    if (href === "/") return pathname === "/";
    if (href.startsWith("/companies")) return pathname.startsWith("/companies");
    return pathname.startsWith(href);
  };

  return (
    <header className="sticky top-0 z-40 border-b border-hairline bg-surface">
      <div className="mx-auto flex max-w-[1320px] items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <Link href="/" className="flex flex-col">
          <span className="font-serif text-base font-semibold tracking-tight text-ink sm:text-lg">
            Beyond Listing-Day Gains
          </span>
          <span className="text-[11px] uppercase tracking-[0.08em] text-muted">
            IPO Exit Pressure &amp; Counterfactual Valuation Model
          </span>
        </Link>

        <nav aria-label="Primary Navigation" className="hidden items-center gap-1 lg:flex">
          {NAV_ITEMS.map((item) => {
            const active = isActive(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-1.5 text-sm transition-colors ${
                  active
                    ? "border-b-2 border-teal font-medium text-teal"
                    : "text-muted hover:text-ink"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <button
          type="button"
          aria-label="Toggle navigation menu"
          onClick={() => setOpen((v) => !v)}
          className="border border-hairline p-2 text-ink lg:hidden"
        >
          {open ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </div>

      {open && (
        <nav aria-label="Mobile Navigation" className="border-t border-hairline bg-surface px-4 py-3 lg:hidden">
          <div className="flex flex-col gap-1">
            {NAV_ITEMS.map((item) => {
              const active = isActive(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setOpen(false)}
                  className={`px-2 py-2 text-sm ${
                    active ? "bg-band font-medium text-teal" : "text-ink hover:bg-paper"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </div>
        </nav>
      )}
    </header>
  );
}
