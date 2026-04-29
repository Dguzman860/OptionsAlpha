"""Integration test script for Project Alpha middleware.

Run with: python test_integration.py
Tests the middleware endpoints in mock mode (no Fidelity credentials needed).
"""

import asyncio
import json
import sys

import httpx

BASE_URL = "http://localhost:8000"


async def main():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30) as client:
        passed = 0
        failed = 0

        async def test(name: str, method: str, url: str, **kwargs):
            nonlocal passed, failed
            try:
                if method == "GET":
                    r = await client.get(url)
                else:
                    r = await client.post(url, **kwargs)

                if r.status_code == 200:
                    data = r.json()
                    print(f"  PASS  {name} ({r.status_code})")
                    passed += 1
                    return data
                else:
                    print(f"  FAIL  {name} - status {r.status_code}: {r.text[:200]}")
                    failed += 1
                    return None
            except Exception as e:
                print(f"  FAIL  {name} - {e}")
                failed += 1
                return None

        print("=" * 60)
        print("Project Alpha - Integration Tests (Dry Run / Mock Mode)")
        print("=" * 60)

        # Health
        print("\n--- Health ---")
        health = await test("Health check", "GET", "/health")
        assert health and health["dry_run"] is True, "Dry run should be enabled"

        # Account
        print("\n--- Account ---")
        await test("Get balances", "GET", "/account/balances")
        await test("Get positions", "GET", "/account/positions")
        await test("Get portfolio summary", "GET", "/account/summary")

        # Market Data
        print("\n--- Market Data ---")
        await test("Get quote AAPL", "GET", "/market-data/quote/AAPL")
        chain = await test("Get options chain AAPL", "GET", "/market-data/options-chain/AAPL")

        # Pricing (QuantLib)
        print("\n--- QuantLib Pricing ---")
        await test("Fair value (American binomial)", "POST", "/pricing/fair-value", json={
            "ticker": "AAPL", "strike": 200, "expiration": "2026-05-16",
            "option_type": "CALL", "spot_price": 195.50, "volatility": 0.28,
            "pricing_model": "american_binomial",
        })
        await test("Fair value (European BS)", "POST", "/pricing/fair-value", json={
            "ticker": "SPX", "strike": 5200, "expiration": "2026-05-16",
            "option_type": "PUT", "spot_price": 5250, "volatility": 0.18,
            "pricing_model": "european_bs",
        })
        await test("Greeks computation", "POST", "/pricing/greeks", json={
            "ticker": "AAPL", "strike": 200, "expiration": "2026-05-16",
            "option_type": "CALL", "spot_price": 195.50, "volatility": 0.28,
        })
        await test("Implied volatility", "POST", "/pricing/iv", json={
            "ticker": "AAPL", "strike": 200, "expiration": "2026-05-16",
            "option_type": "CALL", "market_price": 5.25, "spot_price": 195.50,
        })
        await test("IV surface", "GET", "/pricing/iv-surface/AAPL")
        await test("Probability of profit (single)", "POST", "/pricing/probability-of-profit", json={
            "ticker": "AAPL", "spot_price": 195.50,
            "legs": [{"strike": 200, "option_type": "CALL", "quantity": -1, "position": "SHORT"}],
            "dte_days": 32, "volatility": 0.28,
        })
        await test("Probability of profit (multi-leg)", "POST", "/pricing/probability-of-profit", json={
            "ticker": "AAPL", "spot_price": 195.50,
            "legs": [
                {"strike": 200, "option_type": "CALL", "quantity": -1},
                {"strike": 210, "option_type": "CALL", "quantity": 1},
            ],
            "net_credit_debit": 230, "dte_days": 32, "volatility": 0.28,
        })
        await test("Payoff diagram", "POST", "/pricing/payoff-diagram", json={
            "ticker": "AAPL", "spot_price": 195.50,
            "legs": [
                {"strike": 190, "option_type": "PUT", "quantity": -1, "premium": 2.65},
                {"strike": 200, "option_type": "CALL", "quantity": -1, "premium": 2.95},
            ],
        })

        # Orders
        print("\n--- Orders (Dry Run) ---")
        await test("Order preview", "POST", "/orders/preview", json={
            "legs": [{"ticker": "AAPL", "expiration": "2026-05-16", "strike": 200, "option_type": "CALL", "action": "SELL_TO_OPEN", "quantity": 1}],
            "order_type": "LIMIT", "limit_price": 2.95, "dry_run": True,
        })
        await test("Order execute (dry run)", "POST", "/orders/execute", json={
            "legs": [{"ticker": "AAPL", "expiration": "2026-05-16", "strike": 200, "option_type": "CALL", "action": "SELL_TO_OPEN", "quantity": 1}],
            "order_type": "LIMIT", "limit_price": 2.95, "dry_run": True,
        })
        await test("Order status", "GET", "/orders/status")

        # Analysis
        print("\n--- Strategy Analysis ---")
        await test("Scan AAPL all strategies", "GET", "/analysis/scan/AAPL?strategies=all")
        await test("Evaluate covered call", "GET", "/analysis/strategy/COVERED_CALL?ticker=AAPL")
        await test("Evaluate iron condor", "GET", "/analysis/strategy/IRON_CONDOR?ticker=AAPL")

        # Summary
        print("\n" + "=" * 60)
        print(f"Results: {passed} passed, {failed} failed, {passed + failed} total")
        print("=" * 60)

        if failed > 0:
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
