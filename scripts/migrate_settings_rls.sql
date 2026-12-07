-- Migration: row-level security for per-tenant settings tables (report I1).
-- Run once as a database owner/superuser:
--   psql "$DATABASE_URL" -f scripts/migrate_settings_rls.sql
-- Idempotent. The runtime role must NOT be the table owner and must NOT have
-- BYPASSRLS, or these policies do nothing (report I4).

ALTER TABLE public.llm_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.llm_settings FORCE ROW LEVEL SECURITY;
ALTER TABLE public.telephony_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.telephony_settings FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_llm ON public.llm_settings;
CREATE POLICY tenant_isolation_llm ON public.llm_settings
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

DROP POLICY IF EXISTS tenant_isolation_telephony ON public.telephony_settings;
CREATE POLICY tenant_isolation_telephony ON public.telephony_settings
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
