# AICall AI Calling Platform — Hermetic VPS Sandbox Guide

This guide describes how the AICall AI Calling Platform runs completely self-contained in an isolated sandbox on any VPS (DigitalOcean Droplet, AWS EC2, GCP Compute Engine, Hetzner, Linode, Ubuntu/Debian/CentOS), with **zero host interference** and **zero interference with other applications**.

---

## 1. Zero Interference Guarantees

When deploying on a shared VPS where other services (such as existing PostgreSQL databases, MySQL, Redis, Nginx, or Docker stacks) may already be running:

1. **Private Network Namespace**:
   All inter-service communication (PostgreSQL, AICall AI Bridge, OpenWA WhatsApp) occurs strictly inside an isolated Docker bridge network (`aicall_sandbox_net`). Containers address each other by internal names (`db`, `app`, `openwa`).
2. **No Port Collisions**:
   - The PostgreSQL container **does not expose any ports to the host VPS** (no 5432 or 5433 host binding). Existing databases on the VPS will never collide.
   - The OpenWA container **does not expose any ports to the host VPS**.
   - Only **one configurable port** is published to the host (`AICALL_PORT`, default `8010`). If port `8010` is used by another application, simply change `AICALL_PORT=8085` in `.env.production`.
3. **Volume and Data Isolation**:
   - PostgreSQL storage is held in a dedicated Docker volume `aicall_pgdata`.
   - GraphRAG knowledge graph SQLite database is held in `aicall_rag_data`.
   - Call recordings (.mp3/.wav) are kept in `aicall_recordings`.
   - No data or temporary files are written to host `/tmp`, `/var`, or `/etc`.
4. **Single-Command Lifecycle**:
   - Start: `./deploy_sandbox.sh`
   - Stop without data loss: `docker compose -f docker-compose.sandbox.yml stop`
   - Complete cleanup without leaving residue: `docker compose -f docker-compose.sandbox.yml down -v`

---

## 2. One-Click Quickstart on any VPS

```bash
# 1. Clone repository onto your VPS
git clone https://github.com/CHINMAY-A007/aicall-ai-calling-platform.git
cd aicall-ai-calling-platform

# 2. Make deployment script executable and run
chmod +x deploy_sandbox.sh
./deploy_sandbox.sh
```

The script will automatically:
- Configure `.env.production` with randomized secure secrets.
- Spin up the isolated container network and volumes.
- Run multi-tenant database migrations.
- Seed demo sandbox accounts (828 calls, 1,080 leads, 18 agent sandboxes).
- Build the initial GraphRAG knowledge graph index.
- Expose the console at `http://<YOUR_VPS_IP>:8010/console`.

---

## 3. Reverse Proxy Integration (Optional Nginx/Caddy)

If you already have Nginx or Caddy running on your VPS to manage SSL (`https://yourdomain.com`), proxy to AICall's sandbox port:

```nginx
server {
    server_name call.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8010;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
