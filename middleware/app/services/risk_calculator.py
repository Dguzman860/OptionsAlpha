"""Portfolio-level risk calculator using QuantLib.

Handles position sizing, portfolio Greeks aggregation, IV surface analysis,
margin estimation, and max drawdown tracking.
"""

import math
from typing import Optional

from app.models.position import AccountBalance, Greeks, OptionPosition
from app.services.greeks_engine import aggregate_greeks


class RiskLimits:
    """Configurable risk limits for the portfolio."""

    def __init__(
        self,
        max_portfolio_delta: float = 500.0,
        max_portfolio_gamma: float = 100.0,
        max_portfolio_vega: float = 1000.0,
        max_single_position_pct: float = 0.05,
        max_sector_pct: float = 0.25,
        max_buying_power_usage_pct: float = 0.50,
        max_positions: int = 20,
        min_cash_reserve_pct: float = 0.20,
    ):
        self.max_portfolio_delta = max_portfolio_delta
        self.max_portfolio_gamma = max_portfolio_gamma
        self.max_portfolio_vega = max_portfolio_vega
        self.max_single_position_pct = max_single_position_pct
        self.max_sector_pct = max_sector_pct
        self.max_buying_power_usage_pct = max_buying_power_usage_pct
        self.max_positions = max_positions
        self.min_cash_reserve_pct = min_cash_reserve_pct


DEFAULT_LIMITS = RiskLimits()


def compute_position_size(
    account_value: float,
    max_loss_per_trade: float,
    risk_per_trade_pct: float = 0.02,
) -> int:
    """Calculate how many contracts to trade based on max risk per trade.

    Returns the number of contracts (minimum 1 if risk allows).
    """
    max_risk_dollars = account_value * risk_per_trade_pct
    if max_loss_per_trade <= 0:
        return 0
    contracts = int(max_risk_dollars / abs(max_loss_per_trade))
    return max(contracts, 0)


def compute_portfolio_risk(
    positions: list[OptionPosition],
    balances: AccountBalance,
    limits: Optional[RiskLimits] = None,
) -> dict:
    """Compute a full portfolio risk report."""

    if limits is None:
        limits = DEFAULT_LIMITS

    greeks_data = [
        {
            "quantity": p.quantity,
            "delta": p.greeks.delta,
            "gamma": p.greeks.gamma,
            "theta": p.greeks.theta,
            "vega": p.greeks.vega,
            "rho": p.greeks.rho,
        }
        for p in positions
    ]
    net_greeks = aggregate_greeks(greeks_data)

    total_exposure = sum(abs(p.market_value) for p in positions)
    buying_power_used_pct = (
        (balances.buying_power - balances.cash_available) / balances.buying_power
        if balances.buying_power > 0
        else 0
    )
    cash_reserve_pct = balances.cash_available / balances.total_value if balances.total_value > 0 else 0

    # Sector concentration (grouped by ticker)
    by_ticker: dict[str, float] = {}
    for p in positions:
        by_ticker[p.ticker] = by_ticker.get(p.ticker, 0) + abs(p.market_value)
    sector_concentrations = {
        t: round(v / balances.total_value, 4) if balances.total_value > 0 else 0
        for t, v in by_ticker.items()
    }
    max_concentration = max(sector_concentrations.values()) if sector_concentrations else 0

    # DTE distribution
    dte_buckets = {"0-7": 0, "8-14": 0, "15-30": 0, "31-60": 0, "60+": 0}
    for p in positions:
        dte = p.days_to_expiration
        if dte <= 7:
            dte_buckets["0-7"] += 1
        elif dte <= 14:
            dte_buckets["8-14"] += 1
        elif dte <= 30:
            dte_buckets["15-30"] += 1
        elif dte <= 60:
            dte_buckets["31-60"] += 1
        else:
            dte_buckets["60+"] += 1

    violations = _check_violations(net_greeks, positions, balances, sector_concentrations, limits)

    return {
        "net_greeks": net_greeks.model_dump(),
        "total_exposure": round(total_exposure, 2),
        "buying_power_used_pct": round(buying_power_used_pct, 4),
        "cash_reserve_pct": round(cash_reserve_pct, 4),
        "position_count": len(positions),
        "sector_concentrations": sector_concentrations,
        "max_concentration": round(max_concentration, 4),
        "dte_distribution": dte_buckets,
        "total_unrealized_pnl": round(sum(p.unrealized_pnl for p in positions), 2),
        "total_theta_daily": round(net_greeks.theta, 2),
        "violations": violations,
        "can_trade": len(violations) == 0,
    }


def _check_violations(
    net_greeks: Greeks,
    positions: list[OptionPosition],
    balances: AccountBalance,
    sector_concentrations: dict[str, float],
    limits: RiskLimits,
) -> list[dict]:
    """Check all risk limits and return violations."""

    violations = []

    if abs(net_greeks.delta) > limits.max_portfolio_delta:
        violations.append({
            "rule": "max_portfolio_delta",
            "limit": limits.max_portfolio_delta,
            "current": round(abs(net_greeks.delta), 2),
            "message": f"Net delta {net_greeks.delta:.0f} exceeds limit of +/-{limits.max_portfolio_delta:.0f}",
        })

    if abs(net_greeks.gamma) > limits.max_portfolio_gamma:
        violations.append({
            "rule": "max_portfolio_gamma",
            "limit": limits.max_portfolio_gamma,
            "current": round(abs(net_greeks.gamma), 2),
            "message": f"Net gamma {net_greeks.gamma:.0f} exceeds limit of +/-{limits.max_portfolio_gamma:.0f}",
        })

    if abs(net_greeks.vega) > limits.max_portfolio_vega:
        violations.append({
            "rule": "max_portfolio_vega",
            "limit": limits.max_portfolio_vega,
            "current": round(abs(net_greeks.vega), 2),
            "message": f"Net vega {net_greeks.vega:.0f} exceeds limit of +/-{limits.max_portfolio_vega:.0f}",
        })

    if len(positions) >= limits.max_positions:
        violations.append({
            "rule": "max_positions",
            "limit": limits.max_positions,
            "current": len(positions),
            "message": f"Position count {len(positions)} at/above limit of {limits.max_positions}",
        })

    for ticker, conc in sector_concentrations.items():
        if conc > limits.max_sector_pct:
            violations.append({
                "rule": "max_sector_concentration",
                "limit": limits.max_sector_pct,
                "current": round(conc, 4),
                "message": f"{ticker} concentration {conc:.1%} exceeds limit of {limits.max_sector_pct:.1%}",
            })

    cash_pct = balances.cash_available / balances.total_value if balances.total_value > 0 else 0
    if cash_pct < limits.min_cash_reserve_pct:
        violations.append({
            "rule": "min_cash_reserve",
            "limit": limits.min_cash_reserve_pct,
            "current": round(cash_pct, 4),
            "message": f"Cash reserve {cash_pct:.1%} below minimum {limits.min_cash_reserve_pct:.1%}",
        })

    return violations


def estimate_margin_requirement(
    strategy_type: str,
    legs: list[dict],
    spot_price: float,
) -> float:
    """Rough margin estimate for common strategies.

    For precise margin, use the Fidelity order preview endpoint.
    """

    if strategy_type in ("COVERED_CALL", "CASH_SECURED_PUT"):
        strike = legs[0].get("strike", spot_price)
        return strike * 100

    if strategy_type in ("BULL_CALL_SPREAD", "BEAR_PUT_SPREAD", "BULL_PUT_SPREAD", "BEAR_CALL_SPREAD"):
        strikes = sorted([l["strike"] for l in legs])
        width = strikes[-1] - strikes[0]
        return width * 100

    if strategy_type == "IRON_CONDOR":
        strikes = sorted([l["strike"] for l in legs])
        put_width = strikes[1] - strikes[0]
        call_width = strikes[3] - strikes[2]
        return max(put_width, call_width) * 100

    if strategy_type in ("STRADDLE", "STRANGLE"):
        return spot_price * 0.20 * 100

    return spot_price * 0.15 * 100


def var_estimate(
    positions: list[OptionPosition],
    confidence: float = 0.95,
    days: int = 1,
) -> float:
    """Simplified Value at Risk estimate using delta-normal method.

    Assumes positions are delta-hedged approximation.
    For production, use full Monte Carlo VaR.
    """

    z_score = {0.90: 1.282, 0.95: 1.645, 0.99: 2.326}.get(confidence, 1.645)
    total_dollar_delta = sum(
        p.greeks.delta * p.quantity * 100 * p.underlying_price for p in positions
    )
    avg_vol = 0.20
    if positions:
        vols = [p.implied_volatility for p in positions if p.implied_volatility and p.implied_volatility > 0]
        if vols:
            avg_vol = sum(vols) / len(vols)

    daily_vol = avg_vol / math.sqrt(252) * math.sqrt(days)
    var = abs(total_dollar_delta) * daily_vol * z_score

    return round(var, 2)
