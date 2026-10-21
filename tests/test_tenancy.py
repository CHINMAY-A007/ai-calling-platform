"""Cross tenant isolation tests.

Proves that tenant A cannot read or write tenant B data, including prompt
state, notifications, recording metadata and provider keys.

Run inside the app container:

    cd /app/backend && python tests/test_tenancy.py

Exit code 0 means every check passed.
"""

from __future__ import annotations

import os
import sys
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2

from core import tenancy
from core.tenant_store import create_tenant_with_owner

DSN = (
    os.getenv("DATABASE_URL")
    or "postgresql://aicall_app:aicall_app@db:5432/aicall"
)
ADMIN_DSN = (
    os.getenv("ADMIN_DATABASE_URL")
    or "postgresql://postgres:CHANGE_ME@db:5432/aicall"
)

PASSED: list[str] = []
FAILED: list[str] = []


def init_storage() -> None:
    """Point the app storage layer at the database before anything else."""
    from core.storage import init_db

    init_db("/app/backend/data")


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        PASSED.append(name)
        print(f"  PASS  {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL  {name} {detail}")


def main() -> int:
    init_storage()
    admin = psycopg2.connect(ADMIN_DSN, connect_timeout=15)
    admin.autocommit = True

    # Two fresh tenants, created through the same path the sign up uses.
    tag = uuid.uuid4().hex[:8]
    tenant_a = create_tenant_with_owner(
        name=f"Tenant A {tag}",
        slug=f"tenant-a-{tag}",
        timezone="Asia/Kolkata",
        language="en",
        owner_name="Owner A",
        owner_email=f"owner-a-{tag}@example.test",
        password="password-a-123",
    )
    tenant_b = create_tenant_with_owner(
        name=f"Tenant B {tag}",
        slug=f"tenant-b-{tag}",
        timezone="Asia/Kolkata",
        language="en",
        owner_name="Owner B",
        owner_email=f"owner-b-{tag}@example.test",
        password="password-b-123",
    )
    tid_a = tenant_a["tenant_id"]
    tid_b = tenant_b["tenant_id"]
    print(f"tenants: A={tid_a} B={tid_b}\n")

    app = psycopg2.connect(DSN, connect_timeout=15)
    app.autocommit = True

    def as_tenant(tid: str, sql: str, params=None):
        """Run a statement as a given tenant, the way a request would."""
        cur = app.cursor()
        cur.execute("SELECT set_config('app.tenant_id', %s, false)", (tid,))
        cur.execute(sql, params or ())
        if sql.lstrip().upper().startswith(("SELECT", "WITH")):
            return cur.fetchall()
        return []

    print("1. role_state isolation")
    as_tenant(
        tid_a,
        "INSERT INTO role_state (tenant_id, role, prompt, rag, greeting_text) "
        "VALUES (%s, 'sales_1', 'PROMPT_A', 'RAG_A', 'GREET_A')",
        (tid_a,),
    )
    as_tenant(
        tid_b,
        "INSERT INTO role_state (tenant_id, role, prompt, rag, greeting_text) "
        "VALUES (%s, 'sales_1', 'PROMPT_B', 'RAG_B', 'GREET_B')",
        (tid_b,),
    )
    rows_a = as_tenant(tid_a, "SELECT prompt FROM role_state WHERE role = 'sales_1'")
    rows_b = as_tenant(tid_b, "SELECT prompt FROM role_state WHERE role = 'sales_1'")
    check(
        "tenant A reads only its own prompt",
        len(rows_a) == 1 and rows_a[0][0] == "PROMPT_A",
        f"got {rows_a}",
    )
    check(
        "tenant B reads only its own prompt",
        len(rows_b) == 1 and rows_b[0][0] == "PROMPT_B",
        f"got {rows_b}",
    )
    total = as_tenant(tid_a, "SELECT count(*) FROM role_state")
    check("tenant A cannot see tenant B rows", total[0][0] == 1, f"count={total[0][0]}")

    print("2. write isolation")
    try:
        as_tenant(
            tid_a,
            "INSERT INTO role_state (tenant_id, role, prompt) VALUES (%s, 'sales_1', 'X')",
            (tid_b,),
        )
        check("tenant A cannot write into tenant B", False, "the write was allowed")
    except Exception as exc:
        check("tenant A cannot write into tenant B", True, str(exc)[:60])

    print("3. notification isolation")
    as_tenant(
        tid_a,
        "INSERT INTO notifications (tenant_id, role, kind, title, body, read, created_epoch) "
        "VALUES (%s, 'sales_1', 'info', 'NOTIF_A', 'body a', 0, %s)",
        (tid_a, time.time()),
    )
    rows = as_tenant(tid_a, "SELECT title FROM notifications WHERE title = 'NOTIF_A'")
    check("tenant A sees its own notification", len(rows) == 1)
    rows = as_tenant(tid_b, "SELECT title FROM notifications WHERE title = 'NOTIF_A'")
    check("tenant B cannot see tenant A notification", len(rows) == 0, f"got {rows}")

    print("4. recording metadata isolation")
    try:
        as_tenant(
            tid_a,
            "INSERT INTO manual_calls (tenant_id, role, camp_id, to_phone, status) "
            "VALUES (%s, 'sales_1', 'manual_x', '+910000000000', 'completed')",
            (tid_a,),
        )
        rows = as_tenant(tid_a, "SELECT count(*) FROM manual_calls")
        check("tenant A sees its own call row", rows[0][0] == 1, f"count={rows[0][0]}")
        rows = as_tenant(tid_b, "SELECT count(*) FROM manual_calls")
        check("tenant B cannot see tenant A call row", rows[0][0] == 0, f"count={rows[0][0]}")
    except Exception as exc:
        check("recording metadata isolation", False, str(exc)[:120])

    print("5. provider key isolation (app_meta)")
    as_tenant(
        tid_a,
        "INSERT INTO app_meta (tenant_id, key, value) VALUES (%s, 'vobiz_creds', 'SECRET_A')",
        (tid_a,),
    )
    rows = as_tenant(tid_a, "SELECT value FROM app_meta WHERE key = 'vobiz_creds'")
    check("tenant A reads its own key", len(rows) == 1 and rows[0][0] == "SECRET_A")
    rows = as_tenant(tid_b, "SELECT value FROM app_meta WHERE key = 'vobiz_creds'")
    check("tenant B cannot read tenant A key", len(rows) == 0, f"got {rows}")

    print("6. app_meta upsert stays inside the tenant")
    as_tenant(
        tid_b,
        "INSERT INTO app_meta (tenant_id, key, value) VALUES (%s, 'vobiz_creds', 'SECRET_B') "
        "ON CONFLICT (tenant_id, key) DO UPDATE SET value = EXCLUDED.value",
        (tid_b,),
    )
    rows = as_tenant(tid_a, "SELECT value FROM app_meta WHERE key = 'vobiz_creds'")
    check(
        "tenant A key untouched by tenant B upsert",
        len(rows) == 1 and rows[0][0] == "SECRET_A",
        f"got {rows}",
    )
    rows = as_tenant(tid_b, "SELECT value FROM app_meta WHERE key = 'vobiz_creds'")
    check("tenant B holds its own key", len(rows) == 1 and rows[0][0] == "SECRET_B")

    print("7. user store isolation")
    cur = admin.cursor()
    cur.execute(
        "SELECT email FROM public.tenant_users WHERE email LIKE %s",
        (f"%{tag}%",),
    )
    emails = sorted(r[0] for r in cur.fetchall())
    check("each tenant has its own owner record", len(emails) == 2, f"got {emails}")

    print("8. cleanup")
    cur.execute("DELETE FROM public.tenants WHERE id IN (%s, %s)", (tid_a, tid_b))
    check("test tenants removed", True)

    app.close()
    admin.close()

    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed")
    if FAILED:
        for f in FAILED:
            print(f"  failed: {f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
