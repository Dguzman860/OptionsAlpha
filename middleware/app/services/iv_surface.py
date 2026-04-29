"""QuantLib implied volatility surface construction and querying."""

import logging
from datetime import date, datetime

import QuantLib as ql

from app.models.pricing import IVPoint, IVSurface
from app.services.quantlib_pricer import compute_iv

logger = logging.getLogger(__name__)


def build_iv_surface(
    ticker: str,
    spot_price: float,
    chain_data: dict,
    risk_free_rate: float = 0.045,
) -> IVSurface:
    """Build an IV surface from options chain data.

    chain_data is expected to have 'calls' and 'puts' lists from the Fidelity chain,
    each item having strike, bid, ask, and the expiration being uniform per call.
    For multi-expiration surfaces, call this per expiration and merge.
    """

    points: list[IVPoint] = []
    all_strikes: set[float] = set()
    all_expirations: set[str] = set()

    for side, option_type in [("calls", "CALL"), ("puts", "PUT")]:
        for contract in chain_data.get(side, []):
            strike = contract.get("strike", 0)
            mid_price = (contract.get("bid", 0) + contract.get("ask", 0)) / 2.0
            expiration = contract.get("expiration", chain_data.get("expirations", [""])[0])

            if mid_price <= 0.01 or strike <= 0:
                continue

            iv = contract.get("iv")
            if iv is None or iv <= 0:
                iv = compute_iv(
                    market_price=mid_price,
                    spot=spot_price,
                    strike=strike,
                    expiration=expiration,
                    option_type=option_type,
                    risk_free_rate=risk_free_rate,
                )

            if iv > 0:
                points.append(IVPoint(strike=strike, expiration=expiration, iv=round(iv, 6), option_type=option_type))
                all_strikes.add(strike)
                all_expirations.add(expiration)

    return IVSurface(
        ticker=ticker,
        spot_price=spot_price,
        points=points,
        strikes=sorted(all_strikes),
        expirations=sorted(all_expirations),
    )


def detect_skew_anomalies(surface: IVSurface, threshold: float = 0.05) -> list[dict]:
    """Identify strikes where IV deviates significantly from neighbors.

    Returns list of anomaly dicts with strike, expiration, iv, and deviation info.
    """

    anomalies = []
    by_exp: dict[str, list[IVPoint]] = {}
    for p in surface.points:
        by_exp.setdefault(p.expiration, []).append(p)

    for exp, pts in by_exp.items():
        calls = sorted([p for p in pts if p.option_type == "CALL"], key=lambda x: x.strike)
        puts = sorted([p for p in pts if p.option_type == "PUT"], key=lambda x: x.strike)

        for chain in [calls, puts]:
            for i in range(1, len(chain) - 1):
                expected = (chain[i - 1].iv + chain[i + 1].iv) / 2.0
                deviation = chain[i].iv - expected
                if abs(deviation) > threshold:
                    anomalies.append({
                        "strike": chain[i].strike,
                        "expiration": chain[i].expiration,
                        "option_type": chain[i].option_type,
                        "iv": chain[i].iv,
                        "expected_iv": round(expected, 6),
                        "deviation": round(deviation, 6),
                    })

    return anomalies
