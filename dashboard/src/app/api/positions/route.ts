import { NextRequest, NextResponse } from "next/server";
import { prisma } from "@/lib/db";
import { fetchMiddleware } from "@/lib/n8n";

export async function GET() {
  const positions = await prisma.position.findMany({
    orderBy: { daysToExpiration: "asc" },
  });
  return NextResponse.json(positions);
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { action } = body;

    if (action === "sync") {
      const livePositions: any[] = await fetchMiddleware(
        "/account/positions",
      );

      await prisma.position.deleteMany();

      for (const p of livePositions) {
        await prisma.position.create({
          data: {
            ticker: p.ticker,
            underlyingPrice: p.underlying_price,
            strike: p.strike,
            expiration: new Date(p.expiration),
            optionType: p.option_type,
            quantity: p.quantity,
            avgCost: p.avg_cost,
            currentPrice: p.current_price,
            marketValue: p.market_value,
            unrealizedPnl: p.unrealized_pnl,
            unrealizedPnlPct: p.unrealized_pnl_pct,
            daysToExpiration: p.days_to_expiration,
            delta: p.greeks?.delta || 0,
            gamma: p.greeks?.gamma || 0,
            theta: p.greeks?.theta || 0,
            vega: p.greeks?.vega || 0,
            rho: p.greeks?.rho || 0,
            impliedVolatility: p.implied_volatility,
          },
        });
      }

      return NextResponse.json({ synced: livePositions.length });
    }

    return NextResponse.json({ error: "Unknown action" }, { status: 400 });
  } catch (err) {
    console.error("Position sync error:", err);
    return NextResponse.json(
      { error: "Internal server error" },
      { status: 500 },
    );
  }
}
