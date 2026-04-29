"use client";

import { TradeCard } from "@/components/TradeCard";
import { useRouter } from "next/navigation";

interface Signal {
  id: string;
  ticker: string;
  strategyType: string;
  legs: unknown;
  score: number;
  maxProfit: number | null;
  maxLoss: number | null;
  probabilityOfProfit: number | null;
  sentimentSummary: string | null;
  status: string;
  notes: string | null;
}

export function SuggestionActions({ signal }: { signal: Signal }) {
  const router = useRouter();

  async function handleApprove() {
    await fetch("/api/trades", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "approve",
        signalId: signal.id,
      }),
    });
    router.refresh();
  }

  async function handleReject() {
    await fetch("/api/trades", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "reject",
        signalId: signal.id,
      }),
    });
    router.refresh();
  }

  return (
    <TradeCard
      ticker={signal.ticker}
      strategyType={signal.strategyType}
      legs={JSON.stringify(signal.legs)}
      score={signal.score}
      maxProfit={signal.maxProfit}
      maxLoss={signal.maxLoss}
      probabilityOfProfit={signal.probabilityOfProfit}
      sentimentSummary={signal.sentimentSummary}
      status={signal.status}
      notes={signal.notes}
      onApprove={handleApprove}
      onReject={handleReject}
    />
  );
}
