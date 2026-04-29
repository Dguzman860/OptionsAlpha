"use client";

import { useState } from "react";

export default function SettingsPage() {
  const [saving, setSaving] = useState(false);
  const [settings, setSettings] = useState({
    dryRun: true,
    scanInterval: 30,
    maxPositions: 20,
    maxDelta: 500,
    maxGamma: 100,
    maxVega: 1000,
    minCashReserve: 20,
    maxSinglePosition: 5,
    riskPerTrade: 2,
    stopLossPct: 50,
    takeProfitPct: 80,
    dteWarning: 5,
    strategies: [
      "COVERED_CALL",
      "CASH_SECURED_PUT",
      "BULL_PUT_SPREAD",
      "BEAR_CALL_SPREAD",
      "IRON_CONDOR",
    ],
  });

  function updateSetting(key: string, value: any) {
    setSettings((prev) => ({ ...prev, [key]: value }));
  }

  async function saveSettings() {
    setSaving(true);
    try {
      await fetch("/api/trades", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "save_settings", settings }),
      });
    } catch (err) {
      console.error("Save error:", err);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Settings</h1>

      {/* Execution Mode */}
      <Section title="Execution Mode">
        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={settings.dryRun}
              onChange={(e) => updateSetting("dryRun", e.target.checked)}
              className="h-4 w-4 rounded border-border"
            />
            <span>Dry Run Mode (preview only, no live orders)</span>
          </label>
          {!settings.dryRun && (
            <span className="rounded bg-loss/10 px-2 py-0.5 text-xs font-medium text-loss">
              LIVE TRADING ENABLED
            </span>
          )}
        </div>
      </Section>

      {/* Scan Settings */}
      <Section title="Scanner Settings">
        <div className="grid gap-4 md:grid-cols-2">
          <NumberInput
            label="Scan Interval (minutes)"
            value={settings.scanInterval}
            onChange={(v) => updateSetting("scanInterval", v)}
          />
        </div>
      </Section>

      {/* Risk Limits */}
      <Section title="Risk Limits">
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          <NumberInput
            label="Max Positions"
            value={settings.maxPositions}
            onChange={(v) => updateSetting("maxPositions", v)}
          />
          <NumberInput
            label="Max Portfolio Delta"
            value={settings.maxDelta}
            onChange={(v) => updateSetting("maxDelta", v)}
          />
          <NumberInput
            label="Max Portfolio Gamma"
            value={settings.maxGamma}
            onChange={(v) => updateSetting("maxGamma", v)}
          />
          <NumberInput
            label="Max Portfolio Vega"
            value={settings.maxVega}
            onChange={(v) => updateSetting("maxVega", v)}
          />
          <NumberInput
            label="Min Cash Reserve (%)"
            value={settings.minCashReserve}
            onChange={(v) => updateSetting("minCashReserve", v)}
          />
          <NumberInput
            label="Max Single Position (%)"
            value={settings.maxSinglePosition}
            onChange={(v) => updateSetting("maxSinglePosition", v)}
          />
          <NumberInput
            label="Risk Per Trade (%)"
            value={settings.riskPerTrade}
            onChange={(v) => updateSetting("riskPerTrade", v)}
          />
        </div>
      </Section>

      {/* Monitor Settings */}
      <Section title="Monitor Alerts">
        <div className="grid gap-4 md:grid-cols-3">
          <NumberInput
            label="Stop Loss Threshold (%)"
            value={settings.stopLossPct}
            onChange={(v) => updateSetting("stopLossPct", v)}
          />
          <NumberInput
            label="Take Profit Target (%)"
            value={settings.takeProfitPct}
            onChange={(v) => updateSetting("takeProfitPct", v)}
          />
          <NumberInput
            label="DTE Expiration Warning (days)"
            value={settings.dteWarning}
            onChange={(v) => updateSetting("dteWarning", v)}
          />
        </div>
      </Section>

      {/* Save */}
      <div className="flex justify-end">
        <button
          onClick={saveSettings}
          disabled={saving}
          className="rounded-md bg-primary px-6 py-2 text-sm font-medium text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save Settings"}
        </button>
      </div>
    </div>
  );
}

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <h2 className="mb-4 text-sm font-medium text-muted-foreground">
        {title}
      </h2>
      {children}
    </div>
  );
}

function NumberInput({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
}) {
  return (
    <div>
      <label className="mb-1 block text-xs text-muted-foreground">
        {label}
      </label>
      <input
        type="number"
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm font-mono focus:outline-none focus:ring-1 focus:ring-primary"
      />
    </div>
  );
}
