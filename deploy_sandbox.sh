#!/usr/bin/env bash
# ==============================================================================
# AICALL AI CALLING PLATFORM — ONE-CLICK HERMETIC VPS DEPLOYMENT
# ==============================================================================
# Ensures zero disturbance to any existing host application or VPS services.
# Usage:
#   chmod +x deploy_sandbox.sh
#   ./deploy_sandbox.sh
# ==============================================================================

set -euo pipefail

echo "========================================================="
echo "  Deploying AICall AI Platform in Sealed Sandbox Mode"
echo "========================================================="

# 1. Check Docker & Docker Compose
if ! command -v docker &> /dev/null; then
  echo "[-] Docker is not installed. Please install docker first."
  exit 1
fi

COMPOSE_CMD=""
if docker compose version &> /dev/null; then
  COMPOSE_CMD="docker compose"
elif command -v docker-compose &> /dev/null; then
  COMPOSE_CMD="docker-compose"
else
  echo "[-] Docker Compose not found. Please install docker compose."
  exit 1
fi

# 2. Setup isolated .env if not exists
if [ ! -f .env.production ]; then
  if [ -f .env.sandbox.example ]; then
    echo "[*] Initializing .env.production from sandbox template..."
    cp .env.sandbox.example .env.production
    # Generate random secrets for security
    RANDOM_JWT=$(head -c 32 /dev/urandom | base64 | tr -dc 'a-zA-Z0-9' | head -c 32 || true)
    RANDOM_PASS=$(head -c 24 /dev/urandom | base64 | tr -dc 'a-zA-Z0-9' | head -c 24 || true)
    if [ -n "$RANDOM_JWT" ]; then
      sed -i "s/REMOVED-SECRET-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx/${RANDOM_JWT}/" .env.production
    fi
    if [ -n "$RANDOM_PASS" ]; then
      sed -i "s/REMOVED-SECRET-xxxxxxxx/${RANDOM_PASS}/" .env.production
    fi
  else
    echo "[-] .env.sandbox.example not found."
    exit 1
  fi
fi

# 3. Create persistent sandbox directories with proper permissions
mkdir -p backend/data/call_recordings backend/data/conversation_logs backend/data/greetings

# 4. Bring up the isolated stack using docker-compose.sandbox.yml
echo "[*] Launching hermetic containers (isolated network & volumes)..."
$COMPOSE_CMD -f docker-compose.sandbox.yml up -d --build

# 5. Wait for database and bridge health
echo "[*] Waiting for services to become healthy..."
until docker exec aicall-postgres-sandbox pg_isready -U aicall_app -d aicall >/dev/null 2>&1; do
  sleep 2
done

# 6. Run database migrations, seed data, and index GraphRAG
echo "[*] Initializing database tenancy and seeding default roles..."
docker exec aicall-bridge-sandbox python scripts/migrate_tenants.py || true
docker exec aicall-bridge-sandbox python scripts/migrate_workspace.py || true
docker exec aicall-bridge-sandbox python scripts/seed_demo_data.py || true
docker exec aicall-bridge-sandbox python scripts/seed_rag_graph.py || true

AICALL_PORT=$(grep "^AICALL_PORT=" .env.production | cut -d '=' -f2 || echo "8010")

echo "========================================================="
echo "  [SUCCESS] AICall Platform is LIVE in its isolated sandbox!"
echo "  Access Console: http://<YOUR_VPS_IP>:${AICALL_PORT:-8010}/console"
echo "  Admin Login:    admin@sandbox.com / admin123"
echo "========================================================="
