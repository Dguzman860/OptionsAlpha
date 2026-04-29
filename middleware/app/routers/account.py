from datetime import datetime

from fastapi import APIRouter

from app.models.position import Greeks, PortfolioSummary
from app.services.fidelity_client import fidelity_service
from app.services.greeks_engine import aggregate_greeks

router = APIRouter()


@router.get("/balances")
async def get_balances():
    return await fidelity_service.get_balances()


@router.get("/positions")
async def get_positions():
    return await fidelity_service.get_positions()


@router.get("/summary")
async def get_portfolio_summary():
    balances = await fidelity_service.get_balances()
    positions = await fidelity_service.get_positions()

    total_pnl = sum(p.unrealized_pnl for p in positions)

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

    return PortfolioSummary(
        balances=balances,
        positions=positions,
        total_positions=len(positions),
        total_unrealized_pnl=total_pnl,
        net_greeks=net_greeks,
        last_updated=datetime.now(),
    )
