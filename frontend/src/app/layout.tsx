import type { Metadata } from "next";
import { Inter, Source_Serif_4, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Navbar } from "@/components/Navbar";

const sans = Inter({ subsets: ["latin"], variable: "--font-sans" });
const serif = Source_Serif_4({ subsets: ["latin"], variable: "--font-serif" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });

export const metadata: Metadata = {
  title: "Beyond Listing-Day Gains — Indian Mainboard IPO Exit Pressure Research",
  description:
    "Empirical research platform and counterfactual valuation model analysing retail IPO selling behaviour, anchor unlocks, liquidity, and long-term performance in India.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${sans.variable} ${serif.variable} ${mono.variable}`}>
      <body className="min-h-screen bg-paper font-sans text-ink antialiased">
        <Navbar />
        <main className="mx-auto max-w-[1320px] px-4 py-6 sm:px-6 lg:px-8">{children}</main>
        <footer className="mt-12 border-t border-hairline bg-surface py-6 text-xs text-muted">
          <div className="mx-auto flex max-w-[1320px] flex-col gap-2 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
            <p>
              <span className="font-medium text-ink">Beyond Listing-Day Gains</span> — IPO Exit Pressure &amp;
              Counterfactual Valuation Model (Indian Mainboard Universe)
            </p>
            <p>
              All historical prices from NSE Archives; regulatory benchmarks from SEBI DEPA (2024, 2026). Counterfactual
              paths are conditional model estimates, not observed prices.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
