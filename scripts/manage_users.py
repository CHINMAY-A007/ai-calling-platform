"""CLI utility to manage and upload backend-provisioned operator credentials.

Usage:
  Inside Docker container (/app/backend):
    python3 scripts/manage_users.py list
    python3 scripts/manage_users.py add --email user@domain.com --password StrongPass --name "Operator" --role sales_1
    python3 scripts/manage_users.py upload --file /path/to/users.csv
    python3 scripts/manage_users.py upload --file /path/to/users.json
    python3 scripts/manage_users.py delete --email user@domain.com
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_CANDIDATE_BACKENDS = [
    _SCRIPT_DIR.parent,  # inside container: /app/backend/scripts -> /app/backend
    _SCRIPT_DIR.parent / "backend",  # repo root: scripts -> backend
    Path("/app/backend"),
]
for _cand in _CANDIDATE_BACKENDS:
    if (_cand / "core").is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break

from core.storage import init_db
from core.tenant_store import (
    delete_tenant_user,
    ensure_user_helper_functions,
    list_tenant_users,
    remove_from_credentials_file,
    save_credentials_file,
    upsert_tenant_user,
)


def _init() -> None:
    data_dir = (os.environ.get("AICALL_DATA_DIR") or "").strip()
    if not data_dir:
        for cand in _CANDIDATE_BACKENDS:
            if (cand / "core").is_dir():
                data_dir = str(cand / "data")
                break
    init_db(data_dir or "/app/backend/data")
    ensure_user_helper_functions()


def _parse_upload_file(file_path: Path) -> list[dict]:
    if not file_path.is_file():
        raise FileNotFoundError(f"Credentials file not found: {file_path}")
    text = file_path.read_text(encoding="utf-8").strip()
    if not text:
        return []

    if file_path.suffix.lower() == ".json" or text.startswith(("{", "[")):
        raw = json.loads(text)
        items = raw.get("users", []) if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            raise ValueError("JSON credentials must be a list or {'users': [...]}")
        entries = []
        for item in items:
            if not isinstance(item, dict):
                continue
            email = (item.get("email") or "").strip().lower()
            password = str(item.get("password_hash") or item.get("password") or "").strip()
            if email and password:
                entries.append(
                    {
                        "email": email,
                        "password": password,
                        "name": (item.get("name") or "Operator").strip() or "Operator",
                        "role": (item.get("role") or "sales_1").strip() or "sales_1",
                        "tenant_id": (item.get("tenant_id") or "").strip(),
                    }
                )
        return entries

    reader = csv.DictReader(text.splitlines())
    entries = []
    for row in reader:
        lower = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if k}
        email = lower.get("email", "").lower()
        password = lower.get("password", "") or lower.get("password_hash", "")
        if email and password:
            entries.append(
                {
                    "email": email,
                    "password": password,
                    "name": lower.get("name") or "Operator",
                    "role": lower.get("role") or "sales_1",
                    "tenant_id": lower.get("tenant_id") or "",
                }
            )
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage backend operator credentials.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List provisioned operator users.")

    p_add = sub.add_parser("add", help="Add or update one operator credential.")
    p_add.add_argument("--email", required=True)
    p_add.add_argument("--password", required=True)
    p_add.add_argument("--name", default="Operator")
    p_add.add_argument("--role", default="sales_1")
    p_add.add_argument("--tenant-id", default="")

    p_up = sub.add_parser("upload", help="Bulk upload credentials from CSV or JSON file.")
    p_up.add_argument("--file", required=True, help="Path to CSV (email,password,name,role) or JSON file.")

    p_del = sub.add_parser("delete", help="Delete an operator credential by email.")
    p_del.add_argument("--email", required=True)

    args = parser.parse_args()
    _init()

    if args.cmd == "list":
        users = list_tenant_users()
        if not users:
            print("No provisioned users in tenant_users.")
            return 0
        print(f"Total users: {len(users)}")
        for u in users:
            print(
                f"  - id={u.get('user_id')} email={u.get('email')} "
                f"role={u.get('role')} tenant={u.get('tenant_id')} "
                f"name={u.get('name')} last_login={u.get('last_login_at') or '-'}"
            )
        return 0

    if args.cmd == "add":
        saved = upsert_tenant_user(
            email=args.email,
            password=args.password,
            name=args.name,
            role=args.role,
            tenant_id=args.tenant_id,
        )
        save_credentials_file(
            [
                {
                    "email": args.email,
                    "password": args.password,
                    "name": args.name,
                    "role": args.role,
                }
            ]
        )
        print(f"Saved credential: email={saved['email']} role={saved['role']} tenant={saved['tenant_id']}")
        return 0

    if args.cmd == "upload":
        entries = _parse_upload_file(Path(args.file))
        if not entries:
            print("No valid credentials found in file.")
            return 1
        for item in entries:
            saved = upsert_tenant_user(
                email=item["email"],
                password=item["password"],
                name=item["name"],
                role=item["role"],
                tenant_id=item.get("tenant_id") or "",
            )
            print(f"  Upserted {saved['email']} (role={saved['role']}, tenant={saved['tenant_id']})")
        save_credentials_file(entries)
        print(f"Uploaded {len(entries)} credential(s).")
        return 0

    if args.cmd == "delete":
        ok = delete_tenant_user(args.email)
        remove_from_credentials_file(args.email)
        print(f"Delete {args.email}: {'removed' if ok else 'not found in DB'}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
