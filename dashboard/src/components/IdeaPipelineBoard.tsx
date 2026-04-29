"use client";

import { useMemo, useState } from "react";
import { Bell, Compass, Newspaper, Sparkles } from "lucide-react";

type NewsArticle = {
  title: string;
  link: string;
  source: string;
  publishedAt: string;
  rationale: string;
};

type StrategyIdea = {
  name: string;
  fit: "high" | "medium";
  dte: string;
  rationale: string;
};

type StrategyCandidate = {
  ticker: string;
  strategy_type?: string;
  score?: number;
  probability_of_profit?: number | null;
  max_profit?: number | null;
  max_loss?: number | null;
  notes?: string | null;
};

type RankedCandidate = StrategyCandidate & {
  rankScore: number;
};

type PositionRow = {
  id: string;
  ticker: string;
  optionType: string;
  strike: number;
  daysToExpiration: number;
  unrealizedPnl: number;
  quantity: number;
};

type SignalRow = {
  id: string;
  ticker: string;
  strategyType: string;
  score: number;
  sentimentSummary: string | null;
};

interface IdeaPipelineBoardProps {
  pendingSignals: number;
  positions: PositionRow[];
  topSignals: SignalRow[];
}

const UNIVERSE_OPTIONS = [
  { value: "single-stocks", label: "Single Stocks" },
  { value: "etfs", label: "ETFs / Index" },
  { value: "commodities", label: "Commodities" },
  { value: "mixed", label: "Mixed Basket" },
];

export function IdeaPipelineBoard({
  pendingSignals,
  positions,
  topSignals,
}: IdeaPipelineBoardProps) {
  const [universe, setUniverse] = useState("single-stocks");
  const [objective, setObjective] = useState("income");
  const [marketView, setMarketView] = useState("bullish");
  const [timeframe, setTimeframe] = useState("30-60");
  const [tickers, setTickers] = useState("AAPL,MSFT,NVDA,SPY");

  const [articles, setArticles] = useState<NewsArticle[]>([]);
  const [loadingResearch, setLoadingResearch] = useState(false);
  const [researchError, setResearchError] = useState<string | null>(null);
  const [loadingSuggestions, setLoadingSuggestions] = useState(false);
  const [suggestionsError, setSuggestionsError] = useState<string | null>(null);
  const [liveCandidates, setLiveCandidates] = useState<RankedCandidate[]>([]);
  const [lastSuggestionsRun, setLastSuggestionsRun] = useState<string | null>(null);

  const [alertsSaving, setAlertsSaving] = useState(false);
  const [alertsSavedAt, setAlertsSavedAt] = useState<string | null>(null);
  const [alertsError, setAlertsError] = useState<string | null>(null);
  const [alertProfile, setAlertProfile] = useState({
    stopLossPct: 35,
    takeProfitPct: 65,
    dteWarning: 7,
  });

  const normalizedTickers = useMemo(
    () =>
      tickers
        .split(",")
        .map((t) => t.trim().toUpperCase())
        .filter(Boolean),
    [tickers],
  );

  const strategyIdeas = useMemo(
    () => buildStrategyIdeas({ objective, marketView, timeframe }),
    [objective, marketView, timeframe],
  );

  async function runResearch() {
    setLoadingResearch(true);
    setResearchError(null);
    try {
      const query = `${universe} ${normalizedTickers.join(" ")} options market`;
      const res = await fetch(`/api/research?query=${encodeURIComponent(query)}`);
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.error || "Unable to fetch latest research");
      }
      setArticles((data.articles || []) as NewsArticle[]);
    } catch (error) {
      setArticles([]);
      setResearchError(
        error instanceof Error ? error.message : "Unable to fetch latest research",
      );
    } finally {
      setLoadingResearch(false);
    }
  }

  async function saveAlertProfile() {
    setAlertsSaving(true);
    setAlertsError(null);
    try {
      const payload = {
        action: "save_settings",
        settings: {
          alertProfile: {
            ...alertProfile,
            universe,
            objective,
            marketView,
            timeframe,
            watchlist: normalizedTickers,
          },
        },
      };

      const res = await fetch("/api/trades", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        throw new Error("Unable to save alert profile");
      }
      setAlertsSavedAt(new Date().toLocaleTimeString());
    } catch (error) {
      setAlertsError(error instanceof Error ? error.message : "Unable to save alerts");
    } finally {
      setAlertsSaving(false);
    }
  }

  async function runLiveSuggestions() {
    if (normalizedTickers.length === 0) {
      setSuggestionsError("Add at least one ticker to generate live suggestions.");
      setLiveCandidates([]);
      return;
    }

    setLoadingSuggestions(true);
    setSuggestionsError(null);
    try {
      const responses = await Promise.allSettled(
        normalizedTickers.map(async (ticker) => {
          const res = await fetch(
            `/api/trades?action=scan&ticker=${encodeURIComponent(ticker)}&strategies=all`,
          );
          const data = await res.json();
          if (!res.ok) {
            throw new Error(data?.error || `Scan failed for ${ticker}`);
          }
          return (data?.candidates || []) as StrategyCandidate[];
        }),
      );

      const merged = responses
        .flatMap((entry) => (entry.status === "fulfilled" ? entry.value : []))
        .map((candidate) =>
          applyRankingAdjustments(candidate, {
            objective,
            marketView,
            timeframe,
          }),
        )
        .sort((a, b) => b.rankScore - a.rankScore)
        .slice(0, 12);

      if (merged.length === 0) {
        setSuggestionsError(
          "No live candidates were returned by the scanner for the current watchlist.",
        );
      }

      setLiveCandidates(merged);
      setLastSuggestionsRun(new Date().toLocaleTimeString());
    } catch (error) {
      setLiveCandidates([]);
      setSuggestionsError(
        error instanceof Error ? error.message : "Unable to generate live suggestions",
      );
    } finally {
      setLoadingSuggestions(false);
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-border bg-card p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs uppercase tracking-wide text-muted-foreground">
              Robinhood-style options workflow
            </p>
            <h1 className="mt-1 text-2xl font-semibold">
              Idea to Position Dashboard
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              Move from thesis to options contract candidates in four steps.
            </p>
          </div>
          <div className="rounded-lg bg-secondary px-4 py-3 text-right">
            <p className="text-xs text-muted-foreground">Pending Suggestions</p>
            <p className="text-2xl font-bold text-primary">{pendingSignals}</p>
          </div>
        </div>
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        <StepCard
          step="1"
          title="Define what we are looking for"
          icon={<Compass className="h-4 w-4" />}
        >
          <div className="grid gap-3 md:grid-cols-2">
            <SelectField
              label="Universe"
              value={universe}
              onChange={setUniverse}
              options={UNIVERSE_OPTIONS}
            />
            <SelectField
              label="Desired outcome"
              value={objective}
              onChange={setObjective}
              options={[
                { value: "income", label: "Income generation" },
                { value: "growth", label: "Directional growth" },
                { value: "hedge", label: "Portfolio hedge" },
              ]}
            />
            <SelectField
              label="Market view"
              value={marketView}
              onChange={setMarketView}
              options={[
                { value: "bullish", label: "Bullish trend" },
                { value: "bearish", label: "Bearish trend" },
                { value: "neutral", label: "Range / neutral" },
                { value: "high-vol", label: "High volatility event" },
              ]}
            />
            <SelectField
              label="Timeframe"
              value={timeframe}
              onChange={setTimeframe}
              options={[
                { value: "7-21", label: "7-21 DTE" },
                { value: "30-60", label: "30-60 DTE" },
                { value: "60-120", label: "60-120 DTE" },
              ]}
            />
          </div>
          <div className="mt-3">
            <label className="mb-1 block text-xs text-muted-foreground">
              Tickers / symbols (comma-separated)
            </label>
            <input
              value={tickers}
              onChange={(e) => setTickers(e.target.value)}
              className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
            />
          </div>
        </StepCard>

        <StepCard
          step="2"
          title="Research latest internet news and talks"
          icon={<Newspaper className="h-4 w-4" />}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-muted-foreground">
              Pull fresh market headlines and prioritize the best context for your thesis.
            </p>
            <button
              onClick={runResearch}
              disabled={loadingResearch}
              className="rounded-md bg-primary px-4 py-2 text-xs font-medium text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {loadingResearch ? "Researching..." : "Refresh Research"}
            </button>
          </div>
          {researchError && (
            <p className="mt-3 rounded-md bg-loss/10 px-3 py-2 text-xs text-loss">
              {researchError}
            </p>
          )}
          <div className="mt-3 space-y-2">
            {articles.length === 0 ? (
              <p className="text-xs text-muted-foreground">
                No research loaded yet. Use Refresh Research to fetch recent articles.
              </p>
            ) : (
              articles.slice(0, 5).map((a) => (
                <a
                  key={a.link}
                  href={a.link}
                  target="_blank"
                  rel="noreferrer"
                  className="block rounded-md border border-border bg-secondary/40 px-3 py-2 transition-colors hover:bg-accent/80"
                >
                  <p className="text-sm font-medium">{a.title}</p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {a.source} - {a.publishedAt}
                  </p>
                  <p className="mt-1 text-xs text-primary">{a.rationale}</p>
                </a>
              ))
            )}
          </div>
        </StepCard>
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        <StepCard
          step="3"
          title="Suggest options-chain strategies"
          icon={<Sparkles className="h-4 w-4" />}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-muted-foreground">
              Pull live scanner candidates and rank them by your current thesis.
            </p>
            <button
              onClick={runLiveSuggestions}
              disabled={loadingSuggestions}
              className="rounded-md bg-primary px-4 py-2 text-xs font-medium text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {loadingSuggestions ? "Generating..." : "Generate Live Suggestions"}
            </button>
          </div>
          <div className="mt-3 grid gap-2">
            {strategyIdeas.map((idea) => (
              <div
                key={idea.name}
                className="rounded-md border border-border bg-secondary/40 px-3 py-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold">{idea.name}</p>
                  <span
                    className={`rounded px-2 py-0.5 text-[10px] font-semibold uppercase ${
                      idea.fit === "high"
                        ? "bg-profit/15 text-profit"
                        : "bg-yellow-500/15 text-yellow-400"
                    }`}
                  >
                    {idea.fit} fit
                  </span>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  Target tenor: {idea.dte}
                </p>
                <p className="mt-1 text-xs">{idea.rationale}</p>
              </div>
            ))}
          </div>
          {lastSuggestionsRun && (
            <p className="mt-3 text-xs text-muted-foreground">
              Last live run: {lastSuggestionsRun}
            </p>
          )}
          {suggestionsError && (
            <p className="mt-3 rounded-md bg-loss/10 px-3 py-2 text-xs text-loss">
              {suggestionsError}
            </p>
          )}

          <div className="mt-3 overflow-x-auto rounded-md border border-border bg-background/50">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border text-muted-foreground">
                  <th className="px-2 py-2 text-left">Ticker</th>
                  <th className="px-2 py-2 text-left">Strategy</th>
                  <th className="px-2 py-2 text-right">Fit Score</th>
                  <th className="px-2 py-2 text-right">POP</th>
                  <th className="px-2 py-2 text-right">Max Profit</th>
                  <th className="px-2 py-2 text-right">Max Loss</th>
                </tr>
              </thead>
              <tbody>
                {liveCandidates.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-2 py-3 text-center text-muted-foreground">
                      Run Generate Live Suggestions to load ranked contract ideas.
                    </td>
                  </tr>
                ) : (
                  liveCandidates.map((candidate, index) => (
                    <tr key={`${candidate.ticker}-${candidate.strategy_type}-${index}`} className="border-b border-border/60">
                      <td className="px-2 py-2 font-medium">{candidate.ticker}</td>
                      <td className="px-2 py-2">
                        {formatStrategyName(candidate.strategy_type || "CUSTOM")}
                      </td>
                      <td className="px-2 py-2 text-right font-mono text-primary">
                        {(candidate.rankScore * 100).toFixed(0)}
                      </td>
                      <td className="px-2 py-2 text-right font-mono">
                        {candidate.probability_of_profit != null
                          ? `${(candidate.probability_of_profit * 100).toFixed(1)}%`
                          : "-"}
                      </td>
                      <td className="px-2 py-2 text-right font-mono text-profit">
                        {candidate.max_profit != null
                          ? formatCompactUsd(candidate.max_profit)
                          : "-"}
                      </td>
                      <td className="px-2 py-2 text-right font-mono text-loss">
                        {candidate.max_loss != null ? formatCompactUsd(candidate.max_loss) : "-"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {topSignals.length > 0 && (
            <div className="mt-3 rounded-md border border-border bg-background/60 px-3 py-2 text-xs text-muted-foreground">
              Existing pending ideas in pipeline: {topSignals.length}
            </div>
          )}
        </StepCard>

        <StepCard
          step="4"
          title="Set alerts and track selected positions"
          icon={<Bell className="h-4 w-4" />}
        >
          <div className="grid gap-3 sm:grid-cols-3">
            <NumberField
              label="Stop Loss %"
              value={alertProfile.stopLossPct}
              onChange={(value) =>
                setAlertProfile((prev) => ({ ...prev, stopLossPct: value }))
              }
            />
            <NumberField
              label="Take Profit %"
              value={alertProfile.takeProfitPct}
              onChange={(value) =>
                setAlertProfile((prev) => ({ ...prev, takeProfitPct: value }))
              }
            />
            <NumberField
              label="DTE Warning"
              value={alertProfile.dteWarning}
              onChange={(value) =>
                setAlertProfile((prev) => ({ ...prev, dteWarning: value }))
              }
            />
          </div>
          <div className="mt-3 flex items-center gap-3">
            <button
              onClick={saveAlertProfile}
              disabled={alertsSaving}
              className="rounded-md bg-primary px-4 py-2 text-xs font-medium text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {alertsSaving ? "Saving..." : "Save Alert Profile"}
            </button>
            {alertsSavedAt && (
              <span className="text-xs text-muted-foreground">
                Saved at {alertsSavedAt}
              </span>
            )}
          </div>
          {alertsError && (
            <p className="mt-2 rounded-md bg-loss/10 px-3 py-2 text-xs text-loss">
              {alertsError}
            </p>
          )}

          <div className="mt-4 space-y-2">
            {positions.length === 0 ? (
              <p className="text-xs text-muted-foreground">
                No active positions yet. Approved contracts will appear here.
              </p>
            ) : (
              positions.slice(0, 6).map((p) => (
                <div
                  key={p.id}
                  className="flex items-center justify-between rounded-md border border-border bg-secondary/30 px-3 py-2 text-xs"
                >
                  <div>
                    <p className="font-semibold">
                      {p.ticker} {p.optionType} {p.strike.toFixed(1)}
                    </p>
                    <p className="text-muted-foreground">
                      Qty {p.quantity} - {p.daysToExpiration} DTE
                    </p>
                  </div>
                  <span
                    className={
                      p.unrealizedPnl >= 0 ? "text-profit font-medium" : "text-loss font-medium"
                    }
                  >
                    {formatCurrency(p.unrealizedPnl)}
                  </span>
                </div>
              ))
            )}
          </div>
        </StepCard>
      </section>
    </div>
  );
}

function StepCard({
  step,
  title,
  icon,
  children,
}: {
  step: string;
  title: string;
  icon: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className="rounded-xl border border-border bg-card p-4">
      <div className="mb-3 flex items-center gap-2">
        <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-primary/20 text-xs font-bold text-primary">
          {step}
        </span>
        <span className="text-primary">{icon}</span>
        <h2 className="text-sm font-semibold">{title}</h2>
      </div>
      {children}
    </section>
  );
}

function SelectField({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <div>
      <label className="mb-1 block text-xs text-muted-foreground">{label}</label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}

function NumberField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
}) {
  return (
    <div>
      <label className="mb-1 block text-xs text-muted-foreground">{label}</label>
      <input
        type="number"
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm font-mono focus:outline-none focus:ring-1 focus:ring-primary"
      />
    </div>
  );
}

function buildStrategyIdeas({
  objective,
  marketView,
  timeframe,
}: {
  objective: string;
  marketView: string;
  timeframe: string;
}): StrategyIdea[] {
  const dteLabel =
    timeframe === "7-21" ? "7-21 DTE" : timeframe === "30-60" ? "30-60 DTE" : "60-120 DTE";

  if (objective === "income") {
    return [
      {
        name: "Cash-Secured Put",
        fit: "high",
        dte: dteLabel,
        rationale:
          "Collect premium while defining a lower entry level for quality names.",
      },
      {
        name: "Covered Call",
        fit: "high",
        dte: dteLabel,
        rationale:
          "Monetize existing shares in neutral-to-slightly-bullish environments.",
      },
      {
        name: "Iron Condor",
        fit: marketView === "neutral" ? "high" : "medium",
        dte: dteLabel,
        rationale:
          "Premium-focused structure that performs best when price stays in a range.",
      },
    ];
  }

  if (objective === "hedge") {
    return [
      {
        name: "Bear Put Spread",
        fit: marketView === "bearish" ? "high" : "medium",
        dte: dteLabel,
        rationale: "Defines downside hedge cost with limited risk and known max payoff.",
      },
      {
        name: "Protective Put",
        fit: "high",
        dte: dteLabel,
        rationale: "Portfolio insurance during elevated event or earnings risk windows.",
      },
      {
        name: "Bear Call Spread",
        fit: "medium",
        dte: dteLabel,
        rationale:
          "Credit hedge in weak uptrends where upside appears capped near resistance.",
      },
    ];
  }

  return [
    {
      name: "Bull Call Spread",
      fit: marketView === "bullish" ? "high" : "medium",
      dte: dteLabel,
      rationale: "Directional upside with capped debit and better capital efficiency.",
    },
    {
      name: "LEAPS Call",
      fit: timeframe === "60-120" ? "high" : "medium",
      dte: dteLabel,
      rationale:
        "Longer duration convex exposure for high-conviction bullish scenarios.",
    },
    {
      name: "Bull Put Spread",
      fit: "medium",
      dte: dteLabel,
      rationale:
        "Income plus bullish bias when implied volatility remains elevated.",
    },
  ];
}

function formatCurrency(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(value);
}

function formatCompactUsd(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

function formatStrategyName(value: string) {
  return value.replace(/_/g, " ");
}

function applyRankingAdjustments(
  candidate: StrategyCandidate,
  context: { objective: string; marketView: string; timeframe: string },
): RankedCandidate {
  const baseScore = candidate.score ?? 0;
  const strategy = candidate.strategy_type || "CUSTOM";
  const objectiveBoost = getObjectiveBoost(strategy, context.objective);
  const marketBoost = getMarketBoost(strategy, context.marketView);
  const timeframeBoost = getTimeframeBoost(strategy, context.timeframe);
  const popBoost = (candidate.probability_of_profit ?? 0) * 0.1;

  return {
    ...candidate,
    rankScore: baseScore + objectiveBoost + marketBoost + timeframeBoost + popBoost,
  };
}

function getObjectiveBoost(strategy: string, objective: string) {
  const objectiveMap: Record<string, string[]> = {
    income: ["CASH_SECURED_PUT", "COVERED_CALL", "IRON_CONDOR", "BULL_PUT_SPREAD"],
    growth: ["BULL_CALL_SPREAD", "LEAP", "STRADDLE", "STRANGLE"],
    hedge: ["BEAR_PUT_SPREAD", "BEAR_CALL_SPREAD", "STRADDLE", "STRANGLE"],
  };

  return objectiveMap[objective]?.includes(strategy) ? 0.18 : 0;
}

function getMarketBoost(strategy: string, marketView: string) {
  const marketMap: Record<string, string[]> = {
    bullish: ["BULL_CALL_SPREAD", "CASH_SECURED_PUT", "BULL_PUT_SPREAD", "LEAP"],
    bearish: ["BEAR_PUT_SPREAD", "BEAR_CALL_SPREAD", "STRANGLE"],
    neutral: ["IRON_CONDOR", "STRADDLE", "STRANGLE", "COVERED_CALL"],
    "high-vol": ["STRADDLE", "STRANGLE", "IRON_CONDOR"],
  };

  return marketMap[marketView]?.includes(strategy) ? 0.12 : 0;
}

function getTimeframeBoost(strategy: string, timeframe: string) {
  if (timeframe === "60-120") {
    return strategy === "LEAP" ? 0.12 : 0;
  }
  if (timeframe === "7-21") {
    return ["IRON_CONDOR", "BULL_PUT_SPREAD", "BEAR_CALL_SPREAD"].includes(strategy)
      ? 0.1
      : 0;
  }
  return ["CASH_SECURED_PUT", "BULL_CALL_SPREAD", "BEAR_PUT_SPREAD"].includes(strategy)
    ? 0.08
    : 0;
}
