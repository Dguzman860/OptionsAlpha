"""Wrapper around fidelity-trader-api SDK for brokerage access and market data."""

import logging
from datetime import date, datetime
from typing import Any, Optional

from app.config import settings
from app.models.position import AccountBalance, Greeks, OptionPosition
from app.models.trade import OrderPreview, OrderRequest, OrderResult, OrderStatus
from app.services.yfinance_client import get_options_chain_yf, get_quote_yf

logger = logging.getLogger(__name__)


class FidelityService:
    """Manages the Fidelity API session and exposes trading + data methods."""

    def __init__(self):
        self._client = None
        self._connected = False

    async def connect(self):
        if not settings.fidelity_username:
            logger.warning("No Fidelity credentials configured -- running in mock mode")
            self._connected = False
            return

        try:
            from fidelity_trader_api import AsyncFidelityClient

            self._client = AsyncFidelityClient(
                username=settings.fidelity_username,
                password=settings.fidelity_password,
            )
            await self._client.login()
            self._connected = True
            logger.info("Connected to Fidelity API")
        except ImportError:
            logger.warning("fidelity-trader-api not installed -- running in mock mode")
            self._connected = False
        except Exception as e:
            logger.error(f"Failed to connect to Fidelity: {e}")
            self._connected = False

    async def disconnect(self):
        if self._client:
            try:
                await self._client.close()
            except Exception:
                pass
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def get_balances(self) -> AccountBalance:
        if not self._connected:
            return _mock_balances()

        data = await self._client.portfolio.get_balances()
        return AccountBalance(
            total_value=data.total_value,
            cash_available=data.cash_available,
            buying_power=data.buying_power,
            margin_used=data.margin_used,
            day_trading_buying_power=getattr(data, "day_trading_buying_power", None),
            pending_cash=getattr(data, "pending_cash", 0.0),
        )

    async def get_positions(self) -> list[OptionPosition]:
        if not self._connected:
            return _mock_positions()

        raw = await self._client.portfolio.get_positions()
        positions = []
        for p in raw:
            if not getattr(p, "is_option", False):
                continue
            positions.append(
                OptionPosition(
                    ticker=p.underlying_symbol,
                    underlying_price=p.underlying_price,
                    strike=p.strike_price,
                    expiration=p.expiration_date,
                    option_type=p.option_type,
                    quantity=p.quantity,
                    avg_cost=p.average_cost,
                    current_price=p.current_price,
                    market_value=p.market_value,
                    unrealized_pnl=p.unrealized_pnl,
                    unrealized_pnl_pct=p.unrealized_pnl_pct,
                    days_to_expiration=p.days_to_expiration,
                    greeks=Greeks(
                        delta=getattr(p, "delta", 0),
                        gamma=getattr(p, "gamma", 0),
                        theta=getattr(p, "theta", 0),
                        vega=getattr(p, "vega", 0),
                        rho=getattr(p, "rho", 0),
                    ),
                    implied_volatility=getattr(p, "implied_volatility", None),
                )
            )
        return positions

    async def get_options_chain(self, ticker: str, expiration: Optional[str] = None) -> dict[str, Any]:
        if not self._connected:
            chain = get_options_chain_yf(ticker, expiration)
            if chain.get("calls") or chain.get("puts"):
                return chain
            logger.warning("Falling back to mock options chain for %s", ticker)
            return _mock_options_chain(ticker)

        params = {"symbol": ticker}
        if expiration:
            params["expiration"] = expiration
        return await self._client.market_data.get_option_chain(**params)

    async def get_quote(self, ticker: str) -> dict[str, Any]:
        if not self._connected:
            quote = get_quote_yf(ticker)
            if quote.get("last", 0) > 0:
                return quote
            logger.warning("Falling back to mock quote for %s", ticker)
            return _mock_quote(ticker)
        return await self._client.market_data.get_quote(symbol=ticker)

    async def preview_order(self, order: OrderRequest) -> OrderResult:
        if not self._connected:
            return _mock_preview(order)

        legs_payload = [
            {
                "symbol": _build_occ_symbol(leg.ticker, leg.expiration, leg.strike, leg.option_type),
                "action": leg.action.value,
                "quantity": leg.quantity,
            }
            for leg in order.legs
        ]

        preview = await self._client.trading.preview_order(
            order_type=order.order_type.value,
            legs=legs_payload,
            limit_price=order.limit_price,
        )

        return OrderResult(
            status=OrderStatus.PREVIEWED,
            preview=OrderPreview(
                estimated_cost=preview.estimated_cost,
                commission=preview.commission,
                buying_power_impact=preview.buying_power_impact,
                margin_requirement=getattr(preview, "margin_requirement", None),
                warnings=getattr(preview, "warnings", []),
                legs=order.legs,
            ),
            message="Order previewed successfully",
        )

    async def execute_order(self, order: OrderRequest) -> OrderResult:
        if settings.dry_run or order.dry_run:
            preview = await self.preview_order(order)
            preview.message = "DRY RUN -- order previewed but NOT placed"
            return preview

        if not self._connected:
            return OrderResult(
                status=OrderStatus.REJECTED,
                message="Not connected to Fidelity",
            )

        legs_payload = [
            {
                "symbol": _build_occ_symbol(leg.ticker, leg.expiration, leg.strike, leg.option_type),
                "action": leg.action.value,
                "quantity": leg.quantity,
            }
            for leg in order.legs
        ]

        result = await self._client.trading.place_order(
            order_type=order.order_type.value,
            legs=legs_payload,
            limit_price=order.limit_price,
        )

        return OrderResult(
            order_id=result.order_id,
            status=OrderStatus.SUBMITTED,
            message=f"Order {result.order_id} submitted",
        )

    async def cancel_order(self, order_id: str) -> OrderResult:
        if not self._connected:
            return OrderResult(status=OrderStatus.REJECTED, message="Not connected")

        await self._client.trading.cancel_order(order_id=order_id)
        return OrderResult(
            order_id=order_id,
            status=OrderStatus.CANCELLED,
            message=f"Order {order_id} cancelled",
        )


def _build_occ_symbol(ticker: str, expiration: str, strike: float, option_type: str) -> str:
    exp_date = datetime.strptime(expiration, "%Y-%m-%d")
    exp_str = exp_date.strftime("%y%m%d")
    ot = "C" if option_type.upper() == "CALL" else "P"
    strike_int = int(strike * 1000)
    return f"{ticker.upper():<6}{exp_str}{ot}{strike_int:08d}"


# ---------------------------------------------------------------------------
# Mock data for development without Fidelity credentials
# ---------------------------------------------------------------------------

def _mock_balances() -> AccountBalance:
    return AccountBalance(
        total_value=100000.00,
        cash_available=45000.00,
        buying_power=90000.00,
        margin_used=10000.00,
    )


def _mock_positions() -> list[OptionPosition]:
    return [
        OptionPosition(
            ticker="AAPL",
            underlying_price=195.50,
            strike=200.0,
            expiration=date(2026, 5, 16),
            option_type="CALL",
            quantity=-1,
            avg_cost=3.20,
            current_price=2.85,
            market_value=-285.0,
            unrealized_pnl=35.0,
            unrealized_pnl_pct=10.94,
            days_to_expiration=32,
            greeks=Greeks(delta=-0.35, gamma=0.04, theta=0.08, vega=-0.12, rho=-0.02),
            implied_volatility=0.28,
        ),
        OptionPosition(
            ticker="SPY",
            underlying_price=520.00,
            strike=510.0,
            expiration=date(2026, 5, 16),
            option_type="PUT",
            quantity=-2,
            avg_cost=4.50,
            current_price=3.80,
            market_value=-760.0,
            unrealized_pnl=140.0,
            unrealized_pnl_pct=15.56,
            days_to_expiration=32,
            greeks=Greeks(delta=0.30, gamma=0.03, theta=0.12, vega=-0.18, rho=0.01),
            implied_volatility=0.18,
        ),
    ]


def _mock_options_chain(ticker: str) -> dict:
    return {
        "symbol": ticker,
        "underlying_price": 195.50 if ticker == "AAPL" else 520.00,
        "expirations": ["2026-05-16", "2026-06-19", "2026-07-17"],
        "calls": [
            {"strike": 190.0, "bid": 8.20, "ask": 8.50, "last": 8.35, "volume": 1200, "oi": 5400, "iv": 0.27, "delta": 0.65, "gamma": 0.03, "theta": -0.05, "vega": 0.15},
            {"strike": 195.0, "bid": 5.10, "ask": 5.40, "last": 5.25, "volume": 2300, "oi": 8100, "iv": 0.26, "delta": 0.50, "gamma": 0.04, "theta": -0.06, "vega": 0.16},
            {"strike": 200.0, "bid": 2.80, "ask": 3.10, "last": 2.95, "volume": 3500, "oi": 12000, "iv": 0.28, "delta": 0.35, "gamma": 0.04, "theta": -0.07, "vega": 0.14},
        ],
        "puts": [
            {"strike": 190.0, "bid": 2.50, "ask": 2.80, "last": 2.65, "volume": 900, "oi": 4200, "iv": 0.26, "delta": -0.35, "gamma": 0.03, "theta": -0.04, "vega": 0.14},
            {"strike": 195.0, "bid": 4.80, "ask": 5.10, "last": 4.95, "volume": 1800, "oi": 6300, "iv": 0.27, "delta": -0.50, "gamma": 0.04, "theta": -0.06, "vega": 0.16},
            {"strike": 200.0, "bid": 7.50, "ask": 7.80, "last": 7.65, "volume": 1100, "oi": 5000, "iv": 0.29, "delta": -0.65, "gamma": 0.03, "theta": -0.05, "vega": 0.13},
        ],
    }


def _mock_quote(ticker: str) -> dict:
    prices = {"AAPL": 195.50, "SPY": 520.00, "MSFT": 420.30, "TSLA": 175.80, "NVDA": 880.50}
    price = prices.get(ticker.upper(), 100.00)
    return {
        "symbol": ticker.upper(),
        "last": price,
        "bid": price - 0.05,
        "ask": price + 0.05,
        "volume": 25_000_000,
        "change": 1.25,
        "change_pct": 0.64,
    }


def _mock_preview(order: OrderRequest) -> OrderResult:
    cost = sum(leg.quantity * 3.50 * 100 for leg in order.legs)
    return OrderResult(
        status=OrderStatus.PREVIEWED,
        preview=OrderPreview(
            estimated_cost=abs(cost),
            commission=0.65 * len(order.legs),
            buying_power_impact=abs(cost),
            warnings=["MOCK DATA -- not connected to Fidelity"],
            legs=order.legs,
        ),
        message="MOCK preview -- no Fidelity connection",
    )


fidelity_service = FidelityService()
