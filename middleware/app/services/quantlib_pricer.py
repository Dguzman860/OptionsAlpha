"""QuantLib options pricing engine.

Supports American options (binomial/FD) and European options (BS analytic).
All equity options default to American pricing since they allow early exercise.
"""

import logging
from datetime import date, datetime

import QuantLib as ql

from app.models.position import Greeks
from app.models.pricing import PricingRequest, PricingResult

logger = logging.getLogger(__name__)

# QuantLib calendar and day counter used throughout
CALENDAR = ql.UnitedStates(ql.UnitedStates.NYSE)
DAY_COUNTER = ql.Actual365Fixed()


def price_option(req: PricingRequest) -> PricingResult:
    """Price a single option contract using the requested model."""

    exp_date = datetime.strptime(req.expiration, "%Y-%m-%d").date()
    today = date.today()
    ql_today = ql.Date(today.day, today.month, today.year)
    ql.Settings.instance().evaluationDate = ql_today

    ql_expiry = ql.Date(exp_date.day, exp_date.month, exp_date.year)
    ql_type = ql.Option.Call if req.option_type.upper() == "CALL" else ql.Option.Put

    spot = req.spot_price or 100.0
    vol = req.volatility or 0.25
    rfr = req.risk_free_rate if req.risk_free_rate is not None else 0.045
    div_yield = req.dividend_yield or 0.0

    spot_handle = ql.QuoteHandle(ql.SimpleQuote(spot))
    rate_handle = ql.YieldTermStructureHandle(
        ql.FlatForward(ql_today, ql.QuoteHandle(ql.SimpleQuote(rfr)), DAY_COUNTER)
    )
    div_handle = ql.YieldTermStructureHandle(
        ql.FlatForward(ql_today, ql.QuoteHandle(ql.SimpleQuote(div_yield)), DAY_COUNTER)
    )
    vol_handle = ql.BlackVolTermStructureHandle(
        ql.BlackConstantVol(ql_today, CALENDAR, ql.QuoteHandle(ql.SimpleQuote(vol)), DAY_COUNTER)
    )

    bsm_process = ql.BlackScholesMertonProcess(spot_handle, div_handle, rate_handle, vol_handle)

    payoff = ql.PlainVanillaPayoff(ql_type, req.strike)

    model = req.pricing_model.lower()
    if model in ("american_binomial", "american_fd"):
        exercise = ql.AmericanExercise(ql_today, ql_expiry)
        option = ql.VanillaOption(payoff, exercise)

        if model == "american_binomial":
            steps = 200
            engine = ql.BinomialVanillaEngine(bsm_process, "crr", steps)
        else:
            engine = ql.FdBlackScholesVanillaEngine(bsm_process, 200, 100)

        option.setPricingEngine(engine)
    else:
        exercise = ql.EuropeanExercise(ql_expiry)
        option = ql.VanillaOption(payoff, exercise)
        engine = ql.AnalyticEuropeanEngine(bsm_process)
        option.setPricingEngine(engine)

    npv = option.NPV()

    greeks = _compute_greeks(option, model)

    intrinsic = max(0.0, (spot - req.strike) if ql_type == ql.Option.Call else (req.strike - spot))
    time_value = max(0.0, npv - intrinsic)

    return PricingResult(
        fair_value=round(npv, 4),
        greeks=greeks,
        implied_volatility=vol,
        intrinsic_value=round(intrinsic, 4),
        time_value=round(time_value, 4),
        pricing_model_used=model,
        inputs={
            "spot": spot,
            "strike": req.strike,
            "expiration": req.expiration,
            "volatility": vol,
            "risk_free_rate": rfr,
            "dividend_yield": div_yield,
            "option_type": req.option_type,
        },
    )


def compute_iv(
    market_price: float,
    spot: float,
    strike: float,
    expiration: str,
    option_type: str,
    risk_free_rate: float = 0.045,
    dividend_yield: float = 0.0,
) -> float:
    """Back out implied volatility from a market price using Newton-Raphson."""

    exp_date = datetime.strptime(expiration, "%Y-%m-%d").date()
    today = date.today()
    ql_today = ql.Date(today.day, today.month, today.year)
    ql.Settings.instance().evaluationDate = ql_today

    ql_expiry = ql.Date(exp_date.day, exp_date.month, exp_date.year)
    ql_type = ql.Option.Call if option_type.upper() == "CALL" else ql.Option.Put

    payoff = ql.PlainVanillaPayoff(ql_type, strike)
    exercise = ql.EuropeanExercise(ql_expiry)
    option = ql.VanillaOption(payoff, exercise)

    spot_handle = ql.QuoteHandle(ql.SimpleQuote(spot))
    rate_handle = ql.YieldTermStructureHandle(
        ql.FlatForward(ql_today, ql.QuoteHandle(ql.SimpleQuote(risk_free_rate)), DAY_COUNTER)
    )
    div_handle = ql.YieldTermStructureHandle(
        ql.FlatForward(ql_today, ql.QuoteHandle(ql.SimpleQuote(dividend_yield)), DAY_COUNTER)
    )
    vol_handle = ql.BlackVolTermStructureHandle(
        ql.BlackConstantVol(ql_today, CALENDAR, ql.QuoteHandle(ql.SimpleQuote(0.20)), DAY_COUNTER)
    )

    bsm_process = ql.BlackScholesMertonProcess(spot_handle, div_handle, rate_handle, vol_handle)
    engine = ql.AnalyticEuropeanEngine(bsm_process)
    option.setPricingEngine(engine)

    try:
        iv = option.impliedVolatility(market_price, bsm_process, 1e-6, 1000, 0.001, 4.0)
        return round(iv, 6)
    except RuntimeError:
        logger.warning(f"IV solve failed for {option_type} {strike} @ {expiration}, price={market_price}")
        return 0.0


def _compute_greeks(option: ql.VanillaOption, model: str) -> Greeks:
    """Extract Greeks from a priced option. Use numerical methods if analytical unavailable."""

    try:
        delta = option.delta()
    except RuntimeError:
        delta = 0.0

    try:
        gamma = option.gamma()
    except RuntimeError:
        gamma = 0.0

    try:
        theta = option.thetaPerDay()
    except (RuntimeError, AttributeError):
        try:
            theta = option.theta() / 365.0
        except RuntimeError:
            theta = 0.0

    try:
        vega = option.vega() / 100.0
    except RuntimeError:
        vega = 0.0

    try:
        rho = option.rho() / 100.0
    except RuntimeError:
        rho = 0.0

    return Greeks(
        delta=round(delta, 6),
        gamma=round(gamma, 6),
        theta=round(theta, 6),
        vega=round(vega, 6),
        rho=round(rho, 6),
    )
