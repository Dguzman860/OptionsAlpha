import { prisma } from "@/lib/db";
import { formatCurrency, formatGreek, pnlColor, dteUrgency } from "@/lib/utils";

export const dynamic = "force-dynamic";

export default async function PositionsPage() {
  const positions = await prisma.position.findMany({
    orderBy: { daysToExpiration: "asc" },
  });

  const totalPnl = positions.reduce((s, p) => s + p.unrealizedPnl, 0);
  const totalValue = positions.reduce((s, p) => s + Math.abs(p.marketValue), 0);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Open Positions</h1>
        <div className="flex gap-4 text-sm">
          <span className="text-muted-foreground">
            Total Value:{" "}
            <span className="font-medium text-foreground">
              {formatCurrency(totalValue)}
            </span>
          </span>
          <span className="text-muted-foreground">
            Unrealized P&L:{" "}
            <span className={`font-medium ${pnlColor(totalPnl)}`}>
              {formatCurrency(totalPnl)}
            </span>
          </span>
        </div>
      </div>

      {positions.length === 0 ? (
        <div className="rounded-lg border border-dashed border-border bg-card/50 p-12 text-center text-sm text-muted-foreground">
          No open positions. Execute trades from the Suggestions page to see
          positions here.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-border bg-card">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-xs text-muted-foreground">
                <th className="px-4 py-3 text-left">Ticker</th>
                <th className="px-4 py-3 text-right">Underlying</th>
                <th className="px-4 py-3 text-right">Strike</th>
                <th className="px-4 py-3 text-center">Type</th>
                <th className="px-4 py-3 text-right">Qty</th>
                <th className="px-4 py-3 text-right">Avg Cost</th>
                <th className="px-4 py-3 text-right">Current</th>
                <th className="px-4 py-3 text-right">P&L ($)</th>
                <th className="px-4 py-3 text-right">P&L (%)</th>
                <th className="px-4 py-3 text-right">DTE</th>
                <th className="px-4 py-3 text-right">Delta</th>
                <th className="px-4 py-3 text-right">Theta</th>
                <th className="px-4 py-3 text-right">IV</th>
              </tr>
            </thead>
            <tbody>
              {positions.map((p) => (
                <tr
                  key={p.id}
                  className="border-b border-border/50 transition-colors hover:bg-accent/50"
                >
                  <td className="px-4 py-3 font-medium">{p.ticker}</td>
                  <td className="px-4 py-3 text-right font-mono">
                    {formatCurrency(p.underlyingPrice)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">
                    {p.strike.toFixed(1)}
                  </td>
                  <td className="px-4 py-3 text-center">
                    <span
                      className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${
                        p.optionType === "CALL"
                          ? "bg-blue-500/10 text-blue-400"
                          : "bg-orange-500/10 text-orange-400"
                      }`}
                    >
                      {p.optionType}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">{p.quantity}</td>
                  <td className="px-4 py-3 text-right font-mono">
                    {formatCurrency(p.avgCost)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">
                    {formatCurrency(p.currentPrice)}
                  </td>
                  <td
                    className={`px-4 py-3 text-right font-mono font-medium ${pnlColor(p.unrealizedPnl)}`}
                  >
                    {formatCurrency(p.unrealizedPnl)}
                  </td>
                  <td
                    className={`px-4 py-3 text-right font-mono ${pnlColor(p.unrealizedPnlPct)}`}
                  >
                    {p.unrealizedPnlPct >= 0 ? "+" : ""}
                    {p.unrealizedPnlPct.toFixed(1)}%
                  </td>
                  <td className={`px-4 py-3 text-right font-mono ${dteUrgency(p.daysToExpiration)}`}>
                    {p.daysToExpiration}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">
                    {formatGreek(p.delta, 2)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">
                    {formatGreek(p.theta, 3)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">
                    {p.impliedVolatility != null
                      ? (p.impliedVolatility * 100).toFixed(1) + "%"
                      : "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
