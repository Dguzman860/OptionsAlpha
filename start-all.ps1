$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$middlewareDir = Join-Path $root "middleware"
$dashboardDir = Join-Path $root "dashboard"

Write-Host ""
Write-Host "== Project Alpha: Starting all services ==" -ForegroundColor Cyan
Write-Host "1) Docker services (db, middleware, n8n)"
Write-Host "2) Dashboard (Next.js dev server)"
Write-Host ""

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  throw "Docker CLI not found. Install Docker Desktop and try again."
}

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
  throw "npm not found. Install Node.js and try again."
}

if (-not (Test-Path $middlewareDir)) {
  throw "Missing middleware directory: $middlewareDir"
}

if (-not (Test-Path $dashboardDir)) {
  throw "Missing dashboard directory: $dashboardDir"
}

Push-Location $middlewareDir
Write-Host "Starting Docker stack..." -ForegroundColor Yellow
docker compose up -d
Pop-Location

Push-Location $dashboardDir
Write-Host "Starting dashboard at http://localhost:3000 ..." -ForegroundColor Yellow
npm run dev
Pop-Location
