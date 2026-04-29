# Project Alpha -- Automated Options Trading Pipelines

Fully free, open-source n8n pipeline system for automated options trading on Fidelity.

## Stack

| Layer | Tool | Cost |
|---|---|---|
| Pricing / Greeks / Analytics | QuantLib | Free (BSD) |
| Options chain / streaming | fidelity-trader-api | Free (Apache 2.0 + Fidelity account) |
| Historical data fallback | yfinance | Free |
| AI sentiment | Gemini API | Free tier |
| Pipeline engine | n8n (self-hosted) | Free |
| Dashboard | Next.js + PostgreSQL | Free |
| Containerization | Docker | Free |

## Architecture

```
Dashboard (Next.js)  -->  n8n Pipelines  -->  Middleware (FastAPI)  -->  Fidelity
                                                  |
                                              QuantLib
                                          (pricing engine)
```

### Pipelines

- **00-orchestrator** -- Cron-triggered master pipeline, coordinates all others
- **01-scanner** -- Scans watchlist tickers for options opportunities
- **02-analyzer** -- Deep QuantLib analysis (Greeks, IV, POP) + Gemini sentiment
- **03-suggester** -- Ranks and surfaces trade suggestions to dashboard
- **04-executor** -- Places orders via middleware with dry-run safety gate
- **05-monitor** -- Tracks open positions, P&L alerts, expiration warnings
- **06-risk-manager** -- Portfolio-level Greeks, margin, sector exposure checks

### Middleware

Python FastAPI service wrapping:
- `fidelity-trader-api` for brokerage access and real-time market data
- `QuantLib` for options pricing (American via binomial/FD), Greeks, IV surface, POP
- `yfinance` as historical data fallback

### Dashboard

Next.js app with Tailwind + shadcn/ui providing:
- Portfolio overview with P&L charts
- Scanner controls and watchlist management
- Trade suggestion approval/rejection
- Position tracking with live Greeks
- Risk gauges and exposure charts
- Strategy and risk parameter settings

## Quick Start

### 1. Middleware

```bash
cd middleware
docker-compose up -d
```

Requires `.env` with Fidelity credentials (see `middleware/.env.example`).

### 2. n8n Pipelines

Import each JSON file from `pipelines/` into your n8n instance.
Configure HTTP Request nodes to point at your middleware URL.

### 3. Dashboard

```bash
cd dashboard
npm install
npx prisma db push
npm run dev
```

## Safety

- All order placement defaults to **dry-run / preview-only**
- Live execution requires explicit confirmation
- Configurable kill switch on the dashboard
- Portfolio risk limits enforced before every trade
