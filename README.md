# AICall — AI Voice Calling Platform

**AICall** is a self-hosted AI voice calling platform for any business. A company signs up,
connects its own telephony and model stack, uploads leads into campaigns, and runs AI agents
that place outbound calls with live monitoring, transcripts, recordings and analytics.
It places outbound calls with a live AI voice agent, mirrors the caller's language, sends project
details over WhatsApp, schedules callbacks, and gives the whole team a real-time console with
transcripts, ratings, emotion analysis and campaign analytics.

The console is served at `/console`. The company name in the top bar is the tenant name, taken
from sign up, so no business is hard coded in the platform. Each client names it themselves.

| | |
|---|---|
| ![AICall console](docs/images/dashboard.png) | ![Campaigns](docs/images/campaigns.png) |
| **Dashboard** — live and performance metrics, four charts, recent activity, callback queue | **Campaigns** — one workspace with its own leads, fields, agent and calling window |

| | |
|---|---|
| ![Prompts](docs/images/prompts.png) | ![MCP](docs/images/mcp.png) |
| **Prompts** — System, Greeting, Fallback, Escalation, Closing, Compliance, Variables, History | **MCP** — expose AICall to other CRMs, and pull leads from theirs |

Mobile layout, 390px:

<p align="center">
  <img src="docs/images/mobile.png" width="300" alt="AICall console on mobile">
</p>

---

## Features

- **Live AI voice agent** — real-time voice conversations over the Gemini Live API
  (`models/gemini-3.1-flash-live-preview`), streaming audio both ways with a sub-second turn.
- **Language mirroring** — the agent answers in the language the caller is using and switches
  when the caller switches, including mid sentence and code mixed speech. A fixed language mode
  is available per campaign, and the allowed language set is restricted to what the model
  actually supports, so an unclear word is never mis-detected as an unrelated language.
- **Automated campaign dialing** — upload a CSV or Excel file, map the columns, and the dialer
  works the queue with pacing, retries, backoff, do not call rules and a calling window.
- **Campaign workspaces** — every campaign is an isolated workspace with its own leads, column
  schema, prompt set, language, numbers, calling window and stats. A campaign switcher sits in the
  page header.
- **Prompt management** — eight sections per agent, a resizable editor with character and token
  counts, draft and published states, version history with diffs and restore. Upload a document
  and the placeholders inside it, such as `{{customer_name}}` or `[City]`, are detected and
  written into the Variables section automatically.
- **Knowledge base** — per agent source text, chunked and indexed for retrieval, with a role
  scoped query preview.
- **WhatsApp auto-send** — sends project details over WhatsApp when the caller asks for them,
  through the OpenWA gateway, and captures inbound WhatsApp as new leads.
- **Callback scheduling** — the agent picks up a requested time, the callback enters the queue,
  and the dialer calls back on its own.
- **Post call analysis** — the transcript is analysed for disposition, rating, emotion, summary
  and next steps, then stored against the call.
- **Transcription** — speaker separated transcripts for every call, kept with the call record.
- **Real-time console** — live monitoring, call history, conversation transcripts as chat
  bubbles, notifications grouped by day, and one unread count.
- **Multi-tenant by design** — every table carries a `tenant_id`, every query is scoped in the
  database itself with row level security, and the token carries the tenant. One company can
  never read or write another company's data. There are automated tests that prove it.
- **MCP in both directions** — AICall exposes its whole application as an MCP server so another
  CRM can read leads, read calls, import leads and start campaigns. AICall can also connect to a
  customer's own MCP server and pull their leads into a campaign.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    AICall console (HTML / JS)                 │
│  Dashboard · Campaigns · Prompts · Knowledge · Telephony     │
│  LLM and Language · MCP · Notifications · Call History       │
└───────────────────────────┬──────────────────────────────────┘
                            │ REST + SSE + WebSocket
┌───────────────────────────▼──────────────────────────────────┐
│                     FastAPI backend (Python 3.11)             │
│  Campaign worker · Callback executor · Lead status machine    │
│  Gemini Live bridge · Post call analysis · RAG retrieval      │
│  Tenant scoping (row level security) · MCP server + client   │
└──────┬──────────────┬────────────────┬──────────────────┬────┘
       │              │                │                  │
┌──────▼──────┐ ┌─────▼──────┐  ┌──────▼───────┐  ┌───────▼──────┐
│  PostgreSQL │ │   Gemini   │  │    Vobiz     │  │    OpenWA    │
│  16 (aicall)│ │  Live API  │  │  telephony   │  │  WhatsApp    │
│  15 tables  │ │  + REST QA │  │  bridge      │  │  gateway     │
└─────────────┘ └────────────┘  └──────────────┘  └──────────────┘
```

### How a call actually happens

```
Campaign worker picks a lead
        │
        ▼
Vobiz REST — create the call, pass the answer / hangup /
stream-status / recording-callback URLs
        │
        ▼
Vobiz calls GET /vobiz/answer  ──►  returns XML with the media
        │                             WebSocket address
        ▼
WS /ws/vobiz  ──►  role resolved from the camp id
        │            prompt + knowledge + greeting loaded from the DB
        ▼
Gemini Live WebSocket  ⇄  mu-law 8 kHz ⇄ PCM 16 kHz audio
        │            VAD, barge-in, echo guard, silence watchdog
        ▼
Recording written (wav / mp3, noise gate + HPF)
        │
        ▼
On hangup: mark the call, fetch the provider recording, run the
post call analysis, store transcript / summary / sentiment / rating,
notify the team, and auto-send WhatsApp or schedule a callback
```

---

## Tech stack

| Component | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn, psycopg2 |
| Database | PostgreSQL 16, row level security for tenant isolation |
| AI voice | Gemini Live, `models/gemini-3.1-flash-live-preview`, WebSocket |
| Post call analysis | Gemini REST `generateContent` |
| Transcription | Gemini REST, speaker separated |
| Telephony | Vobiz bridge, provider adapter interface |
| WhatsApp | OpenWA gateway, device session in a Docker volume |
| Frontend | Server rendered HTML, vanilla JS, ApexCharts, IBM Plex Sans and IBM Plex Mono |
| Container | Docker Compose, one image for the app, one for Postgres, one for OpenWA |
| Integration | MCP server (JSON-RPC 2.0) and MCP client for third party CRMs |

---

## Project structure

```
ai_agent/
├── backend/
│   ├── api/
│   │   ├── app.py                     # FastAPI factory, routers, static mounts, tenant middleware
│   │   ├── lifespan.py                # startup: schema, role sandbox, workers, health probe
│   │   └── routes/
│   │       ├── auth_api.py            # sign in
│   │       ├── tenant_auth.py         # sign up, sign in, forgot password, company settings
│   │       ├── console_api.py         # prompts, RAG, roles, manual calls, recordings
│   │       ├── campaign_workspace.py  # campaigns, lead upload, run control
│   │       ├── campaign.py            # legacy role based campaign engine
│   │       ├── dashboard_api.py       # dashboard payload and charts
│   │       ├── vobiz.py               # telephony webhooks and the media WebSocket
│   │       ├── whatsapp.py            # WhatsApp Cloud API
│   │       ├── whatsapp_proxy.py      # OpenWA proxy
│   │       ├── mcp.py                 # MCP server and MCP client
│   │       └── ui.py                  # HTML routes
│   ├── core/
│   │   ├── tenancy.py                # tenant context, row level security scope
│   │   ├── tenant_store.py            # tenants, users, passwords, reset tokens
│   │   ├── auth.py                    # JWT, open access switch
│   │   ├── role_sandbox.py            # agent sandboxes, dynamic roles
│   │   ├── storage.py                 # all Postgres access
│   │   ├── state.py                   # in-memory campaign state
│   │   ├── worker.py                  # campaign worker and scheduler
│   │   ├── prompt_variables.py        # placeholder detection
│   │   ├── rate_limit.py              # sliding window limiter
│   │   └── campaign_hours.py          # quiet hours and calling windows
│   ├── services/
│   │   ├── vobiz_bridge/              # live call loop, audio, noise filter
│   │   ├── call_analyzer.py           # post call analysis
│   │   ├── call_recording.py          # recording, noise gate, HPF
│   │   ├── transcriber.py             # transcription
│   │   ├── vad.py                     # Silero VAD
│   │   ├── campaign_live.py           # live campaign session
│   │   └── whatsapp_leads.py          # WhatsApp to lead
│   ├── prompts/                       # packaged starter templates
│   │   ├── priya.py                   # blank, real estate, vehicle renewal
│   │   └── rag/starter/               # starter knowledge bases
│   ├── models/silero_vad.onnx
│   ├── data/                          # runtime state, git ignored
│   └── main.py
├── frontend/
│   ├── templates/
│   │   ├── app.html                   # the AICall console
│   │   ├── console.html               # the previous console, kept at /legacy
│   │   ├── auth.html                  # sign in, sign up, forgot password
│   │   ├── privacy.html
│   │   └── terms.html
│   └── static/
│       ├── css/aicall.css             # design tokens and components
│       ├── js/aicall.js               # the console application
│       └── js/                        # the previous console scripts
├── scripts/
│   ├── migrate_tenants.py            # tenant tables, row level security, app role
│   ├── migrate_workspace.py          # campaigns, lead workspace, MCP connectors
│   ├── seed_demo_data.py             # demo dataset for every agent
│   └── clear_demo_data.py
├── tests/test_tenancy.py             # cross tenant isolation tests
├── docs/
│   ├── DESIGN_BRIEF.md                # the design system and the scope
│   ├── SYSTEM_MAP.md                  # the full structural map
│   └── images/
├── docker-compose.yml
├── Dockerfile
├── .env.example
└── .env.production                    # live secrets, never committed
```

---

### Public link

The 	unnel service publishes the console through a Cloudflare quick tunnel, so the hostname
changes on every restart. Read the current one with:

`ash
powershell -ExecutionPolicy Bypass -File scripts/tunnel-url.ps1
`"n
## Setup

### 1. Requirements

- Docker Engine 24 or newer with Docker Compose v2
- About 10 GB of free disk for the images and the media

### 2. Environment

```bash
cp .env.example .env.production
```

```dotenv
# Server
HOST=0.0.0.0
PORT=8000
SERVER_URL=https://your-domain.com

# Auth. false means the console is open to anyone with the link.
AUTH_REQUIRED=false
OPEN_ACCESS_EMAIL=operator@your-company.com
JWT_SECRET_KEY=change-me

# AI
GEMINI_API_KEY=your_key
GEMINI_LIVE_MODEL=models/gemini-3.1-flash-live-preview
GEMINI_LIVE_VOICE=Leda
GEMINI_CALL_ANALYSIS_MODEL=gemini-2.5-flash
DEEPSEEK_API_KEY=

# Telephony (Vobiz)
VOBIZ_AUTH_ID=your_auth_id
VOBIZ_AUTH_TOKEN=your_token
VOBIZ_FROM_NUMBER=+91XXXXXXXXXX
VOBIZ_PUBLIC_BASE_URL=https://your-domain.com
VOBIZ_STREAM_PUBLIC_BASE_URL=https://your-domain.com

# WhatsApp (OpenWA)
OPENWA_ENABLED=1
OPENWA_API_URL=http://openwa:2785
OPENWA_API_KEY=your_openwa_key
OPENWA_SESSION_ID=your_session_id

# Database
DATABASE_URL=postgresql://aicall_app:aicall_app@db:5432/aicall

# Features
RAG_ENABLED=true
CALL_RECORDING_ENABLED=true
CONVERSATION_LOG_ENABLED=true
CAMPAIGN_QUIET_HOURS_ENABLED=false
CAMPAIGN_QUIET_START=19:30
CAMPAIGN_QUIET_END=09:30
WHATSAPP_INBOUND_LEADS_ENABLED=1
```

### 3. Run

```bash
docker compose up -d --build
```

The console is at `http://localhost:8010/console`.

### 4. Database migrations

Run once, after the first `docker compose up -d db`:

```bash
docker cp scripts/migrate_tenants.py aicall-bridge:/app/backend/scripts/
docker exec aicall-bridge sh -c "cd /app/backend && python scripts/migrate_tenants.py"
docker cp scripts/migrate_workspace.py aicall-bridge:/app/backend/scripts/
docker exec aicall-bridge sh -c "cd /app/backend && python scripts/migrate_workspace.py"
```

`migrate_tenants.py` creates the tenant tables, moves every existing row into the first tenant,
turns on row level security on every table and creates the unprivileged application role.

### 5. Demo data, optional

```bash
docker exec aicall-bridge sh -c "cd /app/backend && python scripts/seed_demo_data.py"
```

Seeds every agent with calls, leads, notifications, callbacks and sentiment so the console has
something to show. It uses the reserved 555-01xx phone range, and it is removed with
`scripts/clear_demo_data.py`.

### 6. Tests

```bash
docker exec aicall-bridge python /app/tests/test_tenancy.py
```

Proves that tenant A cannot read or write tenant B, including prompt state, notifications,
recording metadata and provider keys.

---

## Agent sandboxes

Agents are sandboxes. Each one has its own prompt set, knowledge base, greeting, leads, calls
and notifications, and each can be created and deleted from the console.

| Sandbox | What it is for |
|---|---|
| `sales_1` | The default agent. Cannot be deleted, because the console falls back to it. |
| `sales_2` to `sales_6` | Additional agents, used for separate campaigns or teams. |
| `sales_7` and up | Created from the console with the **Add agent** button. |

The **Add agent** button creates the next free sandbox. The **Delete agent** button removes the
selected sandbox together with its prompt, knowledge base, leads, calls and notifications.

---

## MCP integration

### AICall as an MCP server

Any MCP client can drive the platform. Point it at the endpoint and authenticate with a token
from the sign in, so the client stays inside the same tenant.

```
POST {your-host}/mcp
Content-Type: application/json
Authorization: Bearer <token>
```

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "aicall_import_leads",
    "arguments": {
      "campaign_id": "cmp_89fbce64d3",
      "leads": [
        { "name": "Aarav Mehta", "phone": "+91 98765 43210", "company": "Northgate" }
      ]
    }
  }
}
```

| Tool | What it does |
|---|---|
| `aicall_list_campaigns` | List the campaign workspaces |
| `aicall_create_campaign` | Create a campaign workspace |
| `aicall_list_leads` | List leads, optionally for one campaign |
| `aicall_import_leads` | Import leads into a campaign |
| `aicall_list_calls` | List call records for an agent |
| `aicall_get_call` | Read one call with its transcript and analysis |
| `aicall_list_roles` | List the agent sandboxes |
| `aicall_get_prompt` | Read the prompt set of an agent |
| `aicall_update_prompt` | Write the prompt set of an agent |
| `aicall_get_knowledge` | Read the knowledge base of an agent |
| `aicall_control_campaign` | Start or stop a campaign |
| `aicall_list_notifications` | List the notifications |
| `aicall_dashboard` | Read the headline numbers of an agent |

The full list is also readable as plain JSON at `GET /mcp/manifest`.

### AICall as an MCP client

If a customer's CRM already runs an MCP server, register it under **Configuration, MCP**. Give
the name, the server URL, the API key and, if the tool is not obvious, the name of the tool that
returns leads. **Test** lists the tools their server offers, **Sync now** pulls the leads into the
linked campaign. For a CRM that pushes instead of pulling, the connector gives you a secret
that it posts to `POST /api/mcp/inbound/leads`.

---

## Data correctness

| Rule | Where it lives |
|---|---|
| One lead status machine: pending, dialing, ringing, answered, completed, no_answer, busy, failed, callback_requested, do_not_call | `core/state.py`, `core/storage.py` |
| One event row per transition, so the dashboard, the campaign progress, the call history and the notifications can never disagree | `core/storage.py` |
| Timestamps stored in UTC and rendered in the tenant timezone, default Asia/Kolkata | `api/routes/dashboard_api.py` |
| Average duration is the total duration of answered calls divided by the number of answered calls | `api/routes/dashboard_api.py` |
| Success rate counts positive outcomes only, `demo_booked`, `interested` and `pricing_inquiry`, divided by answered calls | `api/routes/dashboard_api.py` |
| One health source for the status pill and the dashboard badge, reporting voice, telephony and model separately | `api/routes/health.py` |
| Manual calls are stored under the Manual campaign so the totals match the history | `core/storage.py` |
| Calling window and quiet hours per campaign, and the do not call list is always honoured | `core/campaign_hours.py`, `core/dnc.py` |

---

## Dashboard

Access at `http://your-host:8010/console`.

- **Live row** — Active Calls, In Queue, Answered, Callbacks
- **Performance row** — Total Calls, Today's Calls, Bookings, Interested Leads, Average Call
  Duration, Satisfaction, Success Rate. Every tile carries its formula in a tooltip.
- **Call Timeline** — columns, 7 and 30 day toggle, dates like "Mon 19 Oct"
- **Call Outcomes** — one donut, total in the centre, legend with count and percent
- **Sentiment** — one donut, Satisfied, Neutral, Dissatisfied
- **Hourly Distribution** — flat bars by hour in the tenant timezone
- **Recent Activity** — name, outcome, status badge, date and time
- **Callback Queue** — the real queue, with the due time
- **Call History** — filter, open a call, read the transcript as chat bubbles, play the recording
- **Live Monitoring** — the calls in progress, with the live transcript
- **Notifications** — grouped by Today, Yesterday and date, with All, Calls, Campaigns and System

---

## Design system

Palette B, Enterprise Blue.

| Token | Value |
|---|---|
| Background | `#F4F6FA` |
| Surface | `#FFFFFF` |
| Border | `#DAE0EA` |
| Text | `#0E1626` |
| Muted | `#526074` |
| Primary | `#1D4ED8` |
| Primary hover | `#1739A6` |
| Primary subtle | `#E8EEFC` |
| Success | `#15803D` |
| Warning | `#B45309` |
| Danger | `#B42318` |
| Info | `#0E7490` |
| Chart neutral | `#8A94A0` |

Type: IBM Plex Sans for the interface, IBM Plex Mono for phone numbers, IDs, durations and
transcripts. Page title 24/32, section title 18/28, card title 15/24, body 14/22, secondary 13/20,
caption 12/16, KPI value 28/36 with tabular numbers. Cards have a 1px border, an 8px radius and
20px of padding, with no shadow. Buttons and inputs are 6px radius, 36px high on desktop and
44px on mobile.

The full brief is in [docs/DESIGN_BRIEF.md](docs/DESIGN_BRIEF.md) and the full system map is in
[docs/SYSTEM_MAP.md](docs/SYSTEM_MAP.md).

---

## Security notes

- `.env.production` holds live keys and is never committed. `.env.example` documents every key.
- Telephony and model credentials are encrypted at rest, masked in the interface and never sent
  back to the browser.
- Every table carries `tenant_id` and row level security is switched on, so a missing where
  clause cannot leak another tenant's data.
- Call audio is not stored in the database. Only the provider recording id, the URL and the
  metadata are kept, and playback goes through an authenticated proxy.
- The password hash is bcrypt, the token is HS256 and expires after 24 hours.

---

## Security features (December 2026 hardening)

Verified by an automated security test suite (40 tests) that runs against the code on every change.

**Accounts and access**
- Sign-in is required by default across the API.
- Sessions use signed, expiring tokens; the signing secret is mandatory and its strength is enforced at startup.
- Administrative actions use a separate, dedicated admin credential, never the same secret as user sessions.
- Password-reset tokens are never written to logs.

**Multi-tenant isolation**
- Every settings read and write is scoped to the tenant, so one customer cannot see or change another customer's configuration.
- Database sessions are bound to the active tenant and refuse to run when the tenant cannot be established; a migration adds row-level security enforced by the database itself.
- An existing user's credentials can never be moved to another tenant on re-registration.

**Secrets and encryption**
- No encryption keys or provider secrets live in the codebase; every secret comes from the environment and the app refuses to fall back to built-in keys.
- Telephony and model credentials are encrypted at rest with a deployment-specific key.

**Webhooks and live media**
- Every inbound provider webhook is authenticated with a signature or shared secret, compared in constant time, and refuses requests when not configured.
- Live call-audio streams require a short-lived, per-call signed token.
- Recording downloads are restricted to the provider's own hosts over HTTPS, and credentials are never forwarded through redirects.

**Deployment**
- Containers run as a non-root user, HTTPS responses carry strict-transport-security, and the database binds to localhost only.
- Docker and environment template files contain no secrets, only required-variable placeholders.

**Roadmap (not yet built)**
- Envelope encryption for recordings and transcripts at rest, short-lived session tokens with rotation, Argon2id password hashing, a stricter content security policy for the console, and per-tenant access checks on recording playback endpoints.

---

## License

Private.
