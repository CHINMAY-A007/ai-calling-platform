"""Campaign workspaces, lead variables and MCP connectors.

Adds:
  * ``campaigns``          an isolated workspace inside a tenant
  * ``leads.campaign_id``  which workspace a lead belongs to
  * ``mcp_connectors``     CRM MCP servers we pull leads from

Run inside the app container:

    python scripts/migrate_workspace.py
"""

from __future__ import annotations

import os
import sys

import psycopg2

ADMIN_DSN = (
    os.getenv("ADMIN_DATABASE_URL")
    or os.getenv("DATABASE_URL")
    or "postgresql://postgres:CHANGE_ME@db:5432/aicall"
)
APP_ROLE = os.getenv("AICALL_DB_ROLE", "aicall_app")
TABLES = ["campaigns", "mcp_connectors"]


def log(msg: str) -> None:
    print(f"[workspace] {msg}", flush=True)


def main() -> int:
    conn = psycopg2.connect(ADMIN_DSN, connect_timeout=15)
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS campaigns (
            id text PRIMARY KEY,
            tenant_id text NOT NULL,
            name text NOT NULL,
            role text NOT NULL DEFAULT 'sales_1',
            status text NOT NULL DEFAULT 'draft',
            language_mode text NOT NULL DEFAULT 'mirror',
            default_language text NOT NULL DEFAULT 'en',
            numbers text NOT NULL DEFAULT '[]',
            call_window_start text NOT NULL DEFAULT '09:30',
            call_window_end text NOT NULL DEFAULT '18:30',
            column_schema text NOT NULL DEFAULT '[]',
            settings text NOT NULL DEFAULT '{}',
            created_at text NOT NULL DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS'),
            updated_at text NOT NULL DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS')
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS mcp_connectors (
            id text PRIMARY KEY,
            tenant_id text NOT NULL,
            name text NOT NULL,
            provider text NOT NULL DEFAULT '',
            url text NOT NULL,
            api_key text NOT NULL DEFAULT '',
            secret text NOT NULL DEFAULT '',
            lead_tool text NOT NULL DEFAULT '',
            enabled integer NOT NULL DEFAULT 1,
            last_sync_at text,
            last_sync_count integer NOT NULL DEFAULT 0,
            last_error text NOT NULL DEFAULT '',
            created_at text NOT NULL DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS'),
            updated_at text NOT NULL DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS')
        )
        """
    )
    for table in TABLES:
        cur.execute(f"ALTER TABLE public.{table} ADD COLUMN IF NOT EXISTS tenant_id text")
        cur.execute(
            f"UPDATE public.{table} SET tenant_id = "
            f"(SELECT id FROM public.tenants ORDER BY created_at, id LIMIT 1) "
            f"WHERE tenant_id IS NULL"
        )
        cur.execute(
            f"ALTER TABLE public.{table} ALTER COLUMN tenant_id "
            f"SET DEFAULT current_setting('app.tenant_id', true)"
        )
        cur.execute(
            f"CREATE INDEX IF NOT EXISTS idx_{table}_tenant ON public.{table}(tenant_id)"
        )
        cur.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        cur.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        cur.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON public.{table}")
        cur.execute(
            f"CREATE POLICY {table}_tenant_isolation ON public.{table} "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
        cur.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.{table} TO {APP_ROLE}")
        cur.execute(f"ALTER TABLE public.{table} OWNER TO {APP_ROLE}")

    # Leads belong to a campaign workspace.
    cur.execute("ALTER TABLE public.leads ADD COLUMN IF NOT EXISTS campaign_id text")
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_leads_campaign ON public.leads(campaign_id)"
    )
    # A connector pulls leads into one campaign.
    cur.execute("ALTER TABLE public.mcp_connectors ADD COLUMN IF NOT EXISTS campaign_id text")

    log("campaigns, mcp_connectors and leads.campaign_id are ready")
    cur.execute("SELECT count(*) FROM public.campaigns")
    log(f"campaigns: {cur.fetchone()[0]}")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
