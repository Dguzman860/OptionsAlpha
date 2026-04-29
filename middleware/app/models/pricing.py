from typing import Optional

from pydantic import BaseModel, Field

from app.models.position import Greeks


class PricingRequest(BaseModel):
    ticker: str
    strike: float
    expiration: str = Field(description="ISO date string YYYY-MM-DD")
    option_type: str = Field(description="CALL or PUT")
    spot_price: Optional[float] = Field(None, description="If omitted, fetched live")
    volatility: Optional[float] = Field(None, description="If omitted, use IV from market")
    risk_free_rate: Optional[float] = Field(None, description="If omitted, use current rate")
    dividend_yield: Optional[float] = 0.0
    pricing_model: str = Field(
        "american_binomial",
        description="american_binomial | american_fd | european_bs | european_analytic",
    )


class PricingResult(BaseModel):
    fair_value: float
    greeks: Greeks
    implied_volatility: Optional[float] = None
    intrinsic_value: float
    time_value: float
    pricing_model_used: str
    inputs: dict


class IVPoint(BaseModel):
    strike: float
    expiration: str
    iv: float
    option_type: str


class IVSurface(BaseModel):
    ticker: str
    spot_price: float
    points: list[IVPoint]
    strikes: list[float]
    expirations: list[str]


class PayoffPoint(BaseModel):
    underlying_price: float
    pnl: float


class StrategyPayoff(BaseModel):
    ticker: str
    strategy_description: str
    net_debit_credit: float
    max_profit: Optional[float] = None
    max_loss: Optional[float] = None
    breakeven_points: list[float] = []
    payoff_at_expiration: list[PayoffPoint]
    payoff_current: list[PayoffPoint]
    probability_of_profit: Optional[float] = None
