import { NextRequest, NextResponse } from "next/server";
import { prisma } from "@/lib/db";

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { event, data } = body;

    switch (event) {
      case "new_suggestions":
        return handleNewSuggestions(data);
      case "trade_executed":
        return handleTradeExecuted(data);
      case "position_alerts":
        return handlePositionAlerts(data);
      case "risk_report":
        return handleRiskReport(data);
      case "pipeline_error":
        return handlePipelineError(data);
      case "notification":
        return handleNotification(data);
      default:
        return NextResponse.json(
          { error: `Unknown event: ${event}` },
          { status: 400 },
        );
    }
  } catch (err) {
    console.error("Webhook error:", err);
    return NextResponse.json(
      { error: "Internal server error" },
      { status: 500 },
    );
  }
}

async function handleNewSuggestions(data: any) {
  const suggestions = data.suggestions || [];
  let created = 0;

  for (const s of suggestions) {
    await prisma.signal.create({
      data: {
        ticker: s.ticker,
        strategyType: s.strategy_type || "CUSTOM",
        legs: s.legs || [],
        score: s.score || 0,
        maxProfit: s.max_profit,
        maxLoss: s.max_loss,
        probabilityOfProfit: s.probability_of_profit || s.pop_calculated,
        riskRewardRatio: s.risk_reward_ratio,
        ivRank: s.iv_rank,
        delta: s.greeks?.delta || s.quantlib_greeks?.delta || 0,
        gamma: s.greeks?.gamma || s.quantlib_greeks?.gamma || 0,
        theta: s.greeks?.theta || s.quantlib_greeks?.theta || 0,
        vega: s.greeks?.vega || s.quantlib_greeks?.vega || 0,
        sentimentScore: s.sentiment_score,
        sentimentSummary: s.sentiment_summary,
        notes: s.notes,
        status: "PENDING",
      },
    });
    created++;
  }

  return NextResponse.json({ received: created });
}

async function handleTradeExecuted(data: any) {
  const trade = await prisma.trade.create({
    data: {
      signalId: data.signal_id || null,
      orderId: data.order_id || null,
      ticker: data.ticker || "UNKNOWN",
      strategyType: data.strategy_type || "CUSTOM",
      status: data.status || "SUBMITTED",
      legs: data.legs || data.preview?.legs || [],
      entryPrice: data.filled_price || data.preview?.estimated_cost,
      dryRun: data.dry_run !== false,
      notes: data.message || "",
      executedAt: data.executed_at ? new Date(data.executed_at) : new Date(),
    },
  });

  if (data.signal_id) {
    await prisma.signal.updateMany({
      where: { id: data.signal_id },
      data: { status: "EXECUTED" },
    });
  }

  await prisma.pipelineRun.create({
    data: {
      pipelineName: "04-executor",
      status: data.status || "UNKNOWN",
      outputData: data,
    },
  });

  return NextResponse.json({ tradeId: trade.id });
}

async function handlePositionAlerts(data: any) {
  await prisma.pipelineRun.create({
    data: {
      pipelineName: "05-monitor",
      status: data.critical_alerts > 0 ? "ALERT" : "OK",
      outputData: data,
    },
  });

  return NextResponse.json({
    received: true,
    alerts: data.total_alerts,
  });
}

async function handleRiskReport(data: any) {
  const report = data.risk_report || data;

  await prisma.riskSnapshot.create({
    data: {
      netDelta: report.net_greeks?.delta || 0,
      netGamma: report.net_greeks?.gamma || 0,
      netTheta: report.net_greeks?.theta || 0,
      netVega: report.net_greeks?.vega || 0,
      totalExposure: report.total_exposure || 0,
      positionCount: report.position_count || 0,
      buyingPowerUsedPct: report.buying_power_used_pct || 0,
      cashReservePct: report.cash_reserve_pct || 0,
      totalUnrealizedPnl: report.total_unrealized_pnl || 0,
      violations: report.violations || [],
      canTrade: report.can_trade !== false,
    },
  });

  return NextResponse.json({ received: true });
}

async function handlePipelineError(data: any) {
  await prisma.pipelineRun.create({
    data: {
      pipelineName: data.workflow_name || "unknown",
      status: "ERROR",
      errorMessage: data.error_message,
      outputData: data,
    },
  });

  return NextResponse.json({ received: true });
}

async function handleNotification(data: any) {
  await prisma.pipelineRun.create({
    data: {
      pipelineName: "notification",
      status: data.type || "INFO",
      outputData: data,
    },
  });

  return NextResponse.json({ received: true });
}
