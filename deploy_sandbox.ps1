# ==============================================================================
# AICALL AI CALLING PLATFORM — WINDOWS SANDBOX DEPLOYMENT
# ==============================================================================
$ErrorActionPreference = "Stop"

Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host "  Deploying AICall AI Platform in Sealed Sandbox Mode" -ForegroundColor Cyan
Write-Host "=========================================================" -ForegroundColor Cyan

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "Docker is not installed or not in PATH."
    exit 1
}

if (-not (Test-Path ".env.production")) {
    if (Test-Path ".env.sandbox.example") {
        Write-Host "[*] Initializing .env.production from sandbox template..." -ForegroundColor Yellow
        Copy-Item ".env.sandbox.example" ".env.production"
    }
}

New-Item -ItemType Directory -Force -Path "backend/data/call_recordings" | Out-Null
New-Item -ItemType Directory -Force -Path "backend/data/conversation_logs" | Out-Null
New-Item -ItemType Directory -Force -Path "backend/data/greetings" | Out-Null

Write-Host "[*] Launching hermetic containers..." -ForegroundColor Yellow
docker compose -f docker-compose.sandbox.yml up -d --build

Write-Host "[*] Seeding database and indexing GraphRAG..." -ForegroundColor Yellow
Start-Sleep -Seconds 5
docker exec aicall-bridge-sandbox python scripts/migrate_tenants.py
docker exec aicall-bridge-sandbox python scripts/migrate_workspace.py
docker exec aicall-bridge-sandbox python scripts/seed_demo_data.py
docker exec aicall-bridge-sandbox python scripts/seed_rag_graph.py

Write-Host "=========================================================" -ForegroundColor Green
Write-Host "  [SUCCESS] AICall Platform is LIVE in its isolated sandbox!" -ForegroundColor Green
Write-Host "  Access Console: http://localhost:8010/console" -ForegroundColor White
Write-Host "  Admin Login:    admin@sandbox.com / admin123" -ForegroundColor White
Write-Host "=========================================================" -ForegroundColor Green
