from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel

from app.models.position import Greeks
from app.models.trade import OptionLeg, StrategyType


class SignalStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"
    EXPIRED = "EXPIRED"


class TradeSignal(BaseModel):
    signal_id: Optional[str] = None
    ticker: str
    strategy_type: StrategyType
    legs: list[OptionLeg]
    score: float = 0.0
    max_profit: Optional[float] = None
    max_loss: Optional[float] = None
    probability_of_profit: Optional[float] = None
    risk_reward_ratio: Optional[float] = None
    iv_rank: Optional[float] = None
    greeks: Greeks = Greeks()
    sentiment_score: Optional[float] = None
    sentiment_summary: Optional[str] = None
    status: SignalStatus = SignalStatus.PENDING
    created_at: datetime = datetime.now()
    notes: str = ""


class ScanResult(BaseModel):
    ticker: str
    underlying_price: float
    candidates: list[TradeSignal]
    scan_duration_ms: int = 0
    scanned_at: datetime = datetime.now()
