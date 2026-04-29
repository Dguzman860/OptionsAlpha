"""QuantLib-based Greeks computation for individual contracts and multi-leg strategies."""

from app.models.position import Greeks
from app.models.pricing import PricingRequest
from app.services.quantlib_pricer import price_option


def compute_contract_greeks(
    ticker: str,
    strike: float,
    expiration: str,
    option_type: str,
    spot_price: float,
    volatility: float = 0.25,
    risk_free_rate: float = 0.045,
    dividend_yield: float = 0.0,
) -> Greeks:
    """Compute Greeks for a single contract via QuantLib."""

    req = PricingRequest(
        ticker=ticker,
        strike=strike,
        expiration=expiration,
        option_type=option_type,
        spot_price=spot_price,
        volatility=volatility,
        risk_free_rate=risk_free_rate,
        dividend_yield=dividend_yield,
        pricing_model="american_binomial",
    )
    result = price_option(req)
    return result.greeks


def aggregate_greeks(positions: list[dict]) -> Greeks:
    """Sum Greeks across multiple positions accounting for quantity and direction.

    Each position dict should contain:
        quantity (int, negative for short), delta, gamma, theta, vega, rho
    Contract multiplier of 100 is applied.
    """

    net = Greeks()
    for pos in positions:
        qty = pos.get("quantity", 0)
        multiplier = 100
        net.delta += pos.get("delta", 0) * qty * multiplier
        net.gamma += pos.get("gamma", 0) * qty * multiplier
        net.theta += pos.get("theta", 0) * qty * multiplier
        net.vega += pos.get("vega", 0) * qty * multiplier
        net.rho += pos.get("rho", 0) * qty * multiplier

    return Greeks(
        delta=round(net.delta, 4),
        gamma=round(net.gamma, 4),
        theta=round(net.theta, 4),
        vega=round(net.vega, 4),
        rho=round(net.rho, 4),
    )
