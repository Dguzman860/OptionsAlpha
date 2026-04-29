from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.models.pricing import PricingRequest, PricingResult, StrategyPayoff, PayoffPoint
from app.services.fidelity_client import fidelity_service
from app.services.iv_surface import build_iv_surface, detect_skew_anomalies
from app.services.probability import probability_of_profit_bs, probability_of_profit_mc, expected_value
from app.services.quantlib_pricer import compute_iv, price_option

router = APIRouter()


@router.post("/fair-value")
async def fair_value(req: PricingRequest) -> PricingResult:
    """Calculate fair value using QuantLib."""

    if req.spot_price is None:
        quote = await fidelity_service.get_quote(req.ticker)
        req.spot_price = quote.get("last", 100.0)

    return price_option(req)


@router.post("/greeks")
async def greeks(req: PricingRequest):
    """Compute Greeks via QuantLib."""

    if req.spot_price is None:
        quote = await fidelity_service.get_quote(req.ticker)
        req.spot_price = quote.get("last", 100.0)

    result = price_option(req)
    return {
        "greeks": result.greeks,
        "fair_value": result.fair_value,
        "inputs": result.inputs,
    }


class IVRequest(BaseModel):
    ticker: str
    strike: float
    expiration: str
    option_type: str
    market_price: float
    spot_price: float | None = None
    risk_free_rate: float = 0.045
    dividend_yield: float = 0.0


@router.post("/iv")
async def implied_volatility(req: IVRequest):
    """Calculate implied volatility from market price using QuantLib."""

    spot = req.spot_price
    if spot is None:
        quote = await fidelity_service.get_quote(req.ticker)
        spot = quote.get("last", 100.0)

    iv = compute_iv(
        market_price=req.market_price,
        spot=spot,
        strike=req.strike,
        expiration=req.expiration,
        option_type=req.option_type,
        risk_free_rate=req.risk_free_rate,
        dividend_yield=req.dividend_yield,
    )
    return {"implied_volatility": iv, "inputs": req.model_dump()}


@router.get("/iv-surface/{ticker}")
async def iv_surface(ticker: str):
    """Build IV surface from options chain data."""

    chain = await fidelity_service.get_options_chain(ticker)
    spot = chain.get("underlying_price", 100.0)

    surface = build_iv_surface(ticker, spot, chain)
    anomalies = detect_skew_anomalies(surface)

    return {
        "surface": surface,
        "anomalies": anomalies,
    }


class POPRequest(BaseModel):
    ticker: str
    spot_price: float | None = None
    strategy_type: str = "single"
    legs: list[dict] = Field(default_factory=list)
    net_credit_debit: float = 0.0
    dte_days: int = 30
    volatility: float = 0.25
    risk_free_rate: float = 0.045


@router.post("/probability-of-profit")
async def pop(req: POPRequest):
    """Calculate probability of profit."""

    spot = req.spot_price
    if spot is None:
        quote = await fidelity_service.get_quote(req.ticker)
        spot = quote.get("last", 100.0)

    dte_years = req.dte_days / 365.0

    if len(req.legs) == 1:
        leg = req.legs[0]
        pop_val = probability_of_profit_bs(
            spot=spot,
            strike=leg["strike"],
            dte_years=dte_years,
            volatility=req.volatility,
            risk_free_rate=req.risk_free_rate,
            option_type=leg.get("option_type", "CALL"),
            position=leg.get("position", "SHORT"),
        )
    else:
        pop_val = probability_of_profit_mc(
            spot=spot,
            legs=req.legs,
            net_credit_debit=req.net_credit_debit,
            dte_years=dte_years,
            volatility=req.volatility,
            risk_free_rate=req.risk_free_rate,
        )

    return {
        "probability_of_profit": pop_val,
        "method": "black_scholes" if len(req.legs) == 1 else "monte_carlo",
        "inputs": req.model_dump(),
    }


class PayoffRequest(BaseModel):
    ticker: str
    spot_price: float | None = None
    legs: list[dict] = Field(description="Each: {strike, option_type, quantity, premium}")
    price_range_pct: float = Field(0.20, description="Range around spot to compute payoff")
    num_points: int = 50


@router.post("/payoff-diagram")
async def payoff_diagram(req: PayoffRequest) -> StrategyPayoff:
    """Generate payoff diagram data for a multi-leg strategy."""

    spot = req.spot_price
    if spot is None:
        quote = await fidelity_service.get_quote(req.ticker)
        spot = quote.get("last", 100.0)

    low = spot * (1 - req.price_range_pct)
    high = spot * (1 + req.price_range_pct)
    prices = [low + i * (high - low) / req.num_points for i in range(req.num_points + 1)]

    net_premium = sum(leg.get("premium", 0) * leg.get("quantity", 0) * 100 for leg in req.legs)

    payoff_points = []
    for p in prices:
        pnl = net_premium
        for leg in req.legs:
            strike = leg["strike"]
            qty = leg["quantity"]
            ot = leg.get("option_type", "CALL").upper()

            if ot == "CALL":
                intrinsic = max(0.0, p - strike)
            else:
                intrinsic = max(0.0, strike - p)

            pnl += intrinsic * qty * 100

        payoff_points.append(PayoffPoint(underlying_price=round(p, 2), pnl=round(pnl, 2)))

    pnl_values = [pp.pnl for pp in payoff_points]
    max_profit = max(pnl_values)
    max_loss = min(pnl_values)

    breakevens = []
    for i in range(len(payoff_points) - 1):
        if payoff_points[i].pnl * payoff_points[i + 1].pnl < 0:
            p1, p2 = payoff_points[i], payoff_points[i + 1]
            frac = abs(p1.pnl) / (abs(p1.pnl) + abs(p2.pnl))
            be = p1.underlying_price + frac * (p2.underlying_price - p1.underlying_price)
            breakevens.append(round(be, 2))

    desc_parts = []
    for leg in req.legs:
        direction = "Long" if leg["quantity"] > 0 else "Short"
        desc_parts.append(f"{direction} {abs(leg['quantity'])} {leg['option_type']} @ {leg['strike']}")

    return StrategyPayoff(
        ticker=req.ticker,
        strategy_description=" / ".join(desc_parts),
        net_debit_credit=round(net_premium, 2),
        max_profit=round(max_profit, 2) if max_profit < 1e9 else None,
        max_loss=round(max_loss, 2) if max_loss > -1e9 else None,
        breakeven_points=breakevens,
        payoff_at_expiration=payoff_points,
        payoff_current=payoff_points,
    )
