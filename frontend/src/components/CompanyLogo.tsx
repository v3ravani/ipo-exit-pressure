"use client";

import { useState } from "react";
import { apiUrl } from "@/lib/api";

interface CompanyLogoProps {
  symbol: string;
  displayName: string;
  logoUrl: string | null;
  size?: "sm" | "md" | "lg";
}

export function CompanyLogo({ symbol, displayName, logoUrl, size = "md" }: CompanyLogoProps) {
  const [errored, setErrored] = useState(false);
  const dims = size === "sm" ? "h-7 w-7 text-[10px]" : size === "lg" ? "h-12 w-12 text-sm" : "h-9 w-9 text-xs";

  if (!logoUrl || errored) {
    return (
      <div
        aria-label={`${displayName} emblem`}
        className={`flex shrink-0 items-center justify-center border border-hairline bg-band font-mono font-semibold text-teal ${dims}`}
      >
        {symbol.slice(0, 3)}
      </div>
    );
  }

  return (
    <div className={`flex shrink-0 items-center justify-center overflow-hidden border border-hairline bg-surface p-0.5 ${dims}`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={logoUrl.startsWith("http") ? logoUrl : apiUrl(logoUrl)}
        alt={`${displayName} logo`}
        onError={() => setErrored(true)}
        className="max-h-full max-w-full object-contain"
      />
    </div>
  );
}
