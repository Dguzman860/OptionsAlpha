"""Strategy evaluation engine powered by QuantLib.

Evaluates options strategies: covered calls, CSPs, spreads, iron condors,
straddles/strangles, the wheel, and LEAPS.
"""

import logging
from datetime import datetime
from typing import Optional

from app.models.position import Greeks
from app.models.pricing import PricingRequest
from app.models.signal import ScanResult, TradeSignal
from app.models.trade import OptionLeg, OrderAction, StrategyType
from app.services.fidelity_client import fidelity_service
from app.services.greeks_engine import compute_contract_greeks
from app.services.probability import expected_value, probability_of_profit_bs, probability_of_profit_mc
from app.services.quantlib_pricer import price_option

logger = logging.getLogger(__name__)

# Minimum filters for candidate contracts
MIN_VOLUME = 10
MIN_OI = 50
MAX_BID_ASK_SPREAD_PCT = 0.15
DTE_RANGE = (7, 60)
LEAPS_DTE_MIN = 180


async def evaluate_strategy(
    strategy_type: StrategyType,
    ticker: str,
    expiration: Optional[str] = None,
) -> list[TradeSignal]:
    """Evaluate a single strategy type for a ticker and return scored signals."""

    chain = await fidelity_service.get_options_chain(ticker, expiration)
    spot = chain.get("underlying_price", 0)
    if spot <= 0:
        return []

    calls = chain.get("calls", [])
    puts = chain.get("puts", [])
    exp = expiration or (chain.get("expirations", [""])[0] if chain.get("expirations") else "")

    evaluators = {
        StrategyType.COVERED_CALL: _eval_covered_calls,
        StrategyType.CASH_SECURED_PUT: _eval_cash_secured_puts,
        StrategyType.BULL_CALL_SPREAD: _eval_bull_call_spread,
        StrategyType.BEAR_PUT_SPREAD: _eval_bear_put_spread,
        StrategyType.BULL_PUT_SPREAD: _eval_bull_put_spread,
        StrategyType.BEAR_CALL_SPREAD: _eval_bear_call_spread,
        StrategyType.IRON_CONDOR: _eval_iron_condor,
        StrategyType.STRADDLE: _eval_straddle,
        StrategyType.STRANGLE: _eval_strangle,
        StrategyType.WHEEL: _eval_covered_calls,
        StrategyType.LEAP: _eval_leaps,
    }

    evaluator = evaluators.get(strategy_type)
    if not evaluator:
        return []

    return evaluator(ticker, spot, calls, puts, exp)


async def scan_all_strategies(
    ticker: str,
    strategies: list[StrategyType],
) -> ScanResult:
    """Scan a ticker across multiple strategy types."""

    start = datetime.now()
    all_candidates: list[TradeSignal] = []

    for strat in strategies:
        try:
            signals = await evaluate_strategy(strat, ticker)
            all_candidates.extend(signals)
        except Exception as e:
            logger.error(f"Error evaluating {strat.value} for {ticker}: {e}")

    all_candidates.sort(key=lambda s: s.score, reverse=True)
    elapsed = int((datetime.now() - start).total_seconds() * 1000)

    quote = await fidelity_service.get_quote(ticker)
    spot = quote.get("last", 0)

    return ScanResult(
        ticker=ticker,
        underlying_price=spot,
        candidates=all_candidates[:20],
        scan_duration_ms=elapsed,
    )


def _filter_contract(contract: dict) -> bool:
    """Basic liquidity filter."""
    vol = contract.get("volume", 0) or 0
    oi = contract.get("oi", 0) or 0
    bid = contract.get("bid", 0) or 0
    ask = contract.get("ask", 0) or 0

    if vol < MIN_VOLUME or oi < MIN_OI:
        return False
    if bid <= 0 or ask <= 0:
        return False
    if (ask - bid) / ask > MAX_BID_ASK_SPREAD_PCT:
        return False
    return True


def _mid_price(contract: dict) -> float:
    return (contract.get("bid", 0) + contract.get("ask", 0)) / 2.0


def _dte_from_exp(expiration: str) -> int:
    try:
        exp_date = datetime.strptime(expiration, "%Y-%m-%d").date()
        return (exp_date - datetime.now().date()).days
    except (ValueError, TypeError):
        return 30


def _score_signal(pop: float, rr_ratio: float, iv_rank: float = 0.5) -> float:
    """Composite score: weighted blend of POP, risk/reward, and IV rank."""
    return round(pop * 0.4 + min(rr_ratio, 3.0) / 3.0 * 0.35 + iv_rank * 0.25, 4)


# ---------------------------------------------------------------------------
# Strategy evaluators
# ---------------------------------------------------------------------------

def _eval_covered_calls(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Covered call: own 100 shares, sell OTM call."""

    signals = []
    dte = _dte_from_exp(expiration)
    if not (DTE_RANGE[0] <= dte <= DTE_RANGE[1]):
        return signals

    for c in calls:
        if not _filter_contract(c):
            continue
        strike = c["strike"]
        if strike <= spot:
            continue

        premium = _mid_price(c)
        max_profit = (strike - spot + premium) * 100
        max_loss = (spot - premium) * 100
        pop = probability_of_profit_bs(spot, strike, dte / 365.0, c.get("iv", 0.25), option_type="CALL", position="SHORT")
        rr = max_profit / max_loss if max_loss > 0 else 0

        greeks = Greeks(
            delta=-(c.get("delta", 0)),
            gamma=-(c.get("gamma", 0)),
            theta=-(c.get("theta", 0)),
            vega=-(c.get("vega", 0)),
        )

        signals.append(TradeSignal(
            ticker=ticker,
            strategy_type=StrategyType.COVERED_CALL,
            legs=[OptionLeg(
                ticker=ticker, expiration=expiration, strike=strike,
                option_type="CALL", action=OrderAction.SELL_TO_OPEN, quantity=1,
            )],
            max_profit=round(max_profit, 2),
            max_loss=round(-max_loss, 2),
            probability_of_profit=pop,
            risk_reward_ratio=round(rr, 4),
            iv_rank=c.get("iv", 0.25),
            greeks=greeks,
            score=_score_signal(pop, rr, c.get("iv", 0.25)),
            notes=f"Sell {strike}C @ {premium:.2f}, DTE={dte}",
        ))

    return sorted(signals, key=lambda s: s.score, reverse=True)[:5]


def _eval_cash_secured_puts(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Cash-secured put: sell OTM put, secured by cash."""

    signals = []
    dte = _dte_from_exp(expiration)
    if not (DTE_RANGE[0] <= dte <= DTE_RANGE[1]):
        return signals

    for p in puts:
        if not _filter_contract(p):
            continue
        strike = p["strike"]
        if strike >= spot:
            continue

        premium = _mid_price(p)
        max_profit = premium * 100
        max_loss = (strike - premium) * 100
        pop = probability_of_profit_bs(spot, strike, dte / 365.0, p.get("iv", 0.25), option_type="PUT", position="SHORT")
        rr = max_profit / max_loss if max_loss > 0 else 0

        signals.append(TradeSignal(
            ticker=ticker,
            strategy_type=StrategyType.CASH_SECURED_PUT,
            legs=[OptionLeg(
                ticker=ticker, expiration=expiration, strike=strike,
                option_type="PUT", action=OrderAction.SELL_TO_OPEN, quantity=1,
            )],
            max_profit=round(max_profit, 2),
            max_loss=round(-max_loss, 2),
            probability_of_profit=pop,
            risk_reward_ratio=round(rr, 4),
            iv_rank=p.get("iv", 0.25),
            greeks=Greeks(delta=-(p.get("delta", 0)), gamma=-(p.get("gamma", 0)), theta=-(p.get("theta", 0)), vega=-(p.get("vega", 0))),
            score=_score_signal(pop, rr, p.get("iv", 0.25)),
            notes=f"Sell {strike}P @ {premium:.2f}, DTE={dte}",
        ))

    return sorted(signals, key=lambda s: s.score, reverse=True)[:5]


def _eval_bull_call_spread(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Bull call spread: buy lower strike call, sell higher strike call."""

    signals = []
    dte = _dte_from_exp(expiration)
    filtered = [c for c in calls if _filter_contract(c)]
    filtered.sort(key=lambda c: c["strike"])

    for i in range(len(filtered) - 1):
        long_c = filtered[i]
        short_c = filtered[i + 1]
        long_strike = long_c["strike"]
        short_strike = short_c["strike"]

        if long_strike >= spot or short_strike <= long_strike:
            continue

        debit = _mid_price(long_c) - _mid_price(short_c)
        if debit <= 0:
            continue

        width = short_strike - long_strike
        max_profit = (width - debit) * 100
        max_loss = debit * 100

        pop = probability_of_profit_mc(
            spot=spot, legs=[
                {"strike": long_strike, "option_type": "CALL", "quantity": 1},
                {"strike": short_strike, "option_type": "CALL", "quantity": -1},
            ],
            net_credit_debit=-debit * 100, dte_years=dte / 365.0,
            volatility=(long_c.get("iv", 0.25) + short_c.get("iv", 0.25)) / 2,
        )
        rr = max_profit / max_loss if max_loss > 0 else 0

        signals.append(TradeSignal(
            ticker=ticker,
            strategy_type=StrategyType.BULL_CALL_SPREAD,
            legs=[
                OptionLeg(ticker=ticker, expiration=expiration, strike=long_strike, option_type="CALL", action=OrderAction.BUY_TO_OPEN, quantity=1),
                OptionLeg(ticker=ticker, expiration=expiration, strike=short_strike, option_type="CALL", action=OrderAction.SELL_TO_OPEN, quantity=1),
            ],
            max_profit=round(max_profit, 2),
            max_loss=round(-max_loss, 2),
            probability_of_profit=pop,
            risk_reward_ratio=round(rr, 4),
            score=_score_signal(pop, rr),
            notes=f"Buy {long_strike}C / Sell {short_strike}C, debit={debit:.2f}",
        ))

    return sorted(signals, key=lambda s: s.score, reverse=True)[:5]


def _eval_bear_put_spread(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Bear put spread: buy higher strike put, sell lower strike put."""

    signals = []
    dte = _dte_from_exp(expiration)
    filtered = [p for p in puts if _filter_contract(p)]
    filtered.sort(key=lambda p: p["strike"])

    for i in range(len(filtered) - 1):
        short_p = filtered[i]
        long_p = filtered[i + 1]
        short_strike = short_p["strike"]
        long_strike = long_p["strike"]

        if long_strike <= spot * 0.95:
            continue

        debit = _mid_price(long_p) - _mid_price(short_p)
        if debit <= 0:
            continue

        width = long_strike - short_strike
        max_profit = (width - debit) * 100
        max_loss = debit * 100
        rr = max_profit / max_loss if max_loss > 0 else 0

        pop = probability_of_profit_mc(
            spot=spot, legs=[
                {"strike": long_strike, "option_type": "PUT", "quantity": 1},
                {"strike": short_strike, "option_type": "PUT", "quantity": -1},
            ],
            net_credit_debit=-debit * 100, dte_years=dte / 365.0,
            volatility=(long_p.get("iv", 0.25) + short_p.get("iv", 0.25)) / 2,
        )

        signals.append(TradeSignal(
            ticker=ticker,
            strategy_type=StrategyType.BEAR_PUT_SPREAD,
            legs=[
                OptionLeg(ticker=ticker, expiration=expiration, strike=long_strike, option_type="PUT", action=OrderAction.BUY_TO_OPEN, quantity=1),
                OptionLeg(ticker=ticker, expiration=expiration, strike=short_strike, option_type="PUT", action=OrderAction.SELL_TO_OPEN, quantity=1),
            ],
            max_profit=round(max_profit, 2),
            max_loss=round(-max_loss, 2),
            probability_of_profit=pop,
            risk_reward_ratio=round(rr, 4),
            score=_score_signal(pop, rr),
            notes=f"Buy {long_strike}P / Sell {short_strike}P, debit={debit:.2f}",
        ))

    return sorted(signals, key=lambda s: s.score, reverse=True)[:5]


def _eval_bull_put_spread(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Bull put spread (credit): sell higher strike put, buy lower strike put."""

    signals = []
    dte = _dte_from_exp(expiration)
    filtered = [p for p in puts if _filter_contract(p)]
    filtered.sort(key=lambda p: p["strike"])

    for i in range(len(filtered) - 1):
        long_p = filtered[i]
        short_p = filtered[i + 1]
        long_strike = long_p["strike"]
        short_strike = short_p["strike"]

        if short_strike >= spot:
            continue

        credit = _mid_price(short_p) - _mid_price(long_p)
        if credit <= 0:
            continue

        width = short_strike - long_strike
        max_profit = credit * 100
        max_loss = (width - credit) * 100
        rr = max_profit / max_loss if max_loss > 0 else 0

        pop = probability_of_profit_mc(
            spot=spot, legs=[
                {"strike": short_strike, "option_type": "PUT", "quantity": -1},
                {"strike": long_strike, "option_type": "PUT", "quantity": 1},
            ],
            net_credit_debit=credit * 100, dte_years=dte / 365.0,
            volatility=(long_p.get("iv", 0.25) + short_p.get("iv", 0.25)) / 2,
        )

        signals.append(TradeSignal(
            ticker=ticker,
            strategy_type=StrategyType.BULL_PUT_SPREAD,
            legs=[
                OptionLeg(ticker=ticker, expiration=expiration, strike=short_strike, option_type="PUT", action=OrderAction.SELL_TO_OPEN, quantity=1),
                OptionLeg(ticker=ticker, expiration=expiration, strike=long_strike, option_type="PUT", action=OrderAction.BUY_TO_OPEN, quantity=1),
            ],
            max_profit=round(max_profit, 2),
            max_loss=round(-max_loss, 2),
            probability_of_profit=pop,
            risk_reward_ratio=round(rr, 4),
            score=_score_signal(pop, rr),
            notes=f"Sell {short_strike}P / Buy {long_strike}P, credit={credit:.2f}",
        ))

    return sorted(signals, key=lambda s: s.score, reverse=True)[:5]


def _eval_bear_call_spread(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Bear call spread (credit): sell lower strike call, buy higher strike call."""

    signals = []
    dte = _dte_from_exp(expiration)
    filtered = [c for c in calls if _filter_contract(c)]
    filtered.sort(key=lambda c: c["strike"])

    for i in range(len(filtered) - 1):
        short_c = filtered[i]
        long_c = filtered[i + 1]
        short_strike = short_c["strike"]
        long_strike = long_c["strike"]

        if short_strike <= spot:
            continue

        credit = _mid_price(short_c) - _mid_price(long_c)
        if credit <= 0:
            continue

        width = long_strike - short_strike
        max_profit = credit * 100
        max_loss = (width - credit) * 100
        rr = max_profit / max_loss if max_loss > 0 else 0

        pop = probability_of_profit_mc(
            spot=spot, legs=[
                {"strike": short_strike, "option_type": "CALL", "quantity": -1},
                {"strike": long_strike, "option_type": "CALL", "quantity": 1},
            ],
            net_credit_debit=credit * 100, dte_years=dte / 365.0,
            volatility=(short_c.get("iv", 0.25) + long_c.get("iv", 0.25)) / 2,
        )

        signals.append(TradeSignal(
            ticker=ticker,
            strategy_type=StrategyType.BEAR_CALL_SPREAD,
            legs=[
                OptionLeg(ticker=ticker, expiration=expiration, strike=short_strike, option_type="CALL", action=OrderAction.SELL_TO_OPEN, quantity=1),
                OptionLeg(ticker=ticker, expiration=expiration, strike=long_strike, option_type="CALL", action=OrderAction.BUY_TO_OPEN, quantity=1),
            ],
            max_profit=round(max_profit, 2),
            max_loss=round(-max_loss, 2),
            probability_of_profit=pop,
            risk_reward_ratio=round(rr, 4),
            score=_score_signal(pop, rr),
            notes=f"Sell {short_strike}C / Buy {long_strike}C, credit={credit:.2f}",
        ))

    return sorted(signals, key=lambda s: s.score, reverse=True)[:5]


def _eval_iron_condor(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Iron condor: bull put spread + bear call spread."""

    signals = []
    dte = _dte_from_exp(expiration)

    f_puts = sorted([p for p in puts if _filter_contract(p)], key=lambda x: x["strike"])
    f_calls = sorted([c for c in calls if _filter_contract(c)], key=lambda x: x["strike"])

    otm_puts = [p for p in f_puts if p["strike"] < spot * 0.97]
    otm_calls = [c for c in f_calls if c["strike"] > spot * 1.03]

    if len(otm_puts) < 2 or len(otm_calls) < 2:
        return signals

    for pi in range(len(otm_puts) - 1):
        long_put = otm_puts[pi]
        short_put = otm_puts[pi + 1]

        for ci in range(len(otm_calls) - 1):
            short_call = otm_calls[ci]
            long_call = otm_calls[ci + 1]

            put_credit = _mid_price(short_put) - _mid_price(long_put)
            call_credit = _mid_price(short_call) - _mid_price(long_call)
            total_credit = put_credit + call_credit

            if total_credit <= 0:
                continue

            put_width = short_put["strike"] - long_put["strike"]
            call_width = long_call["strike"] - short_call["strike"]
            max_width = max(put_width, call_width)
            max_loss = (max_width - total_credit) * 100
            max_profit = total_credit * 100

            rr = max_profit / max_loss if max_loss > 0 else 0
            avg_iv = sum(c.get("iv", 0.25) for c in [long_put, short_put, short_call, long_call]) / 4

            pop = probability_of_profit_mc(
                spot=spot, legs=[
                    {"strike": long_put["strike"], "option_type": "PUT", "quantity": 1},
                    {"strike": short_put["strike"], "option_type": "PUT", "quantity": -1},
                    {"strike": short_call["strike"], "option_type": "CALL", "quantity": -1},
                    {"strike": long_call["strike"], "option_type": "CALL", "quantity": 1},
                ],
                net_credit_debit=total_credit * 100, dte_years=dte / 365.0, volatility=avg_iv,
            )

            signals.append(TradeSignal(
                ticker=ticker,
                strategy_type=StrategyType.IRON_CONDOR,
                legs=[
                    OptionLeg(ticker=ticker, expiration=expiration, strike=long_put["strike"], option_type="PUT", action=OrderAction.BUY_TO_OPEN, quantity=1),
                    OptionLeg(ticker=ticker, expiration=expiration, strike=short_put["strike"], option_type="PUT", action=OrderAction.SELL_TO_OPEN, quantity=1),
                    OptionLeg(ticker=ticker, expiration=expiration, strike=short_call["strike"], option_type="CALL", action=OrderAction.SELL_TO_OPEN, quantity=1),
                    OptionLeg(ticker=ticker, expiration=expiration, strike=long_call["strike"], option_type="CALL", action=OrderAction.BUY_TO_OPEN, quantity=1),
                ],
                max_profit=round(max_profit, 2),
                max_loss=round(-max_loss, 2),
                probability_of_profit=pop,
                risk_reward_ratio=round(rr, 4),
                score=_score_signal(pop, rr, avg_iv),
                notes=f"IC {long_put['strike']}P/{short_put['strike']}P/{short_call['strike']}C/{long_call['strike']}C, credit={total_credit:.2f}",
            ))
            if len(signals) >= 5:
                break
        if len(signals) >= 5:
            break

    return sorted(signals, key=lambda s: s.score, reverse=True)[:5]


def _eval_straddle(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Long straddle: buy ATM call + ATM put."""

    signals = []
    dte = _dte_from_exp(expiration)

    atm_call = min(calls, key=lambda c: abs(c["strike"] - spot), default=None)
    atm_put = min(puts, key=lambda p: abs(p["strike"] - spot), default=None)

    if not atm_call or not atm_put or not _filter_contract(atm_call) or not _filter_contract(atm_put):
        return signals

    strike = atm_call["strike"]
    total_debit = _mid_price(atm_call) + _mid_price(atm_put)
    max_loss = total_debit * 100

    pop = probability_of_profit_mc(
        spot=spot, legs=[
            {"strike": strike, "option_type": "CALL", "quantity": 1},
            {"strike": strike, "option_type": "PUT", "quantity": 1},
        ],
        net_credit_debit=-total_debit * 100, dte_years=dte / 365.0,
        volatility=(atm_call.get("iv", 0.25) + atm_put.get("iv", 0.25)) / 2,
    )

    signals.append(TradeSignal(
        ticker=ticker,
        strategy_type=StrategyType.STRADDLE,
        legs=[
            OptionLeg(ticker=ticker, expiration=expiration, strike=strike, option_type="CALL", action=OrderAction.BUY_TO_OPEN, quantity=1),
            OptionLeg(ticker=ticker, expiration=expiration, strike=strike, option_type="PUT", action=OrderAction.BUY_TO_OPEN, quantity=1),
        ],
        max_profit=None,
        max_loss=round(-max_loss, 2),
        probability_of_profit=pop,
        risk_reward_ratio=None,
        score=_score_signal(pop, 1.5),
        notes=f"Long straddle {strike}, debit={total_debit:.2f}",
    ))

    return signals


def _eval_strangle(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """Long strangle: buy OTM call + OTM put."""

    signals = []
    dte = _dte_from_exp(expiration)

    otm_calls = sorted([c for c in calls if _filter_contract(c) and c["strike"] > spot * 1.02], key=lambda c: c["strike"])
    otm_puts = sorted([p for p in puts if _filter_contract(p) and p["strike"] < spot * 0.98], key=lambda p: -p["strike"])

    if not otm_calls or not otm_puts:
        return signals

    call = otm_calls[0]
    put = otm_puts[0]

    total_debit = _mid_price(call) + _mid_price(put)
    max_loss = total_debit * 100

    pop = probability_of_profit_mc(
        spot=spot, legs=[
            {"strike": call["strike"], "option_type": "CALL", "quantity": 1},
            {"strike": put["strike"], "option_type": "PUT", "quantity": 1},
        ],
        net_credit_debit=-total_debit * 100, dte_years=dte / 365.0,
        volatility=(call.get("iv", 0.25) + put.get("iv", 0.25)) / 2,
    )

    signals.append(TradeSignal(
        ticker=ticker,
        strategy_type=StrategyType.STRANGLE,
        legs=[
            OptionLeg(ticker=ticker, expiration=expiration, strike=call["strike"], option_type="CALL", action=OrderAction.BUY_TO_OPEN, quantity=1),
            OptionLeg(ticker=ticker, expiration=expiration, strike=put["strike"], option_type="PUT", action=OrderAction.BUY_TO_OPEN, quantity=1),
        ],
        max_profit=None,
        max_loss=round(-max_loss, 2),
        probability_of_profit=pop,
        score=_score_signal(pop, 1.5),
        notes=f"Long strangle {put['strike']}P/{call['strike']}C, debit={total_debit:.2f}",
    ))

    return signals


def _eval_leaps(
    ticker: str, spot: float, calls: list, puts: list, expiration: str,
) -> list[TradeSignal]:
    """LEAPS: long-dated ITM/ATM calls as stock replacement."""

    signals = []
    dte = _dte_from_exp(expiration)
    if dte < LEAPS_DTE_MIN:
        return signals

    itm_calls = [c for c in calls if _filter_contract(c) and c["strike"] <= spot * 0.90]
    itm_calls.sort(key=lambda c: c["strike"], reverse=True)

    for c in itm_calls[:3]:
        premium = _mid_price(c)
        delta = c.get("delta", 0.80)
        intrinsic = spot - c["strike"]
        time_value = premium - intrinsic

        pop = probability_of_profit_bs(
            spot, c["strike"] + premium, dte / 365.0, c.get("iv", 0.25),
            option_type="CALL", position="LONG",
        )

        signals.append(TradeSignal(
            ticker=ticker,
            strategy_type=StrategyType.LEAP,
            legs=[OptionLeg(
                ticker=ticker, expiration=expiration, strike=c["strike"],
                option_type="CALL", action=OrderAction.BUY_TO_OPEN, quantity=1,
            )],
            max_profit=None,
            max_loss=round(-premium * 100, 2),
            probability_of_profit=pop,
            iv_rank=c.get("iv", 0.25),
            greeks=Greeks(delta=delta, gamma=c.get("gamma", 0), theta=c.get("theta", 0), vega=c.get("vega", 0)),
            score=_score_signal(pop, 2.0, c.get("iv", 0.25)),
            notes=f"LEAP {c['strike']}C @ {premium:.2f}, delta={delta:.2f}, time_value={time_value:.2f}, DTE={dte}",
        ))

    return signals
