from typing import Optional

from fastapi import APIRouter, Query

from app.services.fidelity_client import fidelity_service
from app.services.yfinance_client import (
    get_historical_prices,
    get_options_chain_yf,
)

router = APIRouter()


@router.get("/options-chain/{ticker}")
async def get_options_chain(
    ticker: str,
    expiration: Optional[str] = Query(None, description="YYYY-MM-DD"),
    source: str = Query("fidelity", description="fidelity or yfinance"),
):
    """Fetch options chain. Uses Fidelity as primary, yfinance as fallback."""

    if source == "yfinance" or not fidelity_service.is_connected:
        return get_options_chain_yf(ticker, expiration)
    return await fidelity_service.get_options_chain(ticker, expiration)


@router.get("/quote/{ticker}")
async def get_quote(ticker: str):
    return await fidelity_service.get_quote(ticker)


@router.get("/history/{ticker}")
async def get_history(
    ticker: str,
    period: str = Query("1y", description="1d,5d,1mo,3mo,6mo,1y,2y,5y,10y,ytd,max"),
    interval: str = Query("1d", description="1m,2m,5m,15m,30m,60m,90m,1h,1d,5d,1wk,1mo,3mo"),
):
    """Historical price data via yfinance (always free)."""
    return get_historical_prices(ticker, period, interval)
