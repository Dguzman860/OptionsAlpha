"""Probability of profit and expected value calculations using QuantLib + Monte Carlo."""

import math
from typing import Optional

import numpy as np
from scipy import stats

from app.models.trade import OptionLeg, StrategyType


def probability_of_profit_bs(
    spot: float,
    strike: float,
    dte_years: float,
    volatility: float,
    risk_free_rate: float = 0.045,
    option_type: str = "CALL",
    position: str = "SHORT",
) -> float:
    """Analytical probability of profit for a single-leg position using Black-Scholes.

    For short options (sellers), POP = probability option expires OTM.
    For long options (buyers), POP = probability option expires ITM enough to cover premium.
    """

    if dte_years <= 0 or volatility <= 0:
        return 0.0

    d2 = (math.log(spot / strike) + (risk_free_rate - 0.5 * volatility**2) * dte_years) / (
        volatility * math.sqrt(dte_years)
    )

    if option_type.upper() == "CALL":
        prob_itm = stats.norm.cdf(d2)
        prob_otm = 1.0 - prob_itm
    else:
        prob_itm = stats.norm.cdf(-d2)
        prob_otm = 1.0 - prob_itm

    if position.upper() == "SHORT":
        return round(prob_otm, 4)
    else:
        return round(prob_itm, 4)


def probability_of_profit_mc(
    spot: float,
    legs: list[dict],
    net_credit_debit: float,
    dte_years: float,
    volatility: float,
    risk_free_rate: float = 0.045,
    n_simulations: int = 50_000,
) -> float:
    """Monte Carlo POP for multi-leg strategies.

    Each leg dict: {strike, option_type, quantity, action}
    net_credit_debit: positive = credit received, negative = debit paid.
    """

    if dte_years <= 0 or volatility <= 0:
        return 0.0

    np.random.seed(42)
    drift = (risk_free_rate - 0.5 * volatility**2) * dte_years
    diffusion = volatility * math.sqrt(dte_years)
    z = np.random.standard_normal(n_simulations)
    final_prices = spot * np.exp(drift + diffusion * z)

    profitable = 0
    for s_final in final_prices:
        pnl = net_credit_debit
        for leg in legs:
            strike = leg["strike"]
            qty = leg["quantity"]
            ot = leg["option_type"].upper()

            if ot == "CALL":
                intrinsic = max(0.0, s_final - strike)
            else:
                intrinsic = max(0.0, strike - s_final)

            pnl += intrinsic * qty * 100

        if pnl > 0:
            profitable += 1

    return round(profitable / n_simulations, 4)


def expected_value(
    max_profit: float,
    max_loss: float,
    prob_profit: float,
) -> float:
    """Simple expected value calculation."""
    return round(max_profit * prob_profit + max_loss * (1 - prob_profit), 2)
