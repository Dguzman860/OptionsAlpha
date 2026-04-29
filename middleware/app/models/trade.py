from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class OrderAction(str, Enum):
    BUY_TO_OPEN = "BUY_TO_OPEN"
    SELL_TO_OPEN = "SELL_TO_OPEN"
    BUY_TO_CLOSE = "BUY_TO_CLOSE"
    SELL_TO_CLOSE = "SELL_TO_CLOSE"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    PREVIEWED = "PREVIEWED"
    SUBMITTED = "SUBMITTED"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class StrategyType(str, Enum):
    COVERED_CALL = "COVERED_CALL"
    CASH_SECURED_PUT = "CASH_SECURED_PUT"
    BULL_CALL_SPREAD = "BULL_CALL_SPREAD"
    BEAR_PUT_SPREAD = "BEAR_PUT_SPREAD"
    BULL_PUT_SPREAD = "BULL_PUT_SPREAD"
    BEAR_CALL_SPREAD = "BEAR_CALL_SPREAD"
    IRON_CONDOR = "IRON_CONDOR"
    STRADDLE = "STRADDLE"
    STRANGLE = "STRANGLE"
    WHEEL = "WHEEL"
    LEAP = "LEAP"
    CUSTOM = "CUSTOM"


class OptionLeg(BaseModel):
    ticker: str
    expiration: str
    strike: float
    option_type: str = Field(description="CALL or PUT")
    action: OrderAction
    quantity: int = 1


class OrderRequest(BaseModel):
    legs: list[OptionLeg]
    order_type: OrderType = OrderType.LIMIT
    limit_price: Optional[float] = None
    strategy_type: StrategyType = StrategyType.CUSTOM
    dry_run: bool = True


class OrderPreview(BaseModel):
    estimated_cost: float
    commission: float
    buying_power_impact: float
    margin_requirement: Optional[float] = None
    warnings: list[str] = []
    legs: list[OptionLeg]


class OrderResult(BaseModel):
    order_id: Optional[str] = None
    status: OrderStatus
    preview: Optional[OrderPreview] = None
    filled_price: Optional[float] = None
    filled_at: Optional[datetime] = None
    message: str = ""
