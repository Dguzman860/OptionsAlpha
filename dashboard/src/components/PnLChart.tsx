"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatCurrency } from "@/lib/utils";

interface PnLChartProps {
  data: { date: string; pnl: number }[];
  height?: number;
}

export function PnLChart({ data, height = 300 }: PnLChartProps) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="pnlGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="hsl(217, 91%, 60%)" stopOpacity={0.3} />
            <stop offset="100%" stopColor="hsl(217, 91%, 60%)" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid
          strokeDasharray="3 3"
          stroke="hsl(0, 0%, 14.9%)"
          vertical={false}
        />
        <XAxis
          dataKey="date"
          tick={{ fill: "hsl(0, 0%, 63.9%)", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <YAxis
          tick={{ fill: "hsl(0, 0%, 63.9%)", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
          tickFormatter={(v) => formatCurrency(v)}
        />
        <Tooltip
          contentStyle={{
            background: "hsl(0, 0%, 6%)",
            border: "1px solid hsl(0, 0%, 14.9%)",
            borderRadius: "0.5rem",
            color: "hsl(0, 0%, 98%)",
          }}
          formatter={(value: number) => [formatCurrency(value), "P&L"]}
        />
        <Area
          type="monotone"
          dataKey="pnl"
          stroke="hsl(217, 91%, 60%)"
          fill="url(#pnlGradient)"
          strokeWidth={2}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
