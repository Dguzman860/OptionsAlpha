import { NextRequest, NextResponse } from "next/server";
import { prisma } from "@/lib/db";
import { triggerTradeExecution, fetchMiddleware } from "@/lib/n8n";

export async function GET(req: NextRequest) {
  const { searchParams } = new URL(req.url);
  const action = searchParams.get("action");

  if (action === "scan") {
    const ticker = searchParams.get("ticker") || "AAPL";
    const strategies = searchParams.get("strategies") || "all";
    try {
      const data = await fetchMiddleware(
        `/analysis/scan/${ticker}?strategies=${strategies}`,
      );
      return NextResponse.json(data);
    } catch (err) {
      return NextResponse.json({ error: String(err) }, { status: 500 });
    }
  }

  if (action === "chain") {
    const ticker = searchParams.get("ticker") || "AAPL";
    try {
      const data = await fetchMiddleware(
        `/market-data/options-chain/${ticker}`,
      );
      return NextResponse.json(data);
    } catch (err) {
      return NextResponse.json({ error: String(err) }, { status: 500 });
    }
  }

  const trades = await prisma.trade.findMany({
    orderBy: { createdAt: "desc" },
    take: 50,
  });
  return NextResponse.json(trades);
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { action } = body;

    switch (action) {
      case "approve": {
        const signal = await prisma.signal.update({
          where: { id: body.signalId },
          data: { status: "APPROVED" },
        });

        const result = await triggerTradeExecution({
          signal_id: signal.id,
          legs: signal.legs as any[],
          strategy_type: signal.strategyType,
          dry_run: true,
        });

        return NextResponse.json({ approved: true, execution: result });
      }

      case "reject": {
        await prisma.signal.update({
          where: { id: body.signalId },
          data: { status: "REJECTED" },
        });
        return NextResponse.json({ rejected: true });
      }

      case "save_settings": {
        const entries = Object.entries(body.settings || {});
        for (const [key, value] of entries) {
          await prisma.settings.upsert({
            where: { key },
            update: { value: value as any },
            create: { key, value: value as any },
          });
        }
        return NextResponse.json({ saved: true });
      }

      default:
        return NextResponse.json(
          { error: `Unknown action: ${action}` },
          { status: 400 },
        );
    }
  } catch (err) {
    console.error("Trade API error:", err);
    return NextResponse.json(
      { error: "Internal server error" },
      { status: 500 },
    );
  }
}
