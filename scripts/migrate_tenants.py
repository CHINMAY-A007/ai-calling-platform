"""AICall tenancy migration (run once, as the database owner).

What it does:
  1. Creates ``tenants`` and ``tenant_users``.
  2. Creates the first tenant and attaches every existing row to it, so the
     current prompts, RAG and history are preserved without loss.
  3. Adds ``tenant_id`` to every table, makes it the default, and turns on
     row level security. A query physically cannot read or write another
     tenant's rows, even if a handler forgets a where clause.
  4. Creates the unprivileged application role and hands it the tables.
  5. Creates the small set of privileged helpers the app needs: creating a
     tenant, finding a user, issuing and consuming a reset token.

Run inside the app container:

    python scripts/migrate_tenants.py

The admin DSN comes from ADMIN_DATABASE_URL, or DATABASE_URL when it points
at the owner role.
"""

from __future__ import annotations

import os
import sys
import uuid

import psycopg2

ADMIN_DSN = (
    os.getenv("ADMIN_DATABASE_URL")
    or os.getenv("DATABASE_URL")
    or "postgresql://postgres:CHANGE_ME@db:5432/aicall"
)
APP_ROLE = os.getenv("AICALL_DB_ROLE", "aicall_app")
APP_PASSWORD = os.getenv("AICALL_DB_PASSWORD", "aicall_app")
FIRST_TENANT_NAME = (os.getenv("FIRST_TENANT_NAME") or "AICall").strip() or "AICall"
FIRST_TENANT_TZ = (os.getenv("FIRST_TENANT_TZ") or "Asia/Kolkata").strip()

# Every table that holds tenant data. The order matters: parents first.
TABLES = [
    "role_state",
    "agents",
    "agent_leads",
    "app_meta",
    "leads",
    "call_attempts",
    "manual_calls",
    "incoming_calls",
    "scheduled_callbacks",
    "schedules",
    "cases",
    "virtual_meets",
    "dnc_list",
    "notifications",
    "conversation_messages",
]

# Tables whose primary key must become composite with tenant_id.
COMPOSITE_PK = {
    "role_state": ("role",),
    "app_meta": ("key",),
    "dnc_list": ("phone",),
    "agents": ("id",),
}


def log(msg: str) -> None:
    print(f"[migrate] {msg}", flush=True)


def main() -> int:
    conn = psycopg2.connect(ADMIN_DSN, connect_timeout=15)
    conn.autocommit = True
    cur = conn.cursor()

    # --- 1. tenants + tenant_users ---------------------------------------
    log("creating tenants and tenant_users")
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tenants (
            id text PRIMARY KEY,
            name text NOT NULL,
            slug text NOT NULL UNIQUE,
            timezone text NOT NULL DEFAULT 'Asia/Kolkata',
            default_language text NOT NULL DEFAULT 'en',
            language_mode text NOT NULL DEFAULT 'mirror',
            allowed_languages text NOT NULL DEFAULT '',
            created_at text NOT NULL DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS')
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tenant_users (
            id integer PRIMARY KEY,
            tenant_id text NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
            name text NOT NULL,
            email text NOT NULL UNIQUE,
            password_hash text NOT NULL,
            role text NOT NULL DEFAULT 'owner',
            created_at text NOT NULL DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS'),
            last_login_at text,
            reset_token text,
            reset_expires double precision
        )
        """
    )
    cur.execute(
        "CREATE SEQUENCE IF NOT EXISTS tenant_users_id_seq AS integer START WITH 1 INCREMENT BY 1"
    )
    cur.execute(
        "ALTER TABLE tenant_users ALTER COLUMN id SET DEFAULT nextval('tenant_users_id_seq')"
    )
    cur.execute(
        "ALTER SEQUENCE public.tenant_users_id_seq OWNED BY public.tenant_users.id"
    )

    # --- 2. first tenant, legacy rows attached ----------------------------
    cur.execute("SELECT id FROM tenants ORDER BY created_at, id LIMIT 1")
    row = cur.fetchone()
    if row:
        first_tenant = row[0]
        log(f"tenant already present: {first_tenant}")
    else:
        first_tenant = "ten_" + uuid.uuid4().hex[:12]
        slug = "".join(ch for ch in FIRST_TENANT_NAME.lower() if ch.isalnum())[:32] or "aicall"
        cur.execute(
            "INSERT INTO tenants (id, name, slug, timezone) VALUES (%s, %s, %s, %s)",
            (first_tenant, FIRST_TENANT_NAME, slug, FIRST_TENANT_TZ),
        )
        log(f"created first tenant {first_tenant} ({FIRST_TENANT_NAME})")

    # Foreign keys that point at the agents primary key have to be released
    # before it can become composite with tenant_id, then restored against
    # the composite key.
    cur.execute(
        "SELECT conname, conrelid::regclass::text "
        "FROM pg_constraint "
        "WHERE confrelid = 'public.agents'::regclass AND contype = 'f'"
    )
    dropped_fks = cur.fetchall()
    for conname, child in dropped_fks:
        cur.execute(f"ALTER TABLE {child} DROP CONSTRAINT {conname}")
        log(f"released foreign key {conname} on {child}")

    # --- 3. tenant_id on every table + row level security ------------------
    for table in TABLES:
        cur.execute("SELECT to_regclass(%s)", (f"public.{table}",))
        if not cur.fetchone()[0]:
            log(f"skip {table} (not present)")
            continue

        cur.execute(
            f"ALTER TABLE public.{table} ADD COLUMN IF NOT EXISTS tenant_id text"
        )
        cur.execute(
            f"UPDATE public.{table} SET tenant_id = %s WHERE tenant_id IS NULL",
            (first_tenant,),
        )
        cur.execute(
            f"ALTER TABLE public.{table} ALTER COLUMN tenant_id "
            f"SET DEFAULT current_setting('app.tenant_id', true)"
        )
        cur.execute(
            f"CREATE INDEX IF NOT EXISTS idx_{table}_tenant ON public.{table}(tenant_id)"
        )

        if table in COMPOSITE_PK:
            cols = COMPOSITE_PK[table]
            cur.execute(
                "SELECT conname FROM pg_constraint "
                "WHERE conrelid = %s::regclass AND contype = 'p'",
                (f"public.{table}",),
            )
            pk = cur.fetchone()
            if pk:
                cur.execute(
                    f"ALTER TABLE public.{table} DROP CONSTRAINT {pk[0]}"
                )
            cur.execute(
                f"ALTER TABLE public.{table} ADD PRIMARY KEY (tenant_id, "
                + ", ".join(cols)
                + ")"
            )
            log(f"composite primary key on {table} (tenant_id, {', '.join(cols)})")

        cur.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        cur.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        cur.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON public.{table}")
        cur.execute(
            f"CREATE POLICY {table}_tenant_isolation ON public.{table} "
            "USING (tenant_id = current_setting('app.tenant_id', true)) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
        )
    log("tenant_id added and row level security enabled on every table")

    # Restore the released foreign keys against the composite key.
    for conname, child in dropped_fks:
        child_name = child.split(".")[-1]
        if child_name == "agent_leads":
            cur.execute(
                "ALTER TABLE public.agent_leads "
                "ADD CONSTRAINT agent_leads_agent_id_fkey "
                "FOREIGN KEY (tenant_id, agent_id) "
                "REFERENCES public.agents(tenant_id, id) ON DELETE CASCADE"
            )
            log("restored agent_leads foreign key on (tenant_id, agent_id)")

    # Unique constraints on business keys become unique per tenant, so two
    # companies can use the same campaign id, phone number or agent id.
    cur.execute(
        "SELECT conrelid::regclass::text, conname, "
        "pg_get_constraintdef(oid) FROM pg_constraint "
        "WHERE contype = 'u' AND connamespace = 'public'::regnamespace "
        "AND conrelid::regclass::text IN %s",
        (tuple(TABLES),),
    )
    for table, conname, _def in cur.fetchall():
        cur.execute(
            "SELECT a.attname FROM pg_index i "
            "JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey) "
            "WHERE i.indrelid = %s::regclass AND i.indisunique "
            "AND array_length(i.indkey, 1) = 1",
            (table,),
        )
        cols = [r[0] for r in cur.fetchall()]
        if not cols or "tenant_id" in cols:
            continue
        cur.execute(f"ALTER TABLE {table} DROP CONSTRAINT {conname}")
        cur.execute(
            f"ALTER TABLE {table} ADD CONSTRAINT {conname} "
            f"UNIQUE (tenant_id, {cols[0]})"
        )
        log(f"unique constraint {conname} on {table} is now per tenant")

    # tenants and tenant_users are managed only through the helpers below
    cur.execute("ALTER TABLE public.tenants ENABLE ROW LEVEL SECURITY")
    cur.execute("DROP POLICY IF EXISTS tenants_isolation ON public.tenants")
    cur.execute(
        "CREATE POLICY tenants_isolation ON public.tenants "
        "USING (id = current_setting('app.tenant_id', true)) "
        "WITH CHECK (id = current_setting('app.tenant_id', true))"
    )
    cur.execute("ALTER TABLE public.tenant_users ENABLE ROW LEVEL SECURITY")
    cur.execute("DROP POLICY IF EXISTS tenant_users_isolation ON public.tenant_users")
    cur.execute(
        "CREATE POLICY tenant_users_isolation ON public.tenant_users "
        "USING (tenant_id = current_setting('app.tenant_id', true)) "
        "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
    )

    # --- 4. unprivileged application role ---------------------------------
    # Managed Postgres platforms (e.g. Render) do not allow role management
    # or ownership transfer. MIGRATE_MANAGED_PG=true skips this section; the
    # app then connects as the database owner, which FORCE ROW LEVEL
    # SECURITY still constrains through the app.tenant_id GUC.
    _managed = os.getenv("MIGRATE_MANAGED_PG", "").strip().lower() in ("1", "true", "yes")
    if _managed:
        log("managed Postgres mode: skipping role/ownership management")
    else:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (APP_ROLE,))
        if not cur.fetchone():
            cur.execute(
                f"CREATE ROLE {APP_ROLE} LOGIN PASSWORD %s NOSUPERUSER NOCREATEDB NOCREATEROLE",
                (APP_PASSWORD,),
            )
            log(f"created application role {APP_ROLE}")
        else:
            cur.execute(f"ALTER ROLE {APP_ROLE} LOGIN PASSWORD %s NOSUPERUSER", (APP_PASSWORD,))
            log(f"refreshed application role {APP_ROLE}")

        cur.execute("SELECT current_database()")
        dbname = cur.fetchone()[0]
        cur.execute(f"GRANT CONNECT ON DATABASE {dbname} TO {APP_ROLE}")
        cur.execute(f"GRANT USAGE, CREATE ON SCHEMA public TO {APP_ROLE}")
        for table in TABLES + ["tenants", "tenant_users"]:
            cur.execute(
                "SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname='public' AND c.relname=%s",
                (table,),
            )
            if not cur.fetchone():
                continue
            cur.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.{table} TO {APP_ROLE}")
            # Hand the table to the app role so its own DDL (create index, add
            # column) keeps working. Row level security is forced, so owning the
            # table does not let the app read other tenants.
            cur.execute(f"ALTER TABLE public.{table} OWNER TO {APP_ROLE}")
            cur.execute(
                "SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname='public' AND c.relkind='S' AND c.relname=%s",
                (f"{table}_id_seq",),
            )
            if cur.fetchone():
                cur.execute(f"GRANT USAGE, SELECT ON SEQUENCE public.{table}_id_seq TO {APP_ROLE}")
        cur.execute(
            f"GRANT USAGE, SELECT ON SEQUENCE public.tenant_users_id_seq TO {APP_ROLE}"
        )
        log("grants applied")

    # --- 5. privileged helpers ---------------------------------------------
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_first_tenant()
        RETURNS text
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT id FROM public.tenants ORDER BY created_at, id LIMIT 1
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_create_tenant(
            p_name text, p_slug text, p_timezone text, p_language text,
            p_owner_name text, p_owner_email text, p_password_hash text
        )
        RETURNS TABLE (tenant_id text, user_id integer, email text)
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            v_tenant text;
            v_user integer;
            v_slug text;
        BEGIN
            v_tenant := 'ten_' || substr(md5(random()::text || clock_timestamp()::text), 1, 12);
            v_slug := lower(regexp_replace(coalesce(p_slug, p_name, 'aicall'), '[^a-zA-Z0-9]+', '-', 'g'));
            v_slug := left(v_slug, 32) || '-' || substr(v_tenant, 4, 6);
            INSERT INTO public.tenants (id, name, slug, timezone, default_language)
            VALUES (v_tenant, coalesce(p_name, 'AICall'), v_slug,
                    coalesce(p_timezone, 'Asia/Kolkata'), coalesce(p_language, 'en'));
            INSERT INTO public.tenant_users (tenant_id, name, email, password_hash, role)
            VALUES (v_tenant, coalesce(p_owner_name, ''), lower(p_owner_email),
                    p_password_hash, 'owner')
            RETURNING id INTO v_user;
            -- The very first tenant inherits every pre tenancy row.
            UPDATE public.role_state t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.app_meta t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.leads t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.manual_calls t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.call_attempts t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.incoming_calls t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.scheduled_callbacks t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.schedules t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.cases t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.virtual_meets t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.dnc_list t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.notifications t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.conversation_messages t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.agents t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            UPDATE public.agent_leads t SET tenant_id = v_tenant WHERE t.tenant_id IS NULL;
            RETURN QUERY SELECT v_tenant, v_user, lower(p_owner_email);
        END;
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_find_user(p_email text)
        RETURNS TABLE (user_id integer, tenant_id text, name text, email text,
                       password_hash text, role text)
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT id, tenant_id, name, email, password_hash, role
            FROM public.tenant_users WHERE email = lower(p_email) LIMIT 1
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_issue_reset(
            p_email text, p_token text, p_expires double precision
        )
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
            UPDATE public.tenant_users
               SET reset_token = p_token, reset_expires = p_expires
             WHERE email = lower(p_email);
            RETURN FOUND;
        END;
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_consume_reset(p_token text)
        RETURNS TABLE (user_id integer, tenant_id text, email text)
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
            RETURN QUERY
            UPDATE public.tenant_users
               SET reset_token = NULL, reset_expires = NULL
             WHERE reset_token = p_token
               AND (reset_expires IS NULL OR reset_expires > extract(epoch from now()))
            RETURNING id, tenant_id, email;
        END;
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_set_password(
            p_token text, p_password_hash text
        )
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
            UPDATE public.tenant_users
               SET password_hash = p_password_hash, reset_token = NULL, reset_expires = NULL
             WHERE reset_token = p_token
               AND (reset_expires IS NULL OR reset_expires > extract(epoch from now()));
            RETURN FOUND;
        END;
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_touch_login(p_user_id integer)
        RETURNS void
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            UPDATE public.tenant_users
               SET last_login_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS')
             WHERE id = p_user_id
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_upsert_user(
            p_tenant_id text, p_name text, p_email text, p_password_hash text, p_role text
        )
        RETURNS TABLE (user_id integer, tenant_id text, email text, role text)
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        #variable_conflict use_column
        DECLARE
            v_tid text;
        BEGIN
            v_tid := coalesce(nullif(p_tenant_id, ''), public.aicall_first_tenant());
            IF v_tid IS NULL OR v_tid = '' THEN
                RAISE EXCEPTION 'No tenant exists';
            END IF;
            RETURN QUERY
            INSERT INTO public.tenant_users (tenant_id, name, email, password_hash, role)
            VALUES (
                v_tid,
                coalesce(nullif(p_name, ''), 'Operator'),
                lower(p_email),
                p_password_hash,
                coalesce(nullif(p_role, ''), 'sales_1')
            )
            ON CONFLICT (email) DO UPDATE
               SET password_hash = EXCLUDED.password_hash,
                   name = coalesce(nullif(EXCLUDED.name, ''), public.tenant_users.name),
                   role = coalesce(nullif(EXCLUDED.role, ''), public.tenant_users.role),
                   tenant_id = EXCLUDED.tenant_id
            RETURNING id, public.tenant_users.tenant_id, public.tenant_users.email, public.tenant_users.role;
        END;
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_list_users()
        RETURNS TABLE (user_id integer, tenant_id text, name text, email text, role text, created_at text, last_login_at text)
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT id, tenant_id, name, email, role, created_at, last_login_at
            FROM public.tenant_users
            ORDER BY id ASC
        $$;
        """
    )
    cur.execute(
        """
        CREATE OR REPLACE FUNCTION public.aicall_delete_user(p_email text)
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
            DELETE FROM public.tenant_users WHERE email = lower(p_email);
            RETURN FOUND;
        END;
        $$;
        """
    )
    if not _managed:
        pass  # grants below require the separate app role
    for fn, args in {
        "aicall_first_tenant": "",
        "aicall_create_tenant": "(text,text,text,text,text,text,text)",
        "aicall_find_user": "(text)",
        "aicall_issue_reset": "(text,text,double precision)",
        "aicall_consume_reset": "(text)",
        "aicall_set_password": "(text,text)",
        "aicall_touch_login": "(integer)",
        "aicall_upsert_user": "(text,text,text,text,text)",
        "aicall_list_users": "",
        "aicall_delete_user": "(text)",
    }.items():
        if _managed:
            continue
        cur.execute(f"GRANT EXECUTE ON FUNCTION public.{fn}{args} TO {APP_ROLE}")
    log("privileged helpers created and granted")

    # --- 6. report ---------------------------------------------------------
    cur.execute("SELECT id, name, slug, timezone FROM public.tenants ORDER BY created_at")
    for t in cur.fetchall():
        log(f"tenant: {t}")
    for table in TABLES:
        cur.execute(f"SELECT count(*) FROM public.{table}")
        log(f"{table}: {cur.fetchone()[0]} rows")

    conn.close()
    log("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
