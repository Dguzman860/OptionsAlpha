"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";

const STRATEGIES = [
  { value: "all", label: "All Strategies" },
  { value: "COVERED_CALL", label: "Covered Calls" },
  { value: "CASH_SECURED_PUT", label: "Cash-Secured Puts" },
  { value: "BULL_CALL_SPREAD", label: "Bull Call Spread" },
  { value: "BEAR_PUT_SPREAD", label: "Bear Put Spread" },
  { value: "BULL_PUT_SPREAD", label: "Bull Put Spread" },
  { value: "BEAR_CALL_SPREAD", label: "Bear Call Spread" },
  { value: "IRON_CONDOR", label: "Iron Condor" },
  { value: "STRADDLE", label: "Straddle" },
  { value: "STRANGLE", label: "Strangle" },
  { value: "WHEEL", label: "Wheel" },
  { value: "LEAP", label: "LEAPS" },
];

interface StrategySelectorProps {
  value: string;
  onChange: (value: string) => void;
}

export function StrategySelector({ value, onChange }: StrategySelectorProps) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {STRATEGIES.map((s) => (
        <button
          key={s.value}
          onClick={() => onChange(s.value)}
          className={cn(
            "rounded-md px-3 py-1 text-xs font-medium transition-colors",
            value === s.value
              ? "bg-primary text-primary-foreground"
              : "bg-secondary text-muted-foreground hover:text-foreground",
          )}
        >
          {s.label}
        </button>
      ))}
    </div>
  );
}
