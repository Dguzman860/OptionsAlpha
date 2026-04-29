"use client";

import { cn, formatGreek } from "@/lib/utils";

interface ChainRow {
  strike?: number;
  bid?: number;
  ask?: number;
  last?: number;
  volume?: number;
  oi?: number;
  iv?: number;
  delta?: number;
}

interface OptionsChainProps {
  calls: ChainRow[];
  puts: ChainRow[];
  spotPrice: number;
}

export function OptionsChain({ calls, puts, spotPrice }: OptionsChainProps) {
  const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
  const fmt = (v: unknown, decimals = 2) => (isNum(v) ? v.toFixed(decimals) : "-");
  const fmtIv = (v: unknown) => (isNum(v) ? `${(v * 100).toFixed(1)}%` : "-");

  const strikes = Array.from(
    new Set([...calls.map((c) => c.strike), ...puts.map((p) => p.strike)].filter(isNum)),
  ).sort((a, b) => a - b);

  const callMap = new Map(calls.map((c) => [c.strike, c]));
  const putMap = new Map(puts.map((p) => [p.strike, p]));

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border text-muted-foreground">
            <th className="px-2 py-1.5 text-right">IV</th>
            <th className="px-2 py-1.5 text-right">Delta</th>
            <th className="px-2 py-1.5 text-right">Vol</th>
            <th className="px-2 py-1.5 text-right">Bid</th>
            <th className="px-2 py-1.5 text-right">Ask</th>
            <th className="px-2 py-1.5 text-center font-bold text-foreground">
              Strike
            </th>
            <th className="px-2 py-1.5 text-left">Bid</th>
            <th className="px-2 py-1.5 text-left">Ask</th>
            <th className="px-2 py-1.5 text-left">Vol</th>
            <th className="px-2 py-1.5 text-left">Delta</th>
            <th className="px-2 py-1.5 text-left">IV</th>
          </tr>
        </thead>
        <tbody>
          {strikes.map((strike) => {
            const call = callMap.get(strike);
            const put = putMap.get(strike);
            const isATM = Math.abs(strike - spotPrice) < spotPrice * 0.01;

            return (
              <tr
                key={strike}
                className={cn(
                  "border-b border-border/50 transition-colors hover:bg-accent/50",
                  isATM && "bg-primary/5 font-medium",
                )}
              >
                <td className="px-2 py-1 text-right font-mono">
                  {fmtIv(call?.iv)}
                </td>
                <td className="px-2 py-1 text-right font-mono">
                  {isNum(call?.delta) ? formatGreek(call.delta, 2) : "-"}
                </td>
                <td className="px-2 py-1 text-right font-mono">
                  {call?.volume ?? "-"}
                </td>
                <td className="px-2 py-1 text-right font-mono text-profit">
                  {fmt(call?.bid, 2)}
                </td>
                <td className="px-2 py-1 text-right font-mono text-loss">
                  {fmt(call?.ask, 2)}
                </td>
                <td
                  className={cn(
                    "px-2 py-1 text-center font-mono font-bold",
                    isATM ? "text-primary" : "text-foreground",
                  )}
                >
                  {fmt(strike, 1)}
                </td>
                <td className="px-2 py-1 font-mono text-profit">
                  {fmt(put?.bid, 2)}
                </td>
                <td className="px-2 py-1 font-mono text-loss">
                  {fmt(put?.ask, 2)}
                </td>
                <td className="px-2 py-1 font-mono">{put?.volume ?? "-"}</td>
                <td className="px-2 py-1 font-mono">
                  {isNum(put?.delta) ? formatGreek(put.delta, 2) : "-"}
                </td>
                <td className="px-2 py-1 font-mono">
                  {fmtIv(put?.iv)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
