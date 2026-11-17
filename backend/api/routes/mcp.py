"""MCP for AICall.

Two directions:

**Outbound, we are the server.** ``POST /mcp`` speaks JSON-RPC 2.0 and
exposes the whole application as MCP tools, so another CRM can drive AICall:
read leads, read calls, read prompts, import leads, start a campaign. The
same bearer token as the console is used, and every tool runs inside the
caller's tenant, so a token only ever reaches its own workspace.

**Inbound, we are the client.** A CRM that has an MCP server can be
registered as a connector. We call their server, find the tool that returns
leads, and pull those leads into a campaign. A CRM that pushes instead can
call ``POST /api/mcp/inbound/leads`` with the shared secret of the connector.
"""

import inspect
import ipaddress
import json
import socket
import uuid
from typing import Any, Callable, Optional
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from loguru import logger
from pydantic import BaseModel

from core.auth import get_current_user
from core.state import normalize_console_role

router = APIRouter(tags=["mcp"])

MCP_PROTOCOL_VERSION = "2024-11-05"


def _conn():
    from core.storage import _get_conn

    return _get_conn()


# ── tool implementations ───────────────────────────────────────────────────

def _tool_list_campaigns(user: dict, args: dict) -> Any:
    conn = _conn()
    rows = conn.execute(
        "SELECT id, name, role, status, created_at FROM campaigns ORDER BY created_at DESC"
    ).fetchall()
    return {"campaigns": [dict(r) if isinstance(r, dict) else list(r) for r in rows]}


def _tool_create_campaign(user: dict, args: dict) -> Any:
    name = (args.get("name") or "").strip()
    if not name:
        raise ValueError("name is required")
    role = normalize_console_role(args.get("role") or "sales_1")
    campaign_id = "cmp_" + uuid.uuid4().hex[:10]
    conn = _conn()
    conn.execute(
        "INSERT INTO campaigns (id, name, role, status) VALUES (%s,%s,%s,'draft')",
        (campaign_id, name, role),
    )
    return {"campaign_id": campaign_id, "name": name, "role": role}


def _tool_list_leads(user: dict, args: dict) -> Any:
    conn = _conn()
    campaign_id = args.get("campaign_id")
    limit = max(1, min(int(args.get("limit") or 50), 500))
    if campaign_id:
        rows = conn.execute(
            "SELECT id, name, phone, email, company, status, created_at FROM leads "
            "WHERE campaign_id = %s ORDER BY id DESC LIMIT %s",
            (campaign_id, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, name, phone, email, company, status, created_at FROM leads "
            "ORDER BY id DESC LIMIT %s",
            (limit,),
        ).fetchall()
    return {"leads": [dict(r) if isinstance(r, dict) else list(r) for r in rows]}


def _tool_import_leads(user: dict, args: dict) -> Any:
    campaign_id = str(args.get("campaign_id") or "").strip()
    leads = args.get("leads") or []
    if not campaign_id:
        raise ValueError("campaign_id is required")
    if not isinstance(leads, list) or not leads:
        raise ValueError("leads must be a non empty list")
    conn = _conn()
    row = conn.execute("SELECT role FROM campaigns WHERE id = %s", (campaign_id,)).fetchone()
    if not row:
        raise ValueError("that campaign does not exist")
    role = normalize_console_role((row or {}).get("role") or "sales_1")
    inserted = 0
    for lead in leads:
        if not isinstance(lead, dict):
            continue
        phone = str(lead.get("phone") or lead.get("mobile") or "").strip()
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
                str(lead.get("name") or ""),
                phone,
                str(lead.get("email") or ""),
                str(lead.get("company") or ""),
                "Imported over MCP",
                json.dumps(lead),
            ),
        )
        inserted += 1
    return {"campaign_id": campaign_id, "inserted": inserted}


def _tool_list_calls(user: dict, args: dict) -> Any:
    conn = _conn()
    role = normalize_console_role(args.get("role") or "sales_1")
    limit = max(1, min(int(args.get("limit") or 50), 200))
    rows = conn.execute(
        "SELECT id, role, to_phone, callee_name, status, disposition, duration_sec, "
        "started_at, recording_url FROM manual_calls WHERE role = %s "
        "ORDER BY id DESC LIMIT %s",
        (role, limit),
    ).fetchall()
    return {"calls": [dict(r) if isinstance(r, dict) else list(r) for r in rows]}


def _tool_get_call(user: dict, args: dict) -> Any:
    call_id = args.get("call_id")
    if not call_id:
        raise ValueError("call_id is required")
    conn = _conn()
    row = conn.execute(
        "SELECT id, role, to_phone, callee_name, status, disposition, summary, "
        "duration_sec, started_at, analysis_json, recording_url FROM manual_calls WHERE id = %s",
        (int(call_id),),
    ).fetchone()
    if not row:
        raise ValueError("that call does not exist")
    data = dict(row) if isinstance(row, dict) else {}
    try:
        data["analysis"] = json.loads(data.get("analysis_json") or "{}")
    except Exception:
        data["analysis"] = {}
    return data


def _tool_list_roles(user: dict, args: dict) -> Any:
    conn = _conn()
    rows = conn.execute(
        "SELECT role, length(prompt) prompt_chars, length(rag) rag_chars, "
        "length(greeting_text) greeting_chars FROM role_state ORDER BY role"
    ).fetchall()
    return {"roles": [dict(r) if isinstance(r, dict) else list(r) for r in rows]}


def _tool_get_prompt(user: dict, args: dict) -> Any:
    role = normalize_console_role(args.get("role") or "sales_1")
    conn = _conn()
    row = conn.execute(
        "SELECT role, prompt, rag, greeting_text FROM role_state WHERE role = %s", (role,)
    ).fetchone()
    if not row:
        raise ValueError("that agent does not exist")
    return dict(row) if isinstance(row, dict) else {}


def _tool_update_prompt(user: dict, args: dict) -> Any:
    role = normalize_console_role(args.get("role") or "sales_1")
    prompt = args.get("prompt")
    if prompt is None:
        raise ValueError("prompt is required")
    from core.storage import save_role_state

    save_role_state(role, prompt=str(prompt))
    return {"status": "saved", "role": role}


def _tool_get_knowledge(user: dict, args: dict) -> Any:
    role = normalize_console_role(args.get("role") or "sales_1")
    conn = _conn()
    row = conn.execute("SELECT rag FROM role_state WHERE role = %s", (role,)).fetchone()
    if not row:
        raise ValueError("that agent does not exist")
    value = row["rag"] if isinstance(row, dict) else row[0]
    return {"role": role, "rag": value or ""}


async def _tool_control_campaign(user: dict, args: dict) -> Any:
    campaign_id = str(args.get("campaign_id") or "").strip()
    action = str(args.get("action") or "start").strip().lower()
    if not campaign_id:
        raise ValueError("campaign_id is required")
    conn = _conn()
    row = conn.execute("SELECT role FROM campaigns WHERE id = %s", (campaign_id,)).fetchone()
    if not row:
        raise ValueError("that campaign does not exist")
    role = normalize_console_role((row or {}).get("role") or "sales_1")
    from config import settings
    from core.storage import set_campaign_want_running

    if action == "start":
        if not (settings.vobiz_auth_id and settings.vobiz_auth_token):
            raise ValueError("no telephony account is connected, so no call can be placed")
        await set_campaign_want_running(role, True)
        conn.execute("UPDATE campaigns SET status = 'running' WHERE id = %s", (campaign_id,))
        return {"status": "running", "campaign_id": campaign_id, "role": role}
    await set_campaign_want_running(role, False)
    conn.execute("UPDATE campaigns SET status = 'stopped' WHERE id = %s", (campaign_id,))
    return {"status": "stopped", "campaign_id": campaign_id, "role": role}


def _tool_list_notifications(user: dict, args: dict) -> Any:
    limit = max(1, min(int(args.get("limit") or 30), 200))
    conn = _conn()
    rows = conn.execute(
        "SELECT id, kind, title, body, read, created_epoch FROM notifications "
        "ORDER BY id DESC LIMIT %s",
        (limit,),
    ).fetchall()
    return {"notifications": [dict(r) if isinstance(r, dict) else list(r) for r in rows]}


def _tool_dashboard(user: dict, args: dict) -> Any:
    role = normalize_console_role(args.get("role") or "sales_1")
    conn = _conn()
    row = conn.execute(
        "SELECT count(*) c, "
        "SUM(CASE WHEN status IN ('answered','completed') THEN 1 ELSE 0 END) answered, "
        "AVG(duration_sec) FILTER (WHERE status IN ('answered','completed')) ad "
        "FROM manual_calls WHERE role = %s",
        (role,),
    ).fetchone()
    data = dict(row) if isinstance(row, dict) else {}
    return {"role": role, "stats": data}


TOOLS: list[dict] = [
    {
        "name": "aicall_list_campaigns",
        "description": "List the campaign workspaces of the current tenant.",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": _tool_list_campaigns,
    },
    {
        "name": "aicall_create_campaign",
        "description": "Create a campaign workspace.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Campaign name"},
                "role": {"type": "string", "description": "Agent that runs the campaign"},
            },
            "required": ["name"],
        },
        "handler": _tool_create_campaign,
    },
    {
        "name": "aicall_list_leads",
        "description": "List leads, optionally for one campaign.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "campaign_id": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 500},
            },
        },
        "handler": _tool_list_leads,
    },
    {
        "name": "aicall_import_leads",
        "description": "Import leads into a campaign.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "campaign_id": {"type": "string"},
                "leads": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "phone": {"type": "string"},
                            "email": {"type": "string"},
                            "company": {"type": "string"},
                        },
                    },
                },
            },
            "required": ["campaign_id", "leads"],
        },
        "handler": _tool_import_leads,
    },
    {
        "name": "aicall_list_calls",
        "description": "List call records for an agent.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "role": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200},
            },
        },
        "handler": _tool_list_calls,
    },
    {
        "name": "aicall_get_call",
        "description": "Read one call with its transcript and analysis.",
        "inputSchema": {
            "type": "object",
            "properties": {"call_id": {"type": "integer"}},
            "required": ["call_id"],
        },
        "handler": _tool_get_call,
    },
    {
        "name": "aicall_list_roles",
        "description": "List the agent sandboxes of the current tenant.",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": _tool_list_roles,
    },
    {
        "name": "aicall_get_prompt",
        "description": "Read the prompt set of an agent.",
        "inputSchema": {
            "type": "object",
            "properties": {"role": {"type": "string"}},
        },
        "handler": _tool_get_prompt,
    },
    {
        "name": "aicall_update_prompt",
        "description": "Write the prompt set of an agent.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "role": {"type": "string"},
                "prompt": {"type": "string"},
            },
            "required": ["prompt"],
        },
        "handler": _tool_update_prompt,
    },
    {
        "name": "aicall_get_knowledge",
        "description": "Read the knowledge base of an agent.",
        "inputSchema": {
            "type": "object",
            "properties": {"role": {"type": "string"}},
        },
        "handler": _tool_get_knowledge,
    },
    {
        "name": "aicall_control_campaign",
        "description": "Start or stop a campaign.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "campaign_id": {"type": "string"},
                "action": {"type": "string", "enum": ["start", "stop"]},
            },
            "required": ["campaign_id"],
        },
        "handler": _tool_control_campaign,
    },
    {
        "name": "aicall_list_notifications",
        "description": "List the notifications of the current tenant.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 200}},
        },
        "handler": _tool_list_notifications,
    },
    {
        "name": "aicall_dashboard",
        "description": "Read the headline numbers of an agent.",
        "inputSchema": {
            "type": "object",
            "properties": {"role": {"type": "string"}},
        },
        "handler": _tool_dashboard,
    },
]


# ── JSON-RPC endpoint ──────────────────────────────────────────────────────

def _rpc_result(request_id: Any, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _rpc_error(request_id: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


@router.post("/mcp")
async def mcp_endpoint(request: Request, user: dict = Depends(get_current_user)):
    """MCP server. JSON-RPC 2.0 over HTTP."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Expected a JSON-RPC body")

    if isinstance(body, list):
        results = []
        for item in body:
            results.append(await _dispatch_one(item, user))
        return results

    return await _dispatch_one(body, user)


async def _dispatch_one(body: dict, user: dict) -> dict:
    method = str(body.get("method") or "")
    request_id = body.get("id")
    params = body.get("params") or {}

    if method == "initialize":
        return _rpc_result(
            request_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "aicall", "version": "1.0.0"},
            },
        )
    if method in ("notifications/initialized", "initialized"):
        return {}
    if method == "ping":
        return _rpc_result(request_id, {})
    if method == "tools/list":
        return _rpc_result(
            request_id,
            {
                "tools": [
                    {k: v for k, v in tool.items() if k != "handler"}
                    for tool in TOOLS
                ]
            },
        )
    if method == "tools/call":
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        tool = next((t for t in TOOLS if t["name"] == name), None)
        if not tool:
            return _rpc_error(request_id, -32601, f"Unknown tool: {name}")
        try:
            result = tool["handler"](user, arguments)
            if inspect.isawaitable(result):
                result = await result
        except ValueError as exc:
            return _rpc_error(request_id, -32602, str(exc))
        except Exception as exc:  # pragma: no cover
            logger.exception("MCP tool failed: {}", name)
            return _rpc_error(request_id, -32603, f"Tool failed: {exc}")
        return _rpc_result(
            request_id,
            {
                "content": [
                    {"type": "text", "text": json.dumps(result, ensure_ascii=False, default=str)}
                ],
                "structuredContent": result,
                "isError": False,
            },
        )
    if request_id is None:
        return {}
    return _rpc_error(request_id, -32601, f"Unknown method: {method}")


@router.get("/mcp/manifest")
async def mcp_manifest(user: dict = Depends(get_current_user)):
    """A plain listing of the tools, for the console and for a client that
    wants to read what AICall exposes."""
    return {
        "server": "aicall",
        "protocol_version": MCP_PROTOCOL_VERSION,
        "endpoint": "/mcp",
        "transport": "http json-rpc 2.0",
        "auth": "bearer token from POST /api/auth/signin",
        "tools": [{k: v for k, v in t.items() if k != "handler"} for t in TOOLS],
    }


# ── inbound: a CRM that pushes leads to us ─────────────────────────────────

class InboundLeads(BaseModel):
    connector_id: str = ""
    campaign_id: str = ""
    secret: str = ""
    leads: list = []


@router.post("/api/mcp/inbound/leads")
async def inbound_leads(data: InboundLeads):
    """Receive leads pushed by another CRM, authenticated by a connector secret."""
    target_id = (data.connector_id or data.campaign_id or "").strip()
    if not target_id:
        raise HTTPException(status_code=400, detail="Connector ID or Campaign ID is required")
    conn = _conn()
    row = conn.execute(
        "SELECT id, campaign_id, secret FROM mcp_connectors WHERE id = %s OR campaign_id = %s",
        (target_id, target_id),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Unknown connector")
    connector = dict(row) if isinstance(row, dict) else {}
    if not connector.get("secret") or connector["secret"] != data.secret:
        raise HTTPException(status_code=401, detail="That connector secret is not valid")
    if not data.leads:
        raise HTTPException(status_code=400, detail="No leads were sent")
    campaign_id = connector.get("campaign_id") or data.campaign_id
    if not campaign_id:
        raise HTTPException(status_code=400, detail="No campaign is linked to this connector")
    result = _tool_import_leads(
        {"email": "inbound"}, {"campaign_id": campaign_id, "leads": data.leads}
    )
    return {"status": "accepted", **result}


# ── outbound: connectors to the CRM of our customer ────────────────────────

class ConnectorCreate(BaseModel):
    name: str = ""
    url: str = ""
    api_key: str = ""
    secret: str = ""
    lead_tool: str = ""
    campaign_id: str = ""
    provider: str = ""


@router.get("/api/mcp/connectors")
async def list_connectors(user: dict = Depends(get_current_user)):
    conn = _conn()
    rows = conn.execute(
        "SELECT id, name, provider, url, secret, lead_tool, enabled, last_sync_at, "
        "last_sync_count, last_error, campaign_id, created_at FROM mcp_connectors "
        "ORDER BY created_at DESC"
    ).fetchall()
    out = []
    for row in rows:
        item = dict(row) if isinstance(row, dict) else {}
        secret = item.get("secret") or ""
        item["secret"] = ("••••" + secret[-4:]) if secret else ""
        item["secret_set"] = bool(secret)
        out.append(item)
    return {"connectors": out}


def validate_safe_url(url: str) -> None:
    """Validate that an outbound MCP URL does not target loopback, private RFC 1918,
    link-local, cloud metadata, or internal networks (SSRF defense)."""
    if not url or not isinstance(url, str):
        raise HTTPException(status_code=400, detail="A valid connector URL is required")
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(status_code=400, detail="URL scheme must be http or https")

    hostname = parsed.hostname
    if not hostname:
        raise HTTPException(status_code=400, detail="Invalid connector URL: missing hostname")

    host_lower = hostname.lower()
    if (
        host_lower in ("localhost", "127.0.0.1", "0.0.0.0", "::1", "metadata.google.internal", "instance-data", "metadata", "169.254.169.254")
        or host_lower.endswith((".localhost", ".local", ".internal", ".lan", ".corp"))
    ):
        raise HTTPException(status_code=400, detail=f"Blocked target: hostname '{hostname}' is not permitted")

    # If hostname is already an IP address, validate directly without DNS
    try:
        parsed_ip = ipaddress.ip_address(hostname.strip("[]"))
        ips = {str(parsed_ip)}
    except ValueError:
        try:
            addr_infos = socket.getaddrinfo(hostname, None)
            ips = {ai[4][0] for ai in addr_infos}
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Could not resolve hostname '{hostname}': {e}")

    for ip_str in ips:
        try:
            ip = ipaddress.ip_address(ip_str)
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_reserved
                or ip.is_multicast
                or ip.is_unspecified
                or str(ip).startswith("169.254.")
                or str(ip).startswith("100.64.")
                or str(ip) == "100.100.100.200"
            ):
                raise HTTPException(status_code=400, detail=f"Blocked target IP: {ip} is in a restricted network range (SSRF defense)")
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid IP address resolved: {ip_str}")


@router.post("/api/mcp/connectors")
async def create_connector(data: ConnectorCreate, user: dict = Depends(get_current_user)):
    name = (data.name or "").strip()
    url = (data.url or "").strip()
    if not name or not url:
        raise HTTPException(status_code=400, detail="A connector needs a name and a URL")
    validate_safe_url(url)
    connector_id = "mcp_" + uuid.uuid4().hex[:10]
    secret = data.secret or uuid.uuid4().hex
    conn = _conn()
    conn.execute(
        "INSERT INTO mcp_connectors (id, name, provider, url, api_key, secret, lead_tool, "
        "enabled, last_sync_count, last_error, campaign_id) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,1,0,'',%s)",
        (
            connector_id,
            name,
            (data.provider or "").strip(),
            url,
            (data.api_key or "").strip(),
            secret,
            (data.lead_tool or "").strip(),
            (data.campaign_id or "").strip(),
        ),
    )
    return {"status": "created", "connector_id": connector_id, "secret": secret}


@router.delete("/api/mcp/connectors/{connector_id}")
async def delete_connector(connector_id: str, user: dict = Depends(get_current_user)):
    conn = _conn()
    conn.execute("DELETE FROM mcp_connectors WHERE id = %s", (connector_id,))
    return {"status": "deleted", "connector_id": connector_id}


async def _remote_call(url: str, api_key: str, method: str, params: dict) -> dict:
    validate_safe_url(url)
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
        response = await client.post(
            url, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, headers=headers
        )
        response.raise_for_status()
        return response.json()


@router.post("/api/mcp/connectors/{connector_id}/test")
async def test_connector(connector_id: str, user: dict = Depends(get_current_user)):
    """Call the remote MCP server and list the tools it offers."""
    conn = _conn()
    row = conn.execute(
        "SELECT id, name, url, api_key, lead_tool FROM mcp_connectors WHERE id = %s",
        (connector_id,),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="That connector does not exist")
    item = dict(row) if isinstance(row, dict) else {}
    validate_safe_url(item.get("url") or "")
    try:
        await _remote_call(
            item["url"], item.get("api_key") or "", "initialize",
            {"protocolVersion": MCP_PROTOCOL_VERSION, "capabilities": {}, "clientInfo": {"name": "aicall", "version": "1.0.0"}},
        )
        listed = await _remote_call(item["url"], item.get("api_key") or "", "tools/list", {})
    except HTTPException:
        raise
    except Exception as exc:
        conn.execute(
            "UPDATE mcp_connectors SET last_error = %s WHERE id = %s", (str(exc)[:400], connector_id)
        )
        raise HTTPException(status_code=400, detail=f"Could not reach that server: {exc}")
    tools = ((listed or {}).get("result") or {}).get("tools") or []
    conn.execute("UPDATE mcp_connectors SET last_error = '' WHERE id = %s", (connector_id,))
    return {
        "status": "ok",
        "tools": [{"name": t.get("name"), "description": t.get("description")} for t in tools],
    }


@router.post("/api/mcp/connectors/{connector_id}/sync")
async def sync_connector(connector_id: str, user: dict = Depends(get_current_user)):
    """Pull leads from the remote CRM into the linked campaign."""
    conn = _conn()
    row = conn.execute(
        "SELECT id, name, url, api_key, lead_tool, campaign_id FROM mcp_connectors WHERE id = %s",
        (connector_id,),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="That connector does not exist")
    item = dict(row) if isinstance(row, dict) else {}
    validate_safe_url(item.get("url") or "")
    campaign_id = (item.get("campaign_id") or "").strip()
    if not campaign_id:
        raise HTTPException(
            status_code=400, detail="This connector is not linked to any campaign"
        )
    tool = item.get("lead_tool") or ""
    if not tool:
        try:
            listed = await _remote_call(item["url"], item.get("api_key") or "", "tools/list", {})
            tools = ((listed or {}).get("result") or {}).get("tools") or []
            for candidate in tools:
                name = str(candidate.get("name") or "").lower()
                if "lead" in name:
                    tool = candidate.get("name")
                    break
        except HTTPException:
            raise
        except Exception as exc:
            conn.execute(
                "UPDATE mcp_connectors SET last_error = %s WHERE id = %s", (str(exc)[:400], connector_id)
            )
            raise HTTPException(status_code=400, detail=f"Could not reach that server: {exc}")
    if not tool:
        raise HTTPException(
            status_code=400, detail="Choose the tool on their server that returns leads"
        )
    try:
        result = await _remote_call(item["url"], item.get("api_key") or "", "tools/call",
                                   {"name": tool, "arguments": {}})
    except HTTPException:
        raise
    except Exception as exc:
        conn.execute(
            "UPDATE mcp_connectors SET last_error = %s WHERE id = %s", (str(exc)[:400], connector_id)
        )
        raise HTTPException(status_code=400, detail=f"Could not read leads: {exc}")
    payload = ((result or {}).get("result") or {})
    structured = payload.get("structuredContent")
    if structured is None:
        for item_text in payload.get("content") or []:
            if item_text.get("type") == "text":
                try:
                    structured = json.loads(item_text.get("text") or "{}")
                except Exception:
                    structured = None
                break
    leads = []
    if isinstance(structured, dict):
        leads = structured.get("leads") or structured.get("results") or []
    elif isinstance(structured, list):
        leads = structured
    if not leads:
        conn.execute(
            "UPDATE mcp_connectors SET last_sync_count = 0, last_error = %s, "
            "last_sync_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') WHERE id = %s",
            ("No leads were returned", connector_id),
        )
        return {"status": "empty", "inserted": 0}
    imported = _tool_import_leads(
        {"email": "connector"},
        {"campaign_id": item.get("campaign_id") or "", "leads": leads},
    )
    conn.execute(
        "UPDATE mcp_connectors SET last_sync_count = %s, last_error = '', "
        "last_sync_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS') WHERE id = %s",
        (imported.get("inserted", 0), connector_id),
    )
    return {"status": "synced", **imported}
