# AICall — AI Voice Calling Platform

**AICall** is a self-hosted AI voice calling platform for any business. A company signs up,
connects its own telephony and model stack, uploads leads into campaigns, and runs AI agents
that place outbound calls with live monitoring, transcripts, recordings and analytics.
It places outbound calls with a live AI voice agent, mirrors the caller's language, sends project
details over WhatsApp, schedules callbacks, and gives the whole team a real-time console with
transcripts, ratings, emotion analysis and campaign analytics.

The console is served at `/console`. The company name in the top bar is the tenant name, taken
from sign up, so no business is hard coded in the platform. Each client names it themselves.

Console pages: **Dashboard** (live and performance metrics, four charts, recent activity,
callback queue), **Campaigns** (one workspace with its own leads, fields, agent and calling
window), **Prompts** (System, Greeting, Fallback, Escalation, Closing, Compliance, Variables,
History), **MCP** (expose AICall to other CRMs, and pull leads from theirs). The layout is fully
responsive and works on a 390px phone screen.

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

Main components:

| Component | File | Responsibility |
|---|---|---|
| App factory and router wiring | `backend/api/app.py` | Builds the FastAPI app, mounts static/media, includes 18 routers |
| Startup orchestration | `backend/api/lifespan.py` | Schema init, role sandbox sync, worker resume, health probe, call guard |
| Live call bridge | `backend/services/vobiz_bridge/` | Vobiz WebSocket ⇄ Gemini Live WebSocket, audio conversion, VAD, barge-in, tool calls |
| Campaign worker and scheduler | `backend/core/worker.py` | Outbound queue, pacing, retries, callback executor, scheduled campaigns |
| Telephony webhooks | `backend/api/routes/vobiz.py` | Answer/hangup/incoming/recording-callback/stream-status endpoints and `/ws/vobiz` |
| RAG store | `backend/rag.py` | SQLite FTS5 chunk index, per role |
| GraphRAG | `backend/core/graph_rag.py` | Entity graph over the knowledge base, per role |
| Post call analysis | `backend/services/call_analyzer.py`, `backend/core/call_outcome.py` | Disposition, rating, emotion, summary, share of voice |
| Tenant isolation | `backend/core/tenancy.py`, `scripts/migrate_tenants.py` | Tenant context, Postgres row level security |
| MCP server and client | `backend/api/routes/mcp.py` | JSON-RPC 2.0 tools, external CRM connectors |

---

## How the LLM gets its knowledge

This is the question most people have about the system, so it gets its own section.

**AICall does not train or fine-tune any model.** The voice agent is a hosted foundation model,
the Gemini Live API, and all of its behaviour comes from three things assembled at runtime:
the prompt set, the knowledge base, and per-call context. There is no training pipeline, no
fine-tuning job, and no custom weights anywhere in the repository.

### 1. The prompt set (the agent's standing instructions)

Every agent has a prompt set with eight sections, edited in the console under **Prompts**:
System, Greeting, Fallback, Escalation, Closing, Compliance, Variables and History. Draft and
published states are separate, and every save is versioned with diffs and restore.

- The **System** section is the persona: who the agent is, what it sells or says, how it
  handles objections, and the rules it must not break.
- The **Compliance** section carries the hard rules (identity disclosure, forbidden claims,
  do-not-call handling) so they can be reviewed separately from sales copy.
- **Variables** are placeholders such as `{{customer_name}}` that are interpolated per call.
  Uploading a prompt document auto-detects placeholders and writes them into Variables
  (`backend/core/prompt_variables.py`).

### 2. The knowledge base (retrieval-augmented grounding)

Each agent or campaign has a source text knowledge base: product docs, price lists, FAQs,
project details. It is indexed locally, with no external vector database:

- **Chunking** (`backend/rag.py`): heading-aware splitting. Markdown heading lines open new
  sections, parent heading stacks stay attached to subsections, and long sections are split
  further with overlap so facts are not cut in half.
- **Index** (`backend/rag.py`): chunks are stored in SQLite with an FTS5 full-text index. The
  `source` column doubles as the role key, so retrieval is scoped per agent and one agent can
  never pull another agent's knowledge.
- **GraphRAG** (`backend/core/graph_rag.py`): on top of the chunk index, a lightweight entity
  graph is built in the same SQLite file. Entities are extracted from each chunk (capitalized
  phrases, measurements like prices and areas, and domain signal words, with a stop-word list
  for noise). Entities that appear in the same chunk get an edge. Tables: `graph_entities`,
  `graph_edges`, `graph_chunks`, `graph_meta`. At query time, entities matching the question
  become seeds, their neighbours are added, and chunks are scored by coverage of the expanded
  set plus plain word overlap. This pulls in chunks that talk about things connected to the
  question, which plain word matching misses. There is intentionally **no Neo4j, NetworkX or
  other external graph dependency**; the graph is a few SQLite tables built with the standard
  library. The console's knowledge query preview runs `graph_rag.search(role, query, top_k=6)`
  (`backend/api/routes/console_api.py`, `backend/api/routes/campaign_workspace.py`).

### 3. Prompt assembly at call setup

When a call connects, `backend/services/vobiz_bridge/__init__.py` builds the exact system
context the model sees:

1. Resolve the campaign or role, load its published prompt from the database, falling back to
   the packaged starter template (`backend/prompts/priya.py`).
2. Cap the persona text first (about 35,000 characters, `max_system_prompt_chars`), so a large
   edited prompt can never push the knowledge base out of the context.
3. Append the knowledge base text: the campaign's own KB for campaign calls, otherwise the
   role's KB. Sandbox and factory legs are excluded so they never inherit the wrong KB.
4. Resolve the greeting (campaign greeting, inbound greeting, or role default) and interpolate
   lead fields such as the contact's first name (`backend/core/opening_line.py`).
5. Attach the `end_call` function tool and a mandatory tool-calling directive, so the model
   hangs up cleanly when a conversation concludes.
6. Apply the campaign's language mode: free mirroring, or a fixed language restricted to the
   model's supported set.

### 4. Guardrails in the live path

- The model can only act through one declared tool, `end_call`, with a constrained reason set.
- `services/call_guard.py` runs as a background loop and force-hangs runaway calls.
- Calling windows, quiet hours and the do-not-call list are enforced before dialing
  (`backend/core/campaign_hours.py`, `backend/core/dnc.py`), not left to the model.
- Recordings pass through a noise gate and high-pass filter, and barge-in uses a Silero VAD
  model so the caller can interrupt naturally.

### 5. What "evaluation" means here (and what it does not)

Implemented today:

- **Post call analysis** (`backend/services/call_analyzer.py`): after each call, the recording
  and transcript go to Gemini REST `generateContent` with a configurable analysis prompt. The
  model returns JSON which is parsed defensively (fence stripping, `json.loads`, `{}` on
  failure) and constrained: the disposition must be one of `demo_booked`, `interested`,
  `pricing_inquiry`, `inquiry`, `callback_requested`, `service_booking`, `complaint`,
  `not_interested`, `other`. Rating, emotion, summary and next steps are stored on the call.
- **Outcome pipeline** (`backend/core/call_outcome.py`): normalizes transcripts into speaker
  turns, computes share of voice and a QA rating, and feeds the dashboard's success rate
  (positive outcomes over answered calls) and sentiment charts.
- **Regression tests**: `tests/test_voice_and_call_outcome.py` and `tests/test_rag_graphrag.py`
  pin the outcome pipeline and the retrieval/graph behaviour.

Not implemented (see Roadmap): formal quality metrics such as precision/recall/F1 over answer
correctness, and LLM-as-judge scoring pipelines. Do not read the current analysis step as one
of those; it is per-call business analysis, not a measured evaluation harness.

---

## Call flow, end to end

### Outbound (campaign) call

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

### Inbound call

An inbound call to a tracked number hits `POST /vobiz/incoming`, which resolves the agent from
the called number (`backend/core/outbound_numbers.py`), checks capacity, and answers with the
same media WebSocket flow. The agent uses the inbound greeting, the same prompt set and
knowledge base, and the same post-call pipeline. Inbound WhatsApp messages become leads through
`backend/services/whatsapp_leads.py`.

### Queueing, pacing and capacity

- One worker loop per running campaign (`backend/core/worker.py`) walks the lead queue through
  the status machine: `pending → dialing → ringing → answered → completed`, with `no_answer`,
  `busy`, `failed`, `callback_requested`, `do_not_call` as terminal or requeue states.
- Capacity is explicit, not implied: `max_concurrent_calls` (default 3) caps total active Vobiz
  calls system-wide, with separate concurrent inbound and outbound channel limits (default 1
  each), checked in `backend/core/state.py` before any call is placed or answered.
- Per-role Vobiz call slots and per-phone slots are acquired before dialing and released after
  hangup, so a crashed leg cannot hold capacity forever.
- Pacing sleeps between dials are cancellable, so stopping a campaign stops the queue quickly.
- The scheduler loop picks up scheduled campaigns and requested callbacks when they come due.
- Calling windows and quiet hours are checked before every dial; the do-not-call list is
  always honoured.

### Latency behaviour

- Audio streams both ways for the whole call: telephony-side mu-law 8 kHz is converted to and
  from PCM 16 kHz for Gemini Live, with no store-and-forward step in the media path.
- The greeting is pre-captured PCM (validated and hashed, `backend/core/greeting_pcm.py`), so
  the first words play immediately without waiting on the model.
- Silero VAD (`backend/models/silero_vad.onnx`) drives barge-in: the caller can interrupt, and
  the agent stops talking. An echo guard and a silence watchdog cover the edge cases.
- Model round trips in the media path are a single WebSocket hop to Gemini Live; the heavier
  work (analysis, transcription) happens after hangup and never blocks the conversation.

---

## Tech stack

| Component | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn, psycopg2 |
| Database | PostgreSQL 16, row level security for tenant isolation |
| AI voice | Gemini Live, `models/gemini-3.1-flash-live-preview`, WebSocket |
| Post call analysis | Gemini REST `generateContent` |
| Transcription | Gemini REST, speaker separated |
| Retrieval | SQLite FTS5 + a custom entity graph (no external vector or graph DB) |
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
│   │   ├── state.py                   # in-memory campaign state, call capacity
│   │   ├── worker.py                  # campaign worker and scheduler
│   │   ├── graph_rag.py               # entity graph retrieval over the knowledge base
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
│   │   ├── priya.py                   # blank, citizen outreach, real estate, vehicle renewal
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
├── tests/                             # security, tenancy, flow, RAG and audio tests
├── docs/
│   ├── DESIGN_BRIEF.md                # the design system and the scope
│   ├── SYSTEM_MAP.md                  # the full structural map
│   └── images/
├── docker-compose.yml
├── Dockerfile
└── .env.example
```

---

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
AUTH_REQUIRED=true
OPEN_ACCESS_EMAIL=operator@your-company.com
JWT_SECRET_KEY=change-me

# AI
GEMINI_API_KEY=your_key
GEMINI_LIVE_MODEL=models/gemini-3.1-flash-live-preview
GEMINI_LIVE_VOICE=Leda
GEMINI_CALL_ANALYSIS_MODEL=gemini-2.5-flash

# Telephony (Vobiz)
VOBIZ_AUTH_ID=your_auth_id
VOBIZ_AUTH_TOKEN=your_token
VOBIZ_FROM_NUMBER=+91XXXXXXXXXX
VOBIZ_PUBLIC_BASE_URL=https://your-domain.com
VOBIZ_STREAM_PUBLIC_BASE_URL=https://your-domain.com
VOBIZ_WEBHOOK_SECRET=your_webhook_secret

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
```

Secrets are read from the environment only. The app refuses to start or refuses the affected
route when a required secret is missing; there are no built-in fallback keys.

### 3. Run

```bash
docker compose up -d --build
```

The console is at `http://localhost:8010/console`. `GET /health` reports voice, telephony and
model status separately.

### 4. Public access

A cloudflared quick tunnel can publish the console; the hostname changes on every restart, so
read the current one from the tunnel container logs rather than hardcoding it.

---

## MCP integration

### AICall as an MCP server

Every console capability is also an MCP tool, so another CRM or an AI client can drive the
platform over JSON-RPC 2.0:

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

## Testing

The `tests/` suite covers the security hardening, the tenant isolation, the telephony contract
and the ML-adjacent pipelines:

| File | Covers |
|---|---|
| `tests/test_security_criticals_dec2026.py`, `tests/test_security_next_dec2026.py` | 40 attack-shaped security tests: auth, tenant isolation, webhook signatures, stream tokens, recording proxy restrictions |
| `tests/test_tenancy.py` | Cross-tenant isolation, proved against the database |
| `tests/test_telephony_security.py`, `tests/test_vobiz_telephony_recording.py` | Telephony webhook and recording handling |
| `tests/test_rag_graphrag.py` | Chunking, FTS retrieval and the entity graph |
| `tests/test_voice_and_call_outcome.py` | Transcript normalization, share of voice, outcome pipeline |
| `tests/test_realtime_audio_interruption.py` | Noise gate, rumble/hiss attenuation, voice isolation |
| `tests/test_flow_contracts.py`, `tests/test_makecall_flow.py` | End to end call flow contracts |
| `tests/test_crm_mcp_security.py` | MCP surface security |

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

---

## Roadmap (not implemented today)

These are deliberate next steps, listed here so the current feature set is described honestly:

- **LLM evaluation harness**: versioned prompt/knowledge regression sets with measured
  precision/recall/F1 on answer correctness, and an optional LLM-as-judge scorer for call
  quality. Today the platform analyses calls after the fact but does not compute these metrics.
- **Vector retrieval**: embedding-based chunk retrieval alongside (or instead of) FTS5 and the
  entity graph, for paraphrase-heavy questions.
- **External graph store**: if knowledge bases outgrow SQLite, the GraphRAG layer can move to a
  dedicated graph database such as Neo4j.
- **Envelope encryption** for recordings and transcripts at rest, short-lived session tokens
  with rotation, Argon2id password hashing, a stricter content security policy for the console,
  and per-tenant access checks on recording playback endpoints.

---

## License

Private.
