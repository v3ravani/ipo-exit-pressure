import React from "react";

interface ChartFrameProps {
  figureNumber?: string;
  title: string;
  subtitle?: string;
  period?: string;
  units?: string;
  sourceNote: string;
  methodNote?: string;
  rightSlot?: React.ReactNode;
  children: React.ReactNode;
}

export function ChartFrame({
  figureNumber,
  title,
  subtitle,
  period,
  units,
  sourceNote,
  methodNote,
  rightSlot,
  children,
}: ChartFrameProps) {
  return (
    <section className="border border-hairline bg-surface p-4 sm:p-5">
      <div className="mb-3 flex flex-col gap-2 border-b border-hairline pb-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            {figureNumber && (
              <span className="bg-band px-2 py-0.5 font-mono text-[11px] font-medium text-teal">
                {figureNumber}
              </span>
            )}
            <h3 className="font-serif text-base font-semibold text-ink">{title}</h3>
          </div>
          {subtitle && <p className="mt-1 text-xs text-muted">{subtitle}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-muted">
          {units && (
            <span className="border border-hairline bg-paper px-2 py-0.5 tabular-nums">
              Units: {units}
            </span>
          )}
          {period && (
            <span className="border border-hairline bg-paper px-2 py-0.5 tabular-nums">
              Period: {period}
            </span>
          )}
          {rightSlot}
        </div>
      </div>

      <div className="w-full">{children}</div>

      <div className="mt-3 border-t border-hairline pt-2.5 text-[11px] leading-relaxed text-muted">
        <span className="font-medium text-ink">Source:</span> {sourceNote}
        {methodNote && (
          <>
            {" "}
            <span className="font-medium text-ink">Note:</span> {methodNote}
          </>
        )}
      </div>
    </section>
  );
}
