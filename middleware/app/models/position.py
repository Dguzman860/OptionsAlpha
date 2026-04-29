from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class Greeks(BaseModel):
    delta: float = 0.0
    gamma: float = 0.0
    theta: float = 0.0
    vega: float = 0.0
    rho: float = 0.0


class OptionPosition(BaseModel):
    ticker: str
    underlying_price: float
    strike: float
    expiration: date
    option_type: str
    quantity: int
    avg_cost: float
    current_price: float
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    days_to_expiration: int
    greeks: Greeks = Greeks()
    implied_volatility: Optional[float] = None


class AccountBalance(BaseModel):
    total_value: float
    cash_available: float
    buying_power: float
    margin_used: float
    day_trading_buying_power: Optional[float] = None
    pending_cash: float = 0.0


class PortfolioSummary(BaseModel):
    balances: AccountBalance
    positions: list[OptionPosition]
    total_positions: int
    total_unrealized_pnl: float
    net_greeks: Greeks = Greeks()
    last_updated: datetime
