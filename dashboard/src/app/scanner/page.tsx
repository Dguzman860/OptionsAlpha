"use client";

import { useRef, useState } from "react";
import { StrategySelector } from "@/components/StrategySelector";
import { OptionsChain } from "@/components/OptionsChain";

export default function ScannerPage() {
  const [strategy, setStrategy] = useState("all");
  const [watchlist, setWatchlist] = useState("AAPL,MSFT,GOOGL,AMZN,NVDA,SPY,QQQ");
  const [scanning, setScanning] = useState(false);
  const [results, setResults] = useState<any>(null);
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const [chain, setChain] = useState<any>(null);
  const [loadingChainTicker, setLoadingChainTicker] = useState<string | null>(null);
  const [chainError, setChainError] = useState<string | null>(null);
  const chainSectionRef = useRef<HTMLDivElement | null>(null);

  async function runScan() {
    setScanning(true);
    setResults(null);
    try {
      const tickers = watchlist.split(",").map((t) => t.trim());
      const allCandidates: any[] = [];

      for (const ticker of tickers) {
        const res = await fetch(
          `/api/trades?action=scan&ticker=${ticker}&strategies=${strategy}`,
        );
        const data = await res.json();
        if (data.candidates) allCandidates.push(...data.candidates);
      }

      allCandidates.sort((a: any, b: any) => (b.score || 0) - (a.score || 0));
      setResults({ total: allCandidates.length, candidates: allCandidates });
    } catch (err) {
      console.error("Scan error:", err);
    } finally {
      setScanning(false);
    }
  }

  async function loadChain(ticker: string) {
    setSelectedTicker(ticker.toUpperCase());
    setLoadingChainTicker(ticker.toUpperCase());
    setChainError(null);
    try {
      const res = await fetch(`/api/trades?action=chain&ticker=${ticker}`);
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.error || "Failed to load options chain");
      }
      setChain(data);
      setTimeout(() => {
        chainSectionRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 0);
    } catch (err) {
      console.error("Chain load error:", err);
      setChain(null);
      setChainError(err instanceof Error ? err.message : "Failed to load options chain");
    } finally {
      setLoadingChainTicker(null);
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Scanner</h1>

      {/* Controls */}
      <div className="rounded-lg border border-border bg-card p-4 space-y-4">
        <div>
          <label className="mb-1 block text-sm text-muted-foreground">
            Watchlist (comma-separated tickers)
          </label>
          <input
            type="text"
            value={watchlist}
            onChange={(e) => setWatchlist(e.target.value)}
            className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
          />
        </div>

        <div>
          <label className="mb-1 block text-sm text-muted-foreground">
            Strategy Filter
          </label>
          <StrategySelector value={strategy} onChange={setStrategy} />
        </div>

        <button
          onClick={runScan}
          disabled={scanning}
          className="rounded-md bg-primary px-6 py-2 text-sm font-medium text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
        >
          {scanning ? "Scanning..." : "Run Scan"}
        </button>
      </div>

      {/* Results */}
      {results && (
        <div className="rounded-lg border border-border bg-card p-4">
          <h2 className="mb-3 text-sm font-medium text-muted-foreground">
            {results.total} Candidates Found
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-xs text-muted-foreground">
                  <th className="px-3 py-2 text-left">Ticker</th>
                  <th className="px-3 py-2 text-left">Strategy</th>
                  <th className="px-3 py-2 text-right">Score</th>
                  <th className="px-3 py-2 text-right">POP</th>
                  <th className="px-3 py-2 text-right">Max Profit</th>
                  <th className="px-3 py-2 text-right">Max Loss</th>
                  <th className="px-3 py-2 text-left">Notes</th>
                  <th className="px-3 py-2 text-center">Chain</th>
                </tr>
              </thead>
              <tbody>
                {results.candidates.map((c: any, i: number) => (
                  <tr
                    key={i}
                    className="border-b border-border/50 transition-colors hover:bg-accent/50"
                  >
                    <td className="px-3 py-2 font-medium">{c.ticker}</td>
                    <td className="px-3 py-2 text-xs">
                      {c.strategy_type?.replace(/_/g, " ")}
                    </td>
                    <td className="px-3 py-2 text-right font-mono font-bold text-primary">
                      {((c.score || 0) * 100).toFixed(0)}
                    </td>
                    <td className="px-3 py-2 text-right font-mono">
                      {c.probability_of_profit
                        ? (c.probability_of_profit * 100).toFixed(1) + "%"
                        : "-"}
                    </td>
                    <td className="px-3 py-2 text-right font-mono text-profit">
                      {c.max_profit != null ? `$${c.max_profit}` : "N/A"}
                    </td>
                    <td className="px-3 py-2 text-right font-mono text-loss">
                      {c.max_loss != null ? `$${c.max_loss}` : "N/A"}
                    </td>
                    <td className="px-3 py-2 text-xs text-muted-foreground max-w-[200px] truncate">
                      {c.notes || ""}
                    </td>
                    <td className="px-3 py-2 text-center">
                      <button
                        type="button"
                        onClick={() => loadChain(c.ticker)}
                        disabled={loadingChainTicker === c.ticker?.toUpperCase()}
                        className="text-xs text-primary hover:underline"
                      >
                        {loadingChainTicker === c.ticker?.toUpperCase() ? "Loading..." : "View"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Options Chain */}
      {chainError && (
        <div className="rounded-lg border border-loss/40 bg-card p-4 text-sm text-loss">
          Unable to load chain for {selectedTicker}: {chainError}
        </div>
      )}

      {chain && selectedTicker && (
        <div ref={chainSectionRef} className="rounded-lg border border-border bg-card p-4">
          <h2 className="mb-3 text-sm font-medium text-muted-foreground">
            Options Chain: {selectedTicker} (Spot: ${chain.underlying_price ?? "N/A"})
          </h2>
          <OptionsChain
            calls={chain.calls || []}
            puts={chain.puts || []}
            spotPrice={chain.underlying_price || 0}
          />
        </div>
      )}
    </div>
  );
}
