from fastapi import APIRouter, Query

from app.models.trade import StrategyType

router = APIRouter()


@router.get("/strategy/{strategy_type}")
async def evaluate_strategy(
    strategy_type: StrategyType,
    ticker: str = Query(...),
    expiration: str = Query(None, description="YYYY-MM-DD"),
):
    """Evaluate a specific strategy for a ticker. Delegates to strategy_engine service."""

    from app.services.strategy_engine import evaluate_strategy as _evaluate

    return await _evaluate(strategy_type, ticker, expiration)


@router.get("/scan/{ticker}")
async def scan_ticker(
    ticker: str,
    strategies: str = Query("all", description="Comma-separated strategy types or 'all'"),
):
    """Scan a single ticker across all or selected strategies."""

    from app.services.strategy_engine import scan_all_strategies

    if strategies == "all":
        strat_list = list(StrategyType)
    else:
        strat_list = [StrategyType(s.strip()) for s in strategies.split(",")]

    return await scan_all_strategies(ticker, strat_list)
