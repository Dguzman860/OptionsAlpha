from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.routers import account, analysis, market_data, orders, pricing


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize Fidelity client session
    from app.services.fidelity_client import fidelity_service

    await fidelity_service.connect()
    yield
    # Shutdown: clean up
    await fidelity_service.disconnect()


app = FastAPI(
    title="Project Alpha Middleware",
    description="FastAPI bridge to Fidelity brokerage with QuantLib analytics",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(account.router, prefix="/account", tags=["Account"])
app.include_router(orders.router, prefix="/orders", tags=["Orders"])
app.include_router(market_data.router, prefix="/market-data", tags=["Market Data"])
app.include_router(analysis.router, prefix="/analysis", tags=["Analysis"])
app.include_router(pricing.router, prefix="/pricing", tags=["Pricing"])


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "dry_run": settings.dry_run,
        "version": "0.1.0",
    }
