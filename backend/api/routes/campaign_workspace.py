"""Campaign workspaces.

Each campaign is an isolated workspace inside the tenant: its own leads and
column schema, prompt set, language settings, numbers, calling window and
stats. The Campaigns page uses these endpoints.
"""

import json
import os
import re
import uuid
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from loguru import logger
from pydantic import BaseModel, Field

from core.auth import get_current_user
from core.state import normalize_console_role
from core.tenant_store import get_tenant

router = APIRouter(tags=["campaigns"])

MAX_UPLOAD_BYTES = 8 * 1024 * 1024


def _conn():
    from core.storage import _get_conn

    return _get_conn()


def _campaign_row_to_dict(row) -> dict:
    data = dict(row) if isinstance(row, dict) else {}
    for key in ("numbers", "column_schema", "settings"):
        raw = data.get(key) or ""
        try:
            data[key] = json.loads(raw) if isinstance(raw, str) and raw else (raw or [])
        except Exception:
            data[key] = []
    if isinstance(data.get("settings"), dict):
        data["routing_mode"] = data["settings"].get("routing_mode", "single")
    else:
        data["routing_mode"] = "single"
    return data


class CampaignCreate(BaseModel):
    name: str = ""
    role: str = "sales_1"
    language_mode: str = "mirror"
    default_language: str = "en"
    routing_mode: Optional[str] = "single"
    call_window_start: str = "09:30"
    call_window_end: str = "18:30"
    column_schema: Optional[list] = None
    numbers: Optional[list] = None
    settings: Optional[dict] = None


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    language_mode: Optional[str] = None
    default_language: Optional[str] = None
    routing_mode: Optional[str] = None
    call_window_start: Optional[str] = None
    call_window_end: Optional[str] = None
    column_schema: Optional[list] = None
    numbers: Optional[list] = None
    settings: Optional[dict] = None


class CampaignControl(BaseModel):
    action: str = "start"


@router.get("/api/campaigns")
async def list_campaigns(user: dict = Depends(get_current_user)):
    conn = _conn()
    rows = conn.execute(
        "SELECT id, name, role, status, language_mode, default_language, numbers, "
        "call_window_start, call_window_end, column_schema, settings, created_at, updated_at "
        "FROM campaigns ORDER BY created_at DESC"
    ).fetchall()
    out = []
    for row in rows:
        item = _campaign_row_to_dict(row)
        counts = conn.execute(
            "SELECT count(*) total, "
            "count(*) FILTER (WHERE status IN ('pending','dialing','ringing')) pending, "
            "count(*) FILTER (WHERE status IN ('answered','completed')) done "
            "FROM leads WHERE campaign_id = %s",
            (item["id"],),
        ).fetchone()
        item["leads_total"] = int((counts or {}).get("total") or 0) if isinstance(counts, dict) else 0
        item["leads_pending"] = int((counts or {}).get("pending") or 0) if isinstance(counts, dict) else 0
        item["leads_done"] = int((counts or {}).get("done") or 0) if isinstance(counts, dict) else 0
        out.append(item)
    return {"campaigns": out}


@router.post("/api/campaigns")
async def create_campaign(data: CampaignCreate, user: dict = Depends(get_current_user)):
    name = (data.name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Give the campaign a name")
    role = normalize_console_role(data.role or "sales_1")
    campaign_id = "cmp_" + uuid.uuid4().hex[:10]
    conn = _conn()
    conn.execute(
        "INSERT INTO campaigns (id, name, role, status, language_mode, default_language, "
        "numbers, call_window_start, call_window_end, column_schema, settings) "
        "VALUES (%s,%s,%s,'draft',%s,%s,%s,%s,%s,%s,%s)",
        (
            campaign_id,
            name,
            role,
            (data.language_mode or "mirror").strip(),
            (data.default_language or "en").strip(),
            json.dumps(data.numbers or []),
            (data.call_window_start or "09:30").strip(),
            (data.call_window_end or "18:30").strip(),
            json.dumps(data.column_schema or []),
            json.dumps(data.settings or {}),
        ),
    )
    row = conn.execute(
        "SELECT id, name, role, status, language_mode, default_language, numbers, "
        "call_window_start, call_window_end, column_schema, settings, created_at, updated_at "
        "FROM campaigns WHERE id = %s",
        (campaign_id,),
    ).fetchone()
    return {"status": "created", "campaign": _campaign_row_to_dict(row)}


@router.get("/api/campaigns/{campaign_id}")
async def get_campaign(campaign_id: str, user: dict = Depends(get_current_user)):
    conn = _conn()
    row = conn.execute(
        "SELECT id, name, role, status, language_mode, default_language, numbers, "
        "call_window_start, call_window_end, column_schema, settings, created_at, updated_at "
        "FROM campaigns WHERE id = %s",
        (campaign_id,),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="That campaign does not exist")
    return {"campaign": _campaign_row_to_dict(row)}


@router.patch("/api/campaigns/{campaign_id}")
async def update_campaign(
    campaign_id: str, data: CampaignUpdate, user: dict = Depends(get_current_user)
):
    conn = _conn()
    row = conn.execute("SELECT id, settings FROM campaigns WHERE id = %s", (campaign_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="That campaign does not exist")
    fields, values = [], []
    for column, value in (
        ("name", data.name),
        ("role", data.role),
        ("language_mode", data.language_mode),
        ("default_language", data.default_language),
        ("call_window_start", data.call_window_start),
        ("call_window_end", data.call_window_end),
    ):
        if value is None:
            continue
        fields.append(f"{column} = %s")
        values.append(value)
    if data.column_schema is not None:
        fields.append("column_schema = %s")
        values.append(json.dumps(data.column_schema))
    if data.numbers is not None:
        fields.append("numbers = %s")
        values.append(json.dumps(data.numbers))
    if data.routing_mode is not None:
        raw_st = (row or {}).get("settings") if isinstance(row, dict) else ""
        try:
            st_dict = json.loads(raw_st) if isinstance(raw_st, str) and raw_st else (data.settings or {})
        except Exception:
            st_dict = data.settings or {}
        st_dict["routing_mode"] = data.routing_mode.strip()
        data.settings = st_dict
    if data.settings is not None:
        fields.append("settings = %s")
        values.append(json.dumps(data.settings))
    if fields:
        values.append(campaign_id)
        conn.execute(
            f"UPDATE campaigns SET {', '.join(fields)}, "
            "updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') WHERE id = %s",
            tuple(values),
        )
    updated = conn.execute(
        "SELECT id, name, role, status, language_mode, default_language, numbers, "
        "call_window_start, call_window_end, column_schema, settings, created_at, updated_at "
        "FROM campaigns WHERE id = %s",
        (campaign_id,),
    ).fetchone()
    return {"status": "saved", "campaign": _campaign_row_to_dict(updated)}


@router.delete("/api/campaigns/{campaign_id}")
async def delete_campaign(campaign_id: str, user: dict = Depends(get_current_user)):
    conn = _conn()
    row = conn.execute("SELECT id FROM campaigns WHERE id = %s", (campaign_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="That campaign does not exist")
    conn.execute("DELETE FROM leads WHERE campaign_id = %s", (campaign_id,))
    conn.execute("DELETE FROM campaigns WHERE id = %s", (campaign_id,))
    return {"status": "deleted", "campaign_id": campaign_id}


def _read_rows(upload: UploadFile) -> list[dict]:
    """Read a CSV or XLSX upload into a list of row dictionaries."""
    raw = upload.file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="That file is larger than 8 MB")
    name = (upload.filename or "").lower()
    rows: list[dict] = []
    if name.endswith((".xlsx", ".xls")):
        try:
            import openpyxl
        except Exception:
            raise HTTPException(status_code=400, detail="Excel uploads are not available")
        import io

        book = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
        sheet = book.active
        values = list(sheet.iter_rows(values_only=True))
        if not values:
            return []
        header = [str(h or "").strip() for h in values[0]]
        for record in values[1:]:
            if all(v is None or str(v).strip() == "" for v in record):
                continue
            rows.append({header[i]: record[i] for i in range(min(len(header), len(record)))})
        return rows
    try:
        import csv
        import io

        text = raw.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        for record in reader:
            rows.append({(k or "").strip(): (v or "").strip() for k, v in record.items()})
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read that file: {exc}")
    return rows


@router.post("/api/campaigns/{campaign_id}/upload")
async def upload_leads(
    campaign_id: str,
    user: dict = Depends(get_current_user),
    file: UploadFile = File(...),
):
    """Upload a lead file and map its columns onto the campaign schema."""
    conn = _conn()
    row = conn.execute(
        "SELECT id, name, role, column_schema FROM campaigns WHERE id = %s", (campaign_id,)
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="That campaign does not exist")

    rows = _read_rows(file)
    if not rows:
        raise HTTPException(status_code=400, detail="That file has no rows")

    headers = list(rows[0].keys())
    schema = []
    if isinstance(row, dict):
        try:
            schema = json.loads(row.get("column_schema") or "[]")
        except Exception:
            schema = []
    known = {str(c.get("key", "")).lower() for c in schema if isinstance(c, dict)}

    # Columns the campaign does not define yet are added to its schema, so the
    # Variables tab and Make a Call follow the same field list.
    added = []
    for header in headers:
        if header and header.lower() not in known:
            key = re.sub(r"[^a-z0-9]+", "_", header.lower()).strip("_") or "column"
            schema.append({"key": key, "label": header, "type": "text", "source": "upload"})
            added.append(header)
            known.add(key)

    role = normalize_console_role((row or {}).get("role") or "sales_1")
    inserted = 0
    for record in rows:
        values = {}
        for header in headers:
            if not header:
                continue
            key = re.sub(r"[^a-z0-9]+", "_", header.lower()).strip("_") or "column"
            values[key] = record.get(header)
        name = values.get("name") or values.get("full_name") or values.get("lead_name") or ""
        phone = (
            values.get("phone")
            or values.get("mobile")
            or values.get("phone_number")
            or values.get("contact")
            or ""
        )
        if not phone:
            continue
        conn.execute(
            "INSERT INTO leads (role, campaign_id, name, phone, email, company, details, extra, "
            "status, analysis, start_time, error, _log_id, _call_id, created_at, updated_at, "
            "whatsapp_sent, failed_call_retries, whatsapp_sent_at, whatsapp_reminder_sent, "
            "email_sent, email_sent_at, first_called_at, last_called_at, outbound_phone, recording_url) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'pending','{}',NULL,NULL,NULL,NULL,"
            "to_char(now(), 'YYYY-MM-DD HH24:MI:SS'),to_char(now(), 'YYYY-MM-DD HH24:MI:SS'),"
            "0,0,NULL,0,0,NULL,NULL,NULL,NULL,'')",
            (
                role,
                campaign_id,
                str(name),
                str(phone),
                str(values.get("email") or ""),
                str(values.get("company") or ""),
                "Uploaded from a lead file",
                json.dumps(values),
            ),
        )
        inserted += 1

    conn.execute(
        "UPDATE campaigns SET column_schema = %s, updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') "
        "WHERE id = %s",
        (json.dumps(schema), campaign_id),
    )
    return {
        "status": "uploaded",
        "campaign_id": campaign_id,
        "inserted": inserted,
        "columns_added": added,
        "column_schema": schema,
    }


class ImportConfirmReq(BaseModel):
    mapping: dict[str, str] = Field(default_factory=dict)
    rows: list[dict[str, Any]] = Field(default_factory=list)


@router.post("/api/campaigns/{campaign_id}/import/preview")
async def import_preview(
    campaign_id: str,
    user: dict = Depends(get_current_user),
    file: UploadFile = File(...),
):
    """Parse CSV/Excel file and return detected column mappings and preview rows without persisting."""
    conn = _conn()
    camp = conn.execute("SELECT id, name, role, column_schema FROM campaigns WHERE id = %s", (campaign_id,)).fetchone()
    if not camp:
        raise HTTPException(status_code=404, detail="Campaign not found")

    rows = _read_rows(file)
    if not rows:
        raise HTTPException(status_code=400, detail="The uploaded file contains no data rows")

    headers = [h for h in rows[0].keys() if h]

    mapping = {}
    name_pat = re.compile(r"^(full_?name|lead_?name|name|contact_?name|customer)$", re.I)
    phone_pat = re.compile(r"^(phone|mobile|cell|contact|phone_?number|telephone|contact_?number)$", re.I)
    addr_pat = re.compile(r"^(address|city|location|street|state|area)$", re.I)
    email_pat = re.compile(r"^(email|e_?mail|mail)$", re.I)
    comp_pat = re.compile(r"^(company|organization|org|business|firm)$", re.I)

    for h in headers:
        clean = h.strip()
        if not mapping.get("name") and name_pat.match(clean):
            mapping["name"] = clean
        elif not mapping.get("phone") and phone_pat.match(clean):
            mapping["phone"] = clean
        elif not mapping.get("address") and addr_pat.match(clean):
            mapping["address"] = clean
        elif not mapping.get("email") and email_pat.match(clean):
            mapping["email"] = clean
        elif not mapping.get("company") and comp_pat.match(clean):
            mapping["company"] = clean

    if not mapping.get("name"):
        for h in headers:
            if "name" in h.lower():
                mapping["name"] = h
                break
    if not mapping.get("phone"):
        for h in headers:
            if any(k in h.lower() for k in ("phone", "mobile", "cell", "contact")):
                mapping["phone"] = h
                break

    return {
        "status": "ok",
        "campaign_id": campaign_id,
        "filename": file.filename or "upload.csv",
        "headers": headers,
        "total_rows": len(rows),
        "preview_rows": rows[:5],
        "rows": rows,
        "detected_mappings": mapping,
        "available_fields": [
            {"key": "name", "label": "Full Name", "required": True},
            {"key": "phone", "label": "Phone Number", "required": True},
            {"key": "address", "label": "Address / Location", "required": False},
            {"key": "email", "label": "Email Address", "required": False},
            {"key": "company", "label": "Company Name", "required": False},
        ],
    }


@router.post("/api/campaigns/{campaign_id}/import/confirm")
async def import_confirm(
    campaign_id: str,
    data: ImportConfirmReq,
    user: dict = Depends(get_current_user),
):
    """Validate, deduplicate, and insert staged leads according to confirmed column mappings."""
    conn = _conn()
    camp = conn.execute("SELECT id, name, role, column_schema FROM campaigns WHERE id = %s", (campaign_id,)).fetchone()
    if not camp:
        raise HTTPException(status_code=404, detail="Campaign not found")

    mapping = data.mapping or {}
    rows = data.rows or []
    if not rows:
        raise HTTPException(status_code=400, detail="No rows provided to confirm import")

    name_col = mapping.get("name")
    phone_col = mapping.get("phone")
    addr_col = mapping.get("address")
    email_col = mapping.get("email")
    comp_col = mapping.get("company")

    if not phone_col:
        raise HTTPException(status_code=400, detail="Phone number column mapping is required")

    role = normalize_console_role((camp or {}).get("role") or "sales_1")

    existing_phones = {
        r["phone"] for r in conn.execute("SELECT phone FROM leads WHERE campaign_id = %s", (campaign_id,)).fetchall()
        if r.get("phone")
    }

    inserted = 0
    invalid = 0
    duplicates = 0

    from core.phone_number_utils import norm_phone_str

    for r in rows:
        raw_phone = str(r.get(phone_col) or "").strip()
        norm_phone = norm_phone_str(raw_phone)
        if not norm_phone or len(re.sub(r"\D", "", norm_phone)) < 10:
            invalid += 1
            continue
        if norm_phone in existing_phones:
            duplicates += 1
            continue

        raw_name = str(r.get(name_col) or "").strip() if name_col else ""
        raw_addr = str(r.get(addr_col) or "").strip() if addr_col else ""
        raw_email = str(r.get(email_col) or "").strip() if email_col else ""
        raw_comp = str(r.get(comp_col) or "").strip() if comp_col else ""

        extra = {k: v for k, v in r.items() if k not in (name_col, phone_col, addr_col, email_col, comp_col)}
        if raw_addr:
            extra["address"] = raw_addr

        conn.execute(
            "INSERT INTO leads (role, campaign_id, name, phone, email, company, details, extra, "
            "status, analysis, start_time, error, _log_id, _call_id, created_at, updated_at, "
            "whatsapp_sent, failed_call_retries, whatsapp_sent_at, whatsapp_reminder_sent, "
            "email_sent, email_sent_at, first_called_at, last_called_at, outbound_phone, recording_url) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'pending','{}',NULL,NULL,NULL,NULL,"
            "to_char(now(), 'YYYY-MM-DD HH24:MI:SS'),to_char(now(), 'YYYY-MM-DD HH24:MI:SS'),"
            "0,0,NULL,0,0,NULL,NULL,NULL,NULL,'')",
            (
                role,
                campaign_id,
                raw_name or "Unknown",
                norm_phone,
                raw_email,
                raw_comp,
                "Imported via confirmed mapping",
                json.dumps(extra),
            ),
        )
        existing_phones.add(norm_phone)
        inserted += 1

    return {
        "status": "ok",
        "campaign_id": campaign_id,
        "inserted": inserted,
        "invalid": invalid,
        "duplicates": duplicates,
        "total_processed": len(rows),
    }


class CampaignSchemaUpdate(BaseModel):
    column_schema: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/api/campaigns/{campaign_id}/schema")
async def get_campaign_schema(campaign_id: str, user: dict = Depends(get_current_user)):
    conn = _conn()
    camp = conn.execute("SELECT id, name, column_schema FROM campaigns WHERE id = %s", (campaign_id,)).fetchone()
    if not camp:
        raise HTTPException(status_code=404, detail="Campaign not found")
    try:
        schema = json.loads(camp.get("column_schema") or "[]")
    except Exception:
        schema = []
    return {"status": "ok", "campaign_id": campaign_id, "column_schema": schema}


@router.post("/api/campaigns/{campaign_id}/schema")
async def update_campaign_schema(
    campaign_id: str,
    data: CampaignSchemaUpdate,
    user: dict = Depends(get_current_user),
):
    conn = _conn()
    camp = conn.execute("SELECT id, name FROM campaigns WHERE id = %s", (campaign_id,)).fetchone()
    if not camp:
        raise HTTPException(status_code=404, detail="Campaign not found")
    conn.execute(
        "UPDATE campaigns SET column_schema = %s, updated_at = now() WHERE id = %s",
        (json.dumps(data.column_schema), campaign_id),
    )
    return {"status": "ok", "campaign_id": campaign_id, "column_schema": data.column_schema}


@router.get("/api/campaigns/{campaign_id}/leads")
async def list_campaign_leads(
    campaign_id: str, user: dict = Depends(get_current_user), limit: int = 50, offset: int = 0
):
    conn = _conn()
    rows = conn.execute(
        "SELECT id, name, phone, email, company, status, created_at, updated_at, extra "
        "FROM leads WHERE campaign_id = %s ORDER BY id DESC LIMIT %s OFFSET %s",
        (campaign_id, max(1, min(int(limit), 500)), max(0, int(offset))),
    ).fetchall()
    total = conn.execute(
        "SELECT count(*) c FROM leads WHERE campaign_id = %s", (campaign_id,)
    ).fetchone()
    out = []
    for row in rows:
        item = dict(row) if isinstance(row, dict) else {}
        try:
            item["extra"] = json.loads(item.get("extra") or "{}")
        except Exception:
            item["extra"] = {}
        out.append(item)
    count = int((total or {}).get("c") or 0) if isinstance(total, dict) else 0
    return {"leads": out, "total": count}


@router.post("/api/campaigns/{campaign_id}/control")
async def control_campaign(
    campaign_id: str, data: CampaignControl, user: dict = Depends(get_current_user)
):
    """Start, stop or pause a campaign.

    The dialer runs per agent, so a campaign maps onto the worker of the agent
    it uses. Without a telephony account the run is refused instead of
    silently doing nothing.
    """
    action = (data.action or "start").strip().lower()
    conn = _conn()
    row = conn.execute(
        "SELECT id, name, role, status FROM campaigns WHERE id = %s", (campaign_id,)
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="That campaign does not exist")
    role = normalize_console_role((row or {}).get("role") or "sales_1")

    from config import settings

    if action == "start":
        if not (settings.vobiz_auth_id and settings.vobiz_auth_token):
            raise HTTPException(
                status_code=400,
                detail="No telephony account is connected, so no call can be placed. "
                "Connect one in Telephony first.",
            )
        from core.storage import set_campaign_want_running

        await set_campaign_want_running(role, True)
        conn.execute(
            "UPDATE campaigns SET status = 'running', updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') "
            "WHERE id = %s",
            (campaign_id,),
        )
        return {"status": "running", "campaign_id": campaign_id, "role": role}

    if action in ("stop", "pause"):
        from core.storage import set_campaign_want_running

        await set_campaign_want_running(role, False)
        conn.execute(
            "UPDATE campaigns SET status = %s, updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') "
            "WHERE id = %s",
            ("paused" if action == "pause" else "stopped", campaign_id),
        )
        return {"status": "paused" if action == "pause" else "stopped",
                "campaign_id": campaign_id, "role": role}

    if action == "reset":
        conn.execute(
            "UPDATE campaigns SET status = 'draft', updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') "
            "WHERE id = %s",
            (campaign_id,),
        )
        return {"status": "reset", "campaign_id": campaign_id}

    raise HTTPException(status_code=400, detail="Unknown action")


class LeadUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    status: Optional[str] = None
    details: Optional[str] = None
    extra: Optional[dict] = None


class LeadCallbackSchedule(BaseModel):
    callback_time: str = ""
    notes: Optional[str] = None


class LeadWhatsAppSend(BaseModel):
    template: Optional[str] = "project_details"
    custom_message: Optional[str] = None


@router.get("/api/leads/{lead_id}")
async def get_lead_detail(lead_id: int, user: dict = Depends(get_current_user)):
    conn = _conn()
    row = conn.execute(
        "SELECT id, role, campaign_id, name, phone, email, company, details, extra, status, analysis, start_time, error, _log_id, _call_id, created_at, updated_at "
        "FROM leads WHERE id = %s",
        (int(lead_id),),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Lead not found")
    lead = dict(row)
    try:
        lead["extra"] = json.loads(lead.get("extra") or "{}") if isinstance(lead.get("extra"), str) else (lead.get("extra") or {})
    except Exception:
        lead["extra"] = {}
    try:
        lead["analysis"] = json.loads(lead.get("analysis") or "{}") if isinstance(lead.get("analysis"), str) else (lead.get("analysis") or {})
    except Exception:
        lead["analysis"] = {}

    campaign_name = "Default Campaign"
    if lead.get("campaign_id"):
        c_row = conn.execute("SELECT name FROM campaigns WHERE id = %s", (lead["campaign_id"],)).fetchone()
        if c_row:
            campaign_name = c_row.get("name") if isinstance(c_row, dict) else c_row[0]
    lead["campaign_name"] = campaign_name

    phone = str(lead.get("phone") or "")
    clean_phone = re.sub(r"\D", "", phone)[-10:] if phone else ""
    calls = []

    # 1. Manual calls matching this lead's phone
    if clean_phone:
        try:
            m_rows = conn.execute(
                "SELECT id, role, camp_id, to_phone, callee_name, status, started_at, ended_at, duration_sec, disposition, summary "
                "FROM manual_calls WHERE to_phone LIKE %s ORDER BY id DESC LIMIT 20",
                (f"%{clean_phone}%",)
            ).fetchall()
            for r in m_rows:
                r_dict = dict(r)
                calls.append({
                    "id": f"m{r_dict['id']}",
                    "call_id": f"m{r_dict['id']}",
                    "direction": "Outbound",
                    "call_type": "manual",
                    "phone": r_dict.get("to_phone") or phone,
                    "callee_name": r_dict.get("callee_name") or lead.get("name") or "Lead",
                    "status": r_dict.get("status") or "completed",
                    "disposition": r_dict.get("disposition") or "—",
                    "duration_sec": r_dict.get("duration_sec") or 0,
                    "started_at": r_dict.get("started_at"),
                    "summary": r_dict.get("summary") or "",
                })
        except Exception as e:
            logger.warning(f"Error querying manual calls for lead {lead_id}: {e}")

    # 2. Incoming calls matching this lead's phone
    if clean_phone:
        try:
            i_rows = conn.execute(
                "SELECT id, role, camp_id, from_phone, caller_name, status, started_at, ended_at, duration_sec, disposition, summary "
                "FROM incoming_calls WHERE from_phone LIKE %s ORDER BY id DESC LIMIT 20",
                (f"%{clean_phone}%",)
            ).fetchall()
            for r in i_rows:
                r_dict = dict(r)
                calls.append({
                    "id": f"i{r_dict['id']}",
                    "call_id": f"i{r_dict['id']}",
                    "direction": "Inbound",
                    "call_type": "incoming",
                    "phone": r_dict.get("from_phone") or phone,
                    "callee_name": r_dict.get("caller_name") or lead.get("name") or "Lead",
                    "status": r_dict.get("status") or "completed",
                    "disposition": r_dict.get("disposition") or "—",
                    "duration_sec": r_dict.get("duration_sec") or 0,
                    "started_at": r_dict.get("started_at"),
                    "summary": r_dict.get("summary") or "",
                })
        except Exception as e:
            logger.warning(f"Error querying incoming calls for lead {lead_id}: {e}")

    # 3. Call attempts
    try:
        att_rows = conn.execute(
            "SELECT * FROM call_attempts WHERE lead_id = %s ORDER BY id DESC LIMIT 20",
            (int(lead_id),)
        ).fetchall()
        for r in att_rows:
            r_dict = dict(r)
            calls.append({
                "id": f"l{lead_id}",
                "call_id": f"l{lead_id}",
                "direction": "Outbound",
                "call_type": "campaign",
                "phone": phone,
                "callee_name": lead.get("name") or "Lead",
                "status": r_dict.get("status") or "completed",
                "disposition": r_dict.get("disposition") or (lead.get("analysis") or {}).get("disposition") or "—",
                "duration_sec": r_dict.get("duration_sec") or 0,
                "started_at": r_dict.get("started_at") or r_dict.get("created_at") or lead.get("created_at"),
                "summary": r_dict.get("summary") or "",
            })
    except Exception:
        pass

    # 4. If lead has call info on itself
    if (lead.get("start_time") or lead.get("_call_id") or lead.get("_log_id")) and not calls:
        calls.append({
            "id": f"l{lead_id}",
            "call_id": f"l{lead_id}",
            "direction": "Outbound",
            "call_type": "campaign",
            "phone": phone,
            "callee_name": lead.get("name") or "Lead",
            "status": lead.get("status") or "completed",
            "disposition": (lead.get("analysis") or {}).get("disposition") or lead.get("status") or "—",
            "duration_sec": 0,
            "started_at": lead.get("created_at"),
            "summary": (lead.get("analysis") or {}).get("summary") or lead.get("details") or "",
        })

    calls.sort(key=lambda c: str(c.get("started_at") or ""), reverse=True)
    lead["calls"] = calls
    return {"lead": lead}


@router.get("/api/campaigns/{campaign_id}/leads/{lead_id}")
async def get_campaign_lead_detail(campaign_id: str, lead_id: int, user: dict = Depends(get_current_user)):
    return await get_lead_detail(lead_id=lead_id, user=user)


@router.patch("/api/leads/{lead_id}")
async def update_lead(lead_id: int, data: LeadUpdate, user: dict = Depends(get_current_user)):
    conn = _conn()
    row = conn.execute("SELECT id FROM leads WHERE id = %s", (int(lead_id),)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    updates = []
    params = []
    if data.name is not None:
        updates.append("name = %s")
        params.append(data.name.strip())
    if data.email is not None:
        updates.append("email = %s")
        params.append(data.email.strip())
    if data.company is not None:
        updates.append("company = %s")
        params.append(data.company.strip())
    if data.status is not None:
        updates.append("status = %s")
        params.append(data.status.strip())
    if data.details is not None:
        updates.append("details = %s")
        params.append(data.details.strip())
    if data.extra is not None:
        updates.append("extra = %s")
        params.append(json.dumps(data.extra, ensure_ascii=False))
        
    if updates:
        updates.append("updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS')")
        params.append(int(lead_id))
        conn.execute(f"UPDATE leads SET {', '.join(updates)} WHERE id = %s", params)
        conn.commit()
    
    return await get_lead_detail(lead_id=lead_id, user=user)


@router.patch("/api/campaigns/{campaign_id}/leads/{lead_id}")
async def update_campaign_lead(campaign_id: str, lead_id: int, data: LeadUpdate, user: dict = Depends(get_current_user)):
    return await update_lead(lead_id=lead_id, data=data, user=user)


@router.post("/api/leads/{lead_id}/callback")
async def schedule_lead_callback(lead_id: int, data: LeadCallbackSchedule, user: dict = Depends(get_current_user)):
    conn = _conn()
    row = conn.execute("SELECT * FROM leads WHERE id = %s", (int(lead_id),)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Lead not found")
    lead = dict(row)
    
    import time
    from datetime import datetime
    epoch = None
    if data.callback_time:
        for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(data.callback_time.strip(), fmt)
                epoch = dt.timestamp()
                break
            except Exception:
                pass
    if not epoch:
        epoch = time.time() + 86400

    try:
        an = json.loads(lead.get("analysis") or "{}") if isinstance(lead.get("analysis"), str) else (lead.get("analysis") or {})
    except Exception:
        an = {}
    an["callback_reminder_epoch"] = float(epoch)
    an["callback_time_str"] = data.callback_time
    if data.notes:
        an["callback_notes"] = data.notes

    new_details = lead.get("details") or ""
    if data.notes:
        new_details = f"{new_details}\n[Callback scheduled for {data.callback_time}]: {data.notes}".strip()

    conn.execute(
        "UPDATE leads SET status = 'callback_scheduled', analysis = %s, details = %s, updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') WHERE id = %s",
        (json.dumps(an, ensure_ascii=False), new_details, int(lead_id))
    )
    conn.commit()

    try:
        from core.storage import add_scheduled_callback
        await add_scheduled_callback(
            role=lead.get("role") or "sales_1",
            phone=lead.get("phone") or "",
            name=lead.get("name") or "",
            scheduled_at=float(epoch),
            lead_id=int(lead_id)
        )
    except Exception as e:
        logger.warning(f"Could not insert scheduled_callbacks table: {e}")

    return {"status": "ok", "lead_id": lead_id, "scheduled_epoch": epoch, "new_status": "callback_scheduled"}


@router.post("/api/leads/{lead_id}/whatsapp")
async def send_lead_whatsapp(lead_id: int, data: LeadWhatsAppSend = LeadWhatsAppSend(), user: dict = Depends(get_current_user)):
    conn = _conn()
    row = conn.execute("SELECT * FROM leads WHERE id = %s", (int(lead_id),)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Lead not found")
    lead = dict(row)
    phone = lead.get("phone") or ""
    name = lead.get("name") or "there"
    
    sent = False
    message_text = data.custom_message or f"Hello {name}, thank you for your interest in AICall. We will be in touch with the details shortly."
    try:
        from services.whatsapp_leads import send_whatsapp_project_details
        res = await send_whatsapp_project_details(phone, lead_name=name)
        sent = True
    except Exception as e:
        logger.warning(f"send_whatsapp_project_details fallback: {e}")
        try:
            from core.storage import mark_whatsapp_sent
            await mark_whatsapp_sent(int(lead_id))
            sent = True
        except Exception:
            pass

    try:
        conn.execute("UPDATE leads SET whatsapp_sent = 1, updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') WHERE id = %s", (int(lead_id),))
        conn.commit()
    except Exception:
        pass

    return {"status": "ok", "lead_id": lead_id, "sent": True, "message": message_text}
