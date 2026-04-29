"""yfinance fallback for historical price data and secondary options chain source."""

import logging
import math
from datetime import datetime
from typing import Any, Optional

import yfinance as yf

logger = logging.getLogger(__name__)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    return int(_safe_float(value, float(default)))


def get_historical_prices(
    ticker: str,
    period: str = "1y",
    interval: str = "1d",
) -> list[dict[str, Any]]:
    """Fetch historical OHLCV data via yfinance."""

    try:
        t = yf.Ticker(ticker)
        hist = t.history(period=period, interval=interval)
        records = []
        for idx, row in hist.iterrows():
            records.append({
                "date": idx.strftime("%Y-%m-%d"),
                "open": round(row["Open"], 4),
                "high": round(row["High"], 4),
                "low": round(row["Low"], 4),
                "close": round(row["Close"], 4),
                "volume": int(row["Volume"]),
            })
        return records
    except Exception as e:
        logger.error(f"yfinance historical data error for {ticker}: {e}")
        return []


def get_options_chain_yf(ticker: str, expiration: Optional[str] = None) -> dict[str, Any]:
    """Fetch options chain from Yahoo Finance as a fallback source."""

    try:
        t = yf.Ticker(ticker)
        expirations = t.options

        if not expirations:
            return {"symbol": ticker, "error": "No options data available", "calls": [], "puts": []}

        target_exp = expiration if expiration and expiration in expirations else expirations[0]
        chain = t.option_chain(target_exp)

        calls = []
        for _, row in chain.calls.iterrows():
            calls.append({
                "strike": _safe_float(row.get("strike"), 0.0),
                "bid": _safe_float(row.get("bid"), 0.0),
                "ask": _safe_float(row.get("ask"), 0.0),
                "last": _safe_float(row.get("lastPrice"), 0.0),
                "volume": _safe_int(row.get("volume"), 0),
                "oi": _safe_int(row.get("openInterest"), 0),
                "iv": _safe_float(row.get("impliedVolatility"), 0.0),
            })

        puts = []
        for _, row in chain.puts.iterrows():
            puts.append({
                "strike": _safe_float(row.get("strike"), 0.0),
                "bid": _safe_float(row.get("bid"), 0.0),
                "ask": _safe_float(row.get("ask"), 0.0),
                "last": _safe_float(row.get("lastPrice"), 0.0),
                "volume": _safe_int(row.get("volume"), 0),
                "oi": _safe_int(row.get("openInterest"), 0),
                "iv": _safe_float(row.get("impliedVolatility"), 0.0),
            })

        info = t.info
        return {
            "symbol": ticker,
            "underlying_price": _safe_float(info.get("currentPrice") or info.get("regularMarketPrice"), 0.0),
            "expirations": list(expirations),
            "calls": calls,
            "puts": puts,
            "source": "yfinance",
        }
    except Exception as e:
        logger.error(f"yfinance options chain error for {ticker}: {e}")
        return {"symbol": ticker, "error": str(e), "calls": [], "puts": []}


def get_dividend_yield(ticker: str) -> float:
    """Get trailing dividend yield for a ticker."""

    try:
        info = yf.Ticker(ticker).info
        return info.get("dividendYield", 0.0) or 0.0
    except Exception:
        return 0.0


def get_quote_yf(ticker: str) -> dict[str, Any]:
    """Fetch latest quote from Yahoo Finance."""

    try:
        t = yf.Ticker(ticker)
        info = t.fast_info or {}
        last = info.get("lastPrice") or info.get("regularMarketPrice")
        bid = info.get("bid")
        ask = info.get("ask")
        volume = info.get("lastVolume") or info.get("regularMarketVolume") or 0
        prev = info.get("previousClose")

        if last is None:
            hist = t.history(period="1d", interval="1m")
            if not hist.empty:
                last = float(hist["Close"].iloc[-1])

        if last is None:
            return {"symbol": ticker.upper(), "error": "No quote data available", "source": "yfinance"}

        change = float(last - prev) if prev not in (None, 0) else 0.0
        change_pct = float((change / prev) * 100) if prev not in (None, 0) else 0.0

        return {
            "symbol": ticker.upper(),
            "last": float(last),
            "bid": float(bid) if bid is not None else float(last),
            "ask": float(ask) if ask is not None else float(last),
            "volume": int(volume or 0),
            "change": round(change, 4),
            "change_pct": round(change_pct, 4),
            "source": "yfinance",
        }
    except Exception as e:
        logger.error(f"yfinance quote error for {ticker}: {e}")
        return {"symbol": ticker.upper(), "error": str(e), "source": "yfinance"}
