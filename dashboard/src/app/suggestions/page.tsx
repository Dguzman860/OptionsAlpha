import { prisma } from "@/lib/db";
import { TradeCard } from "@/components/TradeCard";
import { SuggestionActions } from "./actions";

export const dynamic = "force-dynamic";

export default async function SuggestionsPage() {
  const signals = await prisma.signal.findMany({
    where: { status: "PENDING" },
    orderBy: { score: "desc" },
  });

  const recentApproved = await prisma.signal.findMany({
    where: { status: { in: ["APPROVED", "EXECUTED"] } },
    orderBy: { updatedAt: "desc" },
    take: 10,
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Trade Suggestions</h1>

      {/* Pending Suggestions */}
      <div>
        <h2 className="mb-3 text-sm font-medium text-muted-foreground">
          Pending Approval ({signals.length})
        </h2>
        {signals.length === 0 ? (
          <div className="rounded-lg border border-dashed border-border bg-card/50 p-8 text-center text-sm text-muted-foreground">
            No pending suggestions. Run the scanner pipeline to generate new
            trade ideas.
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {signals.map((s) => (
              <SuggestionActions key={s.id} signal={s} />
            ))}
          </div>
        )}
      </div>

      {/* Recently Approved */}
      <div>
        <h2 className="mb-3 text-sm font-medium text-muted-foreground">
          Recently Approved / Executed
        </h2>
        {recentApproved.length === 0 ? (
          <p className="text-sm text-muted-foreground">None yet</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {recentApproved.map((s) => (
              <TradeCard
                key={s.id}
                ticker={s.ticker}
                strategyType={s.strategyType}
                legs={JSON.stringify(s.legs)}
                score={s.score}
                maxProfit={s.maxProfit}
                maxLoss={s.maxLoss}
                probabilityOfProfit={s.probabilityOfProfit}
                sentimentSummary={s.sentimentSummary}
                status={s.status}
                notes={s.notes}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
