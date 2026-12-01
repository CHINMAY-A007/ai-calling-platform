-- Migration: Create missing mcp_connectors, campaigns, and dnc_list tables with tenant isolation

CREATE TABLE IF NOT EXISTS public.campaigns (
    id text NOT NULL PRIMARY KEY,
    tenant_id text DEFAULT current_setting('app.tenant_id'::text, true) NOT NULL,
    name text NOT NULL,
    role text DEFAULT 'sales_1'::text NOT NULL,
    status text DEFAULT 'draft'::text NOT NULL,
    language_mode text DEFAULT 'mirror'::text NOT NULL,
    default_language text DEFAULT 'en'::text NOT NULL,
    numbers text DEFAULT '[]'::text NOT NULL,
    call_window_start text DEFAULT '09:30'::text NOT NULL,
    call_window_end text DEFAULT '18:30'::text NOT NULL,
    column_schema text DEFAULT '[]'::text NOT NULL,
    settings text DEFAULT '{}'::text NOT NULL,
    created_at text DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS'::text) NOT NULL,
    updated_at text DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS'::text) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_campaigns_tenant ON public.campaigns USING btree (tenant_id);
ALTER TABLE public.campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.campaigns FORCE ROW LEVEL SECURITY;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'campaigns' AND policyname = 'campaigns_tenant_isolation'
    ) THEN
        CREATE POLICY campaigns_tenant_isolation ON public.campaigns
            USING (tenant_id = current_setting('app.tenant_id', true))
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
    END IF;
END $$;


CREATE TABLE IF NOT EXISTS public.dnc_list (
    phone text NOT NULL,
    created_at text DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS'::text),
    tenant_id text DEFAULT current_setting('app.tenant_id'::text, true) NOT NULL,
    PRIMARY KEY (tenant_id, phone)
);

CREATE INDEX IF NOT EXISTS idx_dnc_list_tenant ON public.dnc_list USING btree (tenant_id);
ALTER TABLE public.dnc_list ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dnc_list FORCE ROW LEVEL SECURITY;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'dnc_list' AND policyname = 'dnc_list_tenant_isolation'
    ) THEN
        CREATE POLICY dnc_list_tenant_isolation ON public.dnc_list
            USING (tenant_id = current_setting('app.tenant_id', true))
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
    END IF;
END $$;


CREATE TABLE IF NOT EXISTS public.mcp_connectors (
    id text NOT NULL PRIMARY KEY,
    tenant_id text DEFAULT current_setting('app.tenant_id'::text, true) NOT NULL,
    name text NOT NULL,
    provider text DEFAULT ''::text NOT NULL,
    url text NOT NULL,
    api_key text DEFAULT ''::text NOT NULL,
    secret text DEFAULT ''::text NOT NULL,
    lead_tool text DEFAULT ''::text NOT NULL,
    enabled integer DEFAULT 1 NOT NULL,
    last_sync_at text,
    last_sync_count integer DEFAULT 0 NOT NULL,
    last_error text DEFAULT ''::text NOT NULL,
    created_at text DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS'::text) NOT NULL,
    updated_at text DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS'::text) NOT NULL,
    campaign_id text
);

CREATE INDEX IF NOT EXISTS idx_mcp_connectors_tenant ON public.mcp_connectors USING btree (tenant_id);
ALTER TABLE public.mcp_connectors ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mcp_connectors FORCE ROW LEVEL SECURITY;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'mcp_connectors' AND policyname = 'mcp_connectors_tenant_isolation'
    ) THEN
        CREATE POLICY mcp_connectors_tenant_isolation ON public.mcp_connectors
            USING (tenant_id = current_setting('app.tenant_id', true))
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
    END IF;
END $$;


-- Ensure leads table carries campaign_id and last_called_at for Campaign Workspaces
ALTER TABLE public.leads ADD COLUMN IF NOT EXISTS campaign_id text DEFAULT '';
ALTER TABLE public.leads ADD COLUMN IF NOT EXISTS last_called_at double precision;
CREATE INDEX IF NOT EXISTS idx_leads_campaign_id ON public.leads(campaign_id);
