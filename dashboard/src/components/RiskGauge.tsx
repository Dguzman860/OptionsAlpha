"use client";

import { cn } from "@/lib/utils";

interface RiskGaugeProps {
  label: string;
  current: number;
  limit: number;
  unit?: string;
  invert?: boolean;
}

export function RiskGauge({
  label,
  current,
  limit,
  unit = "",
  invert = false,
}: RiskGaugeProps) {
  const ratio = Math.min(Math.abs(current) / Math.abs(limit), 1.5);
  const pct = Math.min(ratio * 100, 100);
  const isViolation = invert ? current < limit : Math.abs(current) > Math.abs(limit);

  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="flex items-center justify-between text-sm">
        <span className="text-muted-foreground">{label}</span>
        <span
          className={cn(
            "font-mono font-medium",
            isViolation ? "text-loss" : "text-foreground",
          )}
        >
          {typeof current === "number" ? current.toFixed(1) : current}
          {unit}
        </span>
      </div>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-secondary">
        <div
          className={cn(
            "h-full rounded-full transition-all",
            isViolation
              ? "bg-loss"
              : ratio > 0.8
                ? "bg-yellow-500"
                : "bg-profit",
          )}
          style={{ width: `${pct}%` }}
        />
      </div>
      <div className="mt-1 text-right text-xs text-muted-foreground">
        Limit: {Math.abs(limit).toFixed(1)}
        {unit}
      </div>
    </div>
  );
}
