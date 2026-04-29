import { prisma } from "@/lib/db";
import { IdeaPipelineBoard } from "@/components/IdeaPipelineBoard";

export const dynamic = "force-dynamic";

async function getPipelineData() {
  const [positions, signals] = await Promise.all([
    prisma.position.findMany({
      orderBy: { updatedAt: "desc" },
      take: 12,
    }),
    prisma.signal.findMany({
      where: { status: "PENDING" },
      orderBy: { score: "desc" },
      take: 12,
    }),
  ]);

  return {
    positions: positions.map((p) => ({
      id: p.id,
      ticker: p.ticker,
      optionType: p.optionType,
      strike: p.strike,
      daysToExpiration: p.daysToExpiration,
      unrealizedPnl: p.unrealizedPnl,
      quantity: p.quantity,
    })),
    pendingSignals: signals.length,
    topSignals: signals.map((s) => ({
      id: s.id,
      ticker: s.ticker,
      strategyType: s.strategyType,
      score: s.score,
      sentimentSummary: s.sentimentSummary,
    })),
  };
}

export default async function PortfolioPage() {
  const { pendingSignals, positions, topSignals } = await getPipelineData();
  return (
    <IdeaPipelineBoard
      pendingSignals={pendingSignals}
      positions={positions}
      topSignals={topSignals}
    />
  );
}
