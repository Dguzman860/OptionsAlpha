"use client";

import { cn, formatCurrency, formatPct, pnlColor } from "@/lib/utils";

interface TradeCardProps {
  ticker: string;
  strategyType: string;
  legs: string;
  score: number;
  maxProfit: number | null;
  maxLoss: number | null;
  probabilityOfProfit: number | null;
  sentimentSummary?: string | null;
  status: string;
  notes?: string | null;
  onApprove?: () => void;
  onReject?: () => void;
}

export function TradeCard({
  ticker,
  strategyType,
  score,
  maxProfit,
  maxLoss,
  probabilityOfProfit,
  sentimentSummary,
  status,
  notes,
  onApprove,
  onReject,
}: TradeCardProps) {
  const strategyLabel = strategyType.replace(/_/g, " ");
  const pop = probabilityOfProfit ? (probabilityOfProfit * 100).toFixed(1) : "N/A";

  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-lg font-semibold">{ticker}</h3>
          <p className="text-sm text-muted-foreground capitalize">
            {strategyLabel}
          </p>
        </div>
        <div className="text-right">
          <div className="text-2xl font-bold text-primary">
            {(score * 100).toFixed(0)}
          </div>
          <div className="text-xs text-muted-foreground">Score</div>
        </div>
      </div>

      <div className="mt-4 grid grid-cols-3 gap-3 text-sm">
        <div>
          <span className="text-muted-foreground">Max Profit</span>
          <p className={cn("font-medium", pnlColor(maxProfit ?? 0))}>
            {maxProfit != null ? formatCurrency(maxProfit) : "Unlimited"}
          </p>
        </div>
        <div>
          <span className="text-muted-foreground">Max Loss</span>
          <p className={cn("font-medium", pnlColor(maxLoss ?? 0))}>
            {maxLoss != null ? formatCurrency(maxLoss) : "Unlimited"}
          </p>
        </div>
        <div>
          <span className="text-muted-foreground">POP</span>
          <p className="font-medium">{pop}%</p>
        </div>
      </div>

      {sentimentSummary && (
        <p className="mt-3 text-xs text-muted-foreground italic">
          {sentimentSummary}
        </p>
      )}

      {notes && (
        <p className="mt-2 rounded bg-secondary/50 px-2 py-1 text-xs font-mono text-muted-foreground">
          {notes}
        </p>
      )}

      {status === "PENDING" && (
        <div className="mt-4 flex gap-2">
          <button
            onClick={onApprove}
            className="flex-1 rounded-md bg-profit px-3 py-1.5 text-sm font-medium text-white transition-opacity hover:opacity-90"
          >
            Approve
          </button>
          <button
            onClick={onReject}
            className="flex-1 rounded-md bg-secondary px-3 py-1.5 text-sm font-medium text-muted-foreground transition-opacity hover:opacity-90"
          >
            Reject
          </button>
        </div>
      )}
    </div>
  );
}
