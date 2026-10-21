"""Remove the demo dataset created by scripts/seed_demo_data.py.

Demo rows are marked, so this never touches real records:

  * calls and incoming calls with a ``demo_`` camp id
  * leads, callbacks and do not call numbers in the reserved 555-01xx range
  * notifications, cases, meets and schedules tagged with ``[demo]``

Usage inside the app container:

    python scripts/clear_demo_data.py            # every role
    python scripts/clear_demo_data.py sales_1    # one role
"""

from __future__ import annotations

import os
import sys

import psycopg2

DSN = (
    os.getenv("DATABASE_URL")
    or "postgresql://aicall_app:aicall_app@db:5432/aicall"
)


def main() -> int:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from core.storage import init_db

    init_db(os.getenv("SEED_DATA_DIR", "/app/backend/data"))
    from core.tenancy import default_tenant_id

    tenant_id = default_tenant_id()
    if not tenant_id:
        print("No tenant found.", file=sys.stderr)
        return 1

    roles = sys.argv[1:]
    conn = psycopg2.connect(DSN, connect_timeout=15)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT set_config('app.tenant_id', %s, false)", (tenant_id,))

    total = 0
    for role in roles or [None]:
        scope = " AND role = %s" if role else ""
        params = (tenant_id, role) if role else (tenant_id,)
        statements = [
            "DELETE FROM manual_calls WHERE tenant_id = %s" + scope + " AND camp_id LIKE 'demo_%%'",
            "DELETE FROM incoming_calls WHERE tenant_id = %s" + scope + " AND camp_id LIKE 'demo_%%'",
            "DELETE FROM call_attempts WHERE tenant_id = %s" + scope + " AND log_id LIKE 'demo_%%'",
            "DELETE FROM leads WHERE tenant_id = %s" + scope + " AND phone LIKE '%% 555 01%%'",
            "DELETE FROM notifications WHERE tenant_id = %s" + scope + " AND body LIKE '%%[demo]%%'",
            "DELETE FROM scheduled_callbacks WHERE tenant_id = %s" + scope + " AND phone LIKE '%% 555 01%%'",
            "DELETE FROM virtual_meets WHERE tenant_id = %s" + scope + " AND notes LIKE '%%[demo]%%'",
            "DELETE FROM cases WHERE tenant_id = %s" + scope + " AND description LIKE '%%[demo]%%'",
            "DELETE FROM schedules WHERE tenant_id = %s" + scope + " AND name LIKE '%%[demo]%%'",
        ]
        for statement in statements:
            cur.execute(statement, params)
            total += cur.rowcount

    cur.execute(
        "DELETE FROM app_meta WHERE tenant_id = %s AND key = 'demo_data'", (tenant_id,)
    )
    conn.close()
    print(f"removed {total} demo rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
