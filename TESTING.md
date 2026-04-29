# Project Alpha - Testing Guide

## Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL (or use Docker)
- Docker & Docker Compose (recommended)

## 1. Start Infrastructure

```bash
cd middleware
docker-compose up -d db
```

This starts PostgreSQL on port 5432.

## 2. Start Middleware (Mock Mode)

Without Fidelity credentials, the middleware runs in mock mode with sample data.

```bash
cd middleware
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Or via Docker:

```bash
cd middleware
docker-compose up -d
```

## 3. Run Integration Tests

```bash
cd middleware
python test_integration.py
```

Tests validate all endpoints: health, account, market data, QuantLib pricing,
Greeks, IV, POP, payoff diagrams, order preview, strategy scanning.

## 4. Start Dashboard

```bash
cd dashboard
npm install
npx prisma generate
npx prisma db push
npm run dev
```

Dashboard runs on http://localhost:3000.

## 5. Import n8n Pipelines

1. Open n8n UI
2. Import > Paste JSON for each file in `pipelines/`
3. Configure HTTP Request nodes to point at `http://localhost:8000`
4. Set environment variables for workflow IDs

## 6. End-to-End Flow (Dry Run)

1. Start middleware (step 2)
2. Start dashboard (step 4)
3. Import and activate the orchestrator pipeline in n8n
4. The orchestrator triggers scanner -> analyzer -> suggester
5. Suggestions appear on the dashboard Suggestions page
6. Approve a suggestion -- executor fires in dry-run mode
7. Monitor pipeline checks positions every 5 minutes
8. Risk manager reports portfolio Greeks every 15 minutes

All order placements default to preview-only (DRY_RUN=true).
