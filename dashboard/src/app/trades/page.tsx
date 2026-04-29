import { prisma } from "@/lib/db";
import { formatCurrency, pnlColor } from "@/lib/utils";

export const dynamic = "force-dynamic";

export default async function TradesPage() {
  const trades = await prisma.trade.findMany({
    orderBy: { createdAt: "desc" },
    take: 100,
  });

  const filled = trades.filter((t) => t.status === "FILLED");
  const totalRealized = filled.reduce((s, t) => s + (t.realizedPnl ?? 0), 0);
  const winCount = filled.filter((t) => (t.realizedPnl ?? 0) > 0).length;
  const winRate = filled.length > 0 ? ((winCount / filled.length) * 100).toFixed(1) : "0";

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Trade History</h1>

      {/* Stats */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard label="Total Trades" value={trades.length.toString()} />
        <StatCard label="Filled" value={filled.length.toString()} />
        <StatCard
          label="Win Rate"
          value={`${winRate}%`}
          valueClass={Number(winRate) >= 50 ? "text-profit" : "text-loss"}
        />
        <StatCard
          label="Realized P&L"
          value={formatCurrency(totalRealized)}
          valueClass={pnlColor(totalRealized)}
        />
      </div>

      {/* Trades Table */}
      <div className="overflow-x-auto rounded-lg border border-border bg-card">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border text-xs text-muted-foreground">
              <th className="px-4 py-3 text-left">Date</th>
              <th className="px-4 py-3 text-left">Ticker</th>
              <th className="px-4 py-3 text-left">Strategy</th>
              <th className="px-4 py-3 text-center">Status</th>
              <th className="px-4 py-3 text-right">Entry</th>
              <th className="px-4 py-3 text-right">Exit</th>
              <th className="px-4 py-3 text-right">P&L</th>
              <th className="px-4 py-3 text-center">Dry Run</th>
              <th className="px-4 py-3 text-left">Notes</th>
            </tr>
          </thead>
          <tbody>
            {trades.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-4 py-8 text-center text-muted-foreground">
                  No trades recorded yet
                </td>
              </tr>
            ) : (
              trades.map((t) => (
                <tr
                  key={t.id}
                  className="border-b border-border/50 transition-colors hover:bg-accent/50"
                >
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    {t.createdAt.toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3 font-medium">{t.ticker}</td>
                  <td className="px-4 py-3 text-xs">
                    {t.strategyType.replace(/_/g, " ")}
                  </td>
                  <td className="px-4 py-3 text-center">
                    <StatusBadge status={t.status} />
                  </td>
                  <td className="px-4 py-3 text-right font-mono">
                    {t.entryPrice != null ? formatCurrency(t.entryPrice) : "-"}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">
                    {t.exitPrice != null ? formatCurrency(t.exitPrice) : "-"}
                  </td>
                  <td
                    className={`px-4 py-3 text-right font-mono font-medium ${pnlColor(t.realizedPnl ?? 0)}`}
                  >
                    {t.realizedPnl != null ? formatCurrency(t.realizedPnl) : "-"}
                  </td>
                  <td className="px-4 py-3 text-center">
                    {t.dryRun ? (
                      <span className="text-xs text-yellow-500">DRY</span>
                    ) : (
                      <span className="text-xs text-profit">LIVE</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-muted-foreground max-w-[200px] truncate">
                    {t.notes || ""}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  valueClass = "",
}: {
  label: string;
  value: string;
  valueClass?: string;
}) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className={`mt-1 text-2xl font-bold ${valueClass}`}>{value}</div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    FILLED: "bg-profit/10 text-profit",
    SUBMITTED: "bg-blue-500/10 text-blue-400",
    PREVIEWED: "bg-yellow-500/10 text-yellow-500",
    CANCELLED: "bg-muted text-muted-foreground",
    REJECTED: "bg-loss/10 text-loss",
    PENDING: "bg-muted text-muted-foreground",
  };

  return (
    <span
      className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${colors[status] || colors.PENDING}`}
    >
      {status}
    </span>
  );
}
