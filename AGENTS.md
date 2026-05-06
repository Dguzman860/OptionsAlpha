# Project Alpha - Development Guide

## Overview

Automated options trading pipeline system with three services:
- **Middleware** (FastAPI on port 8000) — QuantLib pricing engine + brokerage API wrapper
- **Dashboard** (Next.js on port 3000) — Portfolio management UI
- **n8n** (port 5678) — Workflow automation pipelines

All services share a PostgreSQL database (port 5433 externally, 5432 inside Docker).

## Cursor Cloud specific instructions

### Services startup order

1. Start Docker daemon: `dockerd &` (wait ~3s for socket)
2. Start PostgreSQL + n8n: `cd /workspace/middleware && docker compose up -d`
3. Start middleware: `DATABASE_URL=postgresql://alpha:alpha@localhost:5433/alpha uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` (from `/workspace/middleware`)
4. Start dashboard: `DATABASE_URL=postgresql://alpha:alpha@localhost:5433/alpha MIDDLEWARE_URL=http://localhost:8000 npm run dev` (from `/workspace/dashboard`)

### Important caveats

- The middleware runs in **mock mode** without Fidelity credentials — this is normal for development and returns realistic sample data.
- `DRY_RUN=true` is the default — no real orders are placed.
- The n8n container needs a separate `n8n` database. If starting fresh, create it: `docker compose exec db psql -U alpha -c "CREATE DATABASE n8n OWNER alpha;"`
- Database URL uses port **5433** (not 5432) because Docker maps 5433→5432 to avoid host conflicts.
- Use `python3` (not `python`) to run Python scripts.
- ESLint 8 is required for lint — Next.js 14 is not compatible with ESLint 9+.

### Key commands

| Task | Command | Directory |
|------|---------|-----------|
| Lint | `npm run lint` | `dashboard/` |
| Integration tests | `python3 test_integration.py` | `middleware/` |
| Build dashboard | `npm run build` | `dashboard/` |
| Push DB schema | `DATABASE_URL=postgresql://alpha:alpha@localhost:5433/alpha npx prisma db push` | `dashboard/` |
| Generate Prisma client | `npx prisma generate` | `dashboard/` |
| Check container status | `docker compose ps` | `middleware/` |
| View API docs | http://localhost:8000/docs | — |

### Docker configuration

The `middleware/docker-compose.yml` runs PostgreSQL 16, n8n, and optionally the middleware container. For local dev, run middleware natively (faster hot-reload) and only use Docker for PostgreSQL + n8n.

Docker requires `fuse-overlayfs` storage driver and `iptables-legacy` in Cloud Agent VMs (already configured in daemon.json and alternatives).
