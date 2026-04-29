from fastapi import APIRouter, HTTPException

from app.config import settings
from app.models.trade import OrderRequest, OrderResult
from app.services.fidelity_client import fidelity_service

router = APIRouter()


@router.post("/preview")
async def preview_order(order: OrderRequest) -> OrderResult:
    order.dry_run = True
    return await fidelity_service.preview_order(order)


@router.post("/execute")
async def execute_order(order: OrderRequest) -> OrderResult:
    if settings.dry_run:
        order.dry_run = True
    return await fidelity_service.execute_order(order)


@router.post("/cancel/{order_id}")
async def cancel_order(order_id: str) -> OrderResult:
    if not fidelity_service.is_connected:
        raise HTTPException(status_code=503, detail="Not connected to Fidelity")
    return await fidelity_service.cancel_order(order_id)


@router.get("/status")
async def order_status():
    return {
        "connected": fidelity_service.is_connected,
        "dry_run": settings.dry_run,
        "message": "All orders are preview-only" if settings.dry_run else "LIVE TRADING ENABLED",
    }
