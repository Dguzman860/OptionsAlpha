import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(value);
}

export function formatPct(value: number, decimals = 1): string {
  return `${value >= 0 ? "+" : ""}${value.toFixed(decimals)}%`;
}

export function formatGreek(value: number, decimals = 4): string {
  return value.toFixed(decimals);
}

export function pnlColor(value: number): string {
  if (value > 0) return "text-profit";
  if (value < 0) return "text-loss";
  return "text-muted-foreground";
}

export function dteUrgency(dte: number): string {
  if (dte <= 1) return "text-loss font-bold";
  if (dte <= 5) return "text-orange-500 font-semibold";
  if (dte <= 14) return "text-yellow-500";
  return "text-muted-foreground";
}
