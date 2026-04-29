import { prisma } from "@/lib/db";
import { RiskGauge } from "@/components/RiskGauge";

export const dynamic = "force-dynamic";

export default async function RiskPage() {
  const latestRisk = await prisma.riskSnapshot.findFirst({
    orderBy: { createdAt: "desc" },
  });

  const recentSnapshots = await prisma.riskSnapshot.findMany({
    orderBy: { createdAt: "desc" },
    take: 20,
  });

  const violations = (latestRisk?.violations as any[]) || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Risk Dashboard</h1>
        {latestRisk && (
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-medium ${
              latestRisk.canTrade
                ? "bg-profit/10 text-profit"
                : "bg-loss/10 text-loss"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${latestRisk.canTrade ? "bg-profit" : "bg-loss"}`}
            />
            {latestRisk.canTrade ? "Trading Allowed" : "Trading Blocked"}
          </span>
        )}
      </div>

      {/* Risk Gauges */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <RiskGauge
          label="Net Delta"
          current={latestRisk?.netDelta ?? 0}
          limit={500}
        />
        <RiskGauge
          label="Net Gamma"
          current={latestRisk?.netGamma ?? 0}
          limit={100}
        />
        <RiskGauge
          label="Net Theta"
          current={latestRisk?.netTheta ?? 0}
          limit={200}
        />
        <RiskGauge
          label="Net Vega"
          current={latestRisk?.netVega ?? 0}
          limit={1000}
        />
        <RiskGauge
          label="Position Count"
          current={latestRisk?.positionCount ?? 0}
          limit={20}
        />
        <RiskGauge
          label="Cash Reserve %"
          current={(latestRisk?.cashReservePct ?? 0) * 100}
          limit={20}
          unit="%"
          invert={true}
        />
      </div>

      {/* Violations */}
      <div className="rounded-lg border border-border bg-card p-4">
        <h2 className="mb-3 text-sm font-medium text-muted-foreground">
          Active Violations ({violations.length})
        </h2>
        {violations.length === 0 ? (
          <p className="text-sm text-profit">
            No risk limit violations. All clear.
          </p>
        ) : (
          <div className="space-y-2">
            {violations.map((v: any, i: number) => (
              <div
                key={i}
                className={`rounded-md border px-4 py-3 text-sm ${
                  v.severity === "HIGH"
                    ? "border-loss/30 bg-loss/5 text-loss"
                    : v.severity === "MEDIUM"
                      ? "border-yellow-500/30 bg-yellow-500/5 text-yellow-500"
                      : "border-border bg-secondary/50 text-muted-foreground"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium">
                    {v.rule?.replace(/_/g, " ").toUpperCase()}
                  </span>
                  <span className="text-xs">{v.severity}</span>
                </div>
                <p className="mt-1 text-xs opacity-80">
                  {v.message || `Current: ${v.current}, Limit: ${v.limit}`}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Snapshot History */}
      <div className="rounded-lg border border-border bg-card p-4">
        <h2 className="mb-3 text-sm font-medium text-muted-foreground">
          Risk Snapshot History
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border text-muted-foreground">
                <th className="px-3 py-2 text-left">Time</th>
                <th className="px-3 py-2 text-right">Delta</th>
                <th className="px-3 py-2 text-right">Gamma</th>
                <th className="px-3 py-2 text-right">Theta</th>
                <th className="px-3 py-2 text-right">Vega</th>
                <th className="px-3 py-2 text-right">Positions</th>
                <th className="px-3 py-2 text-right">P&L</th>
                <th className="px-3 py-2 text-center">Status</th>
              </tr>
            </thead>
            <tbody>
              {recentSnapshots.map((s) => (
                <tr
                  key={s.id}
                  className="border-b border-border/50 hover:bg-accent/50"
                >
                  <td className="px-3 py-1.5">
                    {s.createdAt.toLocaleString()}
                  </td>
                  <td className="px-3 py-1.5 text-right font-mono">
                    {s.netDelta.toFixed(1)}
                  </td>
                  <td className="px-3 py-1.5 text-right font-mono">
                    {s.netGamma.toFixed(1)}
                  </td>
                  <td className="px-3 py-1.5 text-right font-mono">
                    {s.netTheta.toFixed(1)}
                  </td>
                  <td className="px-3 py-1.5 text-right font-mono">
                    {s.netVega.toFixed(1)}
                  </td>
                  <td className="px-3 py-1.5 text-right">
                    {s.positionCount}
                  </td>
                  <td className="px-3 py-1.5 text-right font-mono">
                    ${s.totalUnrealizedPnl.toFixed(0)}
                  </td>
                  <td className="px-3 py-1.5 text-center">
                    <span
                      className={`text-xs ${s.canTrade ? "text-profit" : "text-loss"}`}
                    >
                      {s.canTrade ? "OK" : "BLOCKED"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
