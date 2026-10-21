# AICall — Complete Structural Map

Single source of truth for the current implementation. Any engineer or agent can read this file
and understand the system end to end without reading the source.

> **Scope authority:** `docs/DESIGN_BRIEF.md` (v2) defines the target product. Where it disagrees
> with this map, the brief wins and this map is updated to match. This map describes **what the
> code does today**, so it is the baseline for every phase.

- Repo root: `C:\Users\dev\aicall\ai_agent`
- Git: `https://github.com/CHINMAY-A007/ai-calling-platform` (private, branch `master`)
- Runtime: Docker Compose, project name `ai_agent`, network `ai_agent_default`
- Local entry: `http://localhost:8010` (public tunnel in "Public access" below)
- Target product: **AICall**, Palette B, Gemini-only LLM, Vobiz telephony, multi-tenant

---

## 1. Topology (the outer box)

```
                       Browser (server-rendered HTML + vanilla JS)
                                    |
                            HTTPS / WebSocket
                                    |
              +-------------------------------------------+
              |  aicall-bridge  (FastAPI / Uvicorn)      |
              |  image: ai_agent-app  (Python 3.11)     |
              |  port: host 8010 -> container 8000      |
              |                                           |
              |  /api/*    console + campaign + dashboard  |
              |  /vobiz/*  telephony webhooks              |
              |  /ws/*     media bridge (Vobiz <-> Gemini)  |
              |  /ui       HTML (console, login, voice)    |
              |                                           |
              |  +----------------+  +----------------+  |
              |  | worker loop   |  | RAG (sqlite)  |  |
              |  | campaign dial |  | role chunks   |  |
              |  +----------------+  +----------------+  |
              +--------|-----------------|----------------+
                       |                 |
        +--------------+-----------+  +--+----------------+
        |                          |  |                   |
  aicall-postgres            aicall-openwa            cloudflared
  postgres:16-alpine        rmyndharis/openwa        (public tunnel)
  host 5433 -> 5432         127.0.0.1:2785 -> 2785
  volume: ai_agent_pgdata   volume: ai_agent_openwa_data
  db: aicall  user/pass: postgres/postgres
```

| Container | Image | Ports | Purpose |
|---|---|---|---|
| `aicall-bridge` | `ai_agent-app:latest` (built locally) | `8010:8000` | The whole application |
| `aicall-postgres` | `postgres:16-alpine` | `5433:5432` | System of record, database `aicall` |
| `aicall-openwa` | `rmyndharis/openwa:latest` | `127.0.0.1:2785` | WhatsApp gateway (device session volume) |

**Mounts**

| Host path | Container path | Note |
|---|---|---|
| `./backend` | `/app/backend` | Live-mounted. Edit `.py`, then `docker restart aicall-bridge`. No rebuild. |
| `./call_recordings` | `/app/backend/data/call_recordings` | Live-mounted audio output (currently empty) |
| `frontend/` | `/app/frontend` | **Baked into the image.** Edit requires `docker compose up -d --build app` |
| `ai_agent_pgdata` | `/var/lib/postgresql/data` | Postgres volume |
| `ai_agent_openwa_data` | `/app/data` | OpenWA device session |

**Env injection**: `env_file: .env.production` plus hard overrides `DATABASE_URL`, `HOST`, `PORT`.
`backend/config.py` also loads repo `.env` (override=False) and `backend/.env` (override=True).

---

## 2. Boot sequence (what happens on `docker compose up`)

1. **Postgres** starts, creates database `aicall`, user `postgres`, password `postgres`. Healthcheck `pg_isready -U postgres`.
2. **App container** starts after `db` reports healthy.
3. `backend/main.py` -> `api.app:create_app()` -> `uvicorn main:app --host 0.0.0.0 --port 8000`.
4. `api/app.py` builds the FastAPI app, mounts `/static` (from `frontend/static`) and `/media`, and includes 18 routers.
5. `api/lifespan.py` on startup:
   - `init_db(data_dir)` — creates tables if missing.
   - `init_state()` — in-memory campaign/lead state.
   - `sync_all_role_sandboxes_on_startup()` — seeds packaged prompt/RAG **only for `sales_1..sales_6` and only into empty fields**. Never overwrites DB values.
   - Schedules `check_gemini_credits()` background probe (surfaces key/billing problems as console notifications).
   - Schedules `guard_loop()` (`services/call_guard.py`) — force-hangup for runaway calls.
   - Resumes campaign workers for roles whose "run wanted" flag survived the restart.
   - Starts `_scheduler_loop()` (`core/worker.py`) for scheduled campaigns/callbacks.
6. Health endpoint `GET /health` -> `{"status":"healthy","mode":"bridge","active_calls":0,"active_campaigns":0}`.

---

## 3. Backend module map

```
backend/
├── main.py                     # entrypoint: `from api.app import app`
├── config.py                   # Settings dataclass, FRONTEND_DIR, server_url_to_ws, validate_critical_config()
├── requirements.txt            # fastapi, uvicorn, httpx, websockets, numpy, onnxruntime,
│                               # pydantic, miniaudio, lameenc, aiofiles, python-multipart,
│                               # loguru, PyJWT, bcrypt, psycopg2-binary, openpyxl, xlrd
├── rag.py                      # SQLite RAG index (role-scoped chunks)
├── models/silero_vad.onnx      # Silero VAD model (2.3 MB, required for barge-in)
├── api/
│   ├── app.py                  # FastAPI factory, router wiring, static mounts, OpenAPI fallback
│   ├── lifespan.py             # startup/shutdown orchestration (see §2)
│   └── routes/
│       ├── __init__.py         # exports all 18 routers
│       ├── ui.py               # /  /ui  /console  /login  /dashboard  /bridge  /voice_test.html
│       ├── health.py           # /health
│       ├── auth_api.py         # POST /api/login, GET /api/me
│       ├── console_api.py      # prompts, RAG, roles, manual calls, recordings, tuning (1590 lines)
│       ├── dashboard_api.py    # /api/dashboard, /api/calls, /api/live, /api/campaigns/*, conversations
│       ├── campaign.py         # campaign CRUD, upload, sources, KPI, leads (1331 lines)
│       ├── vobiz.py            # /vobiz/answer|incoming|hangup|recording-callback|stream-status, WS /ws/vobiz
│       ├── vobiz_recordings.py # /api/vobiz/recordings* (proxy + lookup by call uuid)
│       ├── web_voice.py        # WS /ws/voice-test, /ws/web-demo (browser mic <-> Gemini)
│       ├── whatsapp.py         # Cloud API send/webhook + /demo/whatsapp page
│       ├── whatsapp_proxy.py   # OpenWA proxy (QR, status, send, analyze)
│       ├── callbacks.py        # scheduled callback queue
│       ├── schedules.py        # scheduled jobs
│       ├── cases.py            # campaign cases
│       ├── notifications.py    # bell feed
│       ├── events.py           # SSE /api/events/stream
│       └── factory.py          # legacy agent factory (agents table CRUD)
├── core/
│   ├── auth.py                 # JWT (HS256, 24 h), _VALID_USERS, open-access switch, role resolution
│   ├── state.py                # in-memory campaign state, role normalization, phone slots, save_role_state
│   ├── role_sandbox.py         # ALL_CONSOLE_ROLES, is_console_role (regex ^sales_\d+$), startup sync
│   ├── storage.py              # ALL Postgres access (psycopg2, thread-local connections)
│   ├── worker.py               # campaign worker loop, scheduler loop, resume logic
│   ├── dnc.py                  # do-not-call list
│   ├── outbound_numbers.py     # caller-ID selection, phone->role map
│   ├── phone_norm.py           # phone normalisation
│   ├── vobiz_credentials.py    # per-role Vobiz credentials resolution
│   ├── campaign_hours.py       # quiet hours + per-role calling windows
│   ├── campaign_payload.py     # lead payload shaping
│   ├── dashboard_state.py      # dashboard payload builder
│   ├── notifications.py        # notification store helpers
│   ├── events.py               # in-process event bus (SSE fan-out)
│   ├── rate_limit.py           # sliding-window limiter + global middleware (300/min per IP)
│   ├── kv_cache.py             # small in-memory cache
│   ├── greeting_pcm.py         # greeting PCM capture/validation/hash
│   ├── greeting_text_utils.py  # greeting coercion
│   ├── opening_line.py         # opening line builder + packaged fallback
│   └── utils.py
├── prompts/
│   ├── priya.py                # packaged first-run prompt + RAG for sales_1..sales_6
│   ├── starter templates     # packaged starter content
│   ├── RAG_SECTIONS.md         # RAG section layout reference
│   └── rag/
│       ├── starter/<vertical>/*.md  # starter knowledge chunks
│       └── starter/real_estate, starter/vehicle_renewal     # 11 knowledge chunks
├── services/
│   ├── vobiz_bridge/__init__.py   # live call loop, VAD, barge-in, silence watchdog (biggest file)
│   ├── vobiz_bridge/audio.py      # PCM / mu-law conversion, resampling
│   ├── vobiz_bridge/noise_filter.py # ANC, short-ack soft-forward
│   ├── vobiz_bridge/vobiz_applications.py # inbound number -> application registration
│   ├── vad.py                     # Silero VAD wrapper
│   ├── transcriber.py             # transcription
│   ├── call_analyzer.py           # post-call analysis
│   ├── call_recording.py          # WAV/MP3 writer, noise gate, HPF
│   ├── call_guard.py              # max-duration guard
│   ├── campaign_live.py           # live campaign session
│   ├── callback_time.py           # callback time parsing
│   ├── live_greeting_capture.py   # capture greeting audio live
│   ├── email_leads.py             # SMTP lead follow-up
│   ├── excel_report.py            # XLSX report export
│   ├── transcript_interest.py     # interest extraction from transcript
│   ├── whatsapp_leads.py          # WhatsApp -> lead
│   ├── whatsapp_conversation.py   # WhatsApp conversation handling
│   ├── browser_voice_bridge.py    # browser mic <-> Gemini (no PSTN)
│   └── sandbox_manager.py
├── data/                        # runtime state (bind-mounted via ./backend)
│   ├── rag.db                   # SQLite RAG index
│   ├── greetings/               # greeting_<role>.pcm + .meta
│   ├── conversation_logs/YYYY-MM-DD/<log_id>.jsonl
│   └── call_recordings/         # mounted from host ./call_recordings
├── campaign/                    # campaign audio (currently empty)
└── docs/RAG_CHUNK_INTEGRATION.md
```

---

## 4. Complete API surface (127 routes)

### Auth / UI
| Method | Path | Purpose |
|---|---|---|
| GET | `/` , `/ui` , `/bridge` , `/index.html` | Main console (prefers `console.html`) |
| GET | `/console` , `/console.html` | Operator console |
| GET | `/login` , `/login.html` | Login page (open-access mode auto-signs-in) |
| GET | `/dashboard` | 307 redirect to `/console` |
| GET | `/voice_test.html` | Browser mic <-> Gemini voice test |
| GET | `/health` | Liveness + active call/campaign counters |
| POST | `/api/login` | Issue JWT. Rate limit 60/min. Open access returns `sales_1` |
| GET | `/api/me` | Session meta: dashboard_role, can_switch_roles, available_roles |

### Roles, prompts, RAG, tuning
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/roles` | All console roles (base + every `sales_N` row in `role_state`) |
| POST | `/api/roles` | Create next free `sales_N` as an empty sandbox ("Add Sales") |
| GET | `/api/tuning` | Prompt, RAG, greeting, delay, vobiz config for a role |
| POST | `/api/tuning` | Full save for a role |
| POST | `/api/tuning/prompt` | Save one prompt section |
| POST | `/api/tuning/publish` | Publish prompt set, bump version |
| POST | `/api/tuning/record-greeting` | Upload greeting audio |
| POST | `/api/tuning/capture-greeting-live` | Capture greeting via Gemini Live |
| POST | `/api/tuning/upload-doc` | Upload knowledge document |
| GET | `/api/rag` | RAG source text for a role |
| POST | `/api/rag` | Save RAG source, reindex SQLite |
| POST | `/api/rag/reindex` | Rebuild role chunk index |
| POST | `/api/rag/upload` | Upload RAG document |
| GET | `/api/rag/query` | Query role-scoped chunks |

### Calls, dashboard, recordings
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/dashboard` | KPI payload for the dashboard |
| GET | `/api/calls` | Call list (filters, pagination) |
| GET | `/api/calls/{call_id}` | One call with transcript + analysis |
| GET | `/api/calls/{call_id}/download` | Download recording |
| POST | `/api/calls/{call_id}/reanalyze` | Re-run post-call analysis |
| GET | `/api/live` | Live calls / active sessions |
| GET | `/api/conversations` | Conversation list |
| GET | `/api/conversation-logs/{date}/{log_id}` | Raw JSONL conversation log |
| GET | `/api/manual/calls/recent` | Recent manual calls |
| GET | `/api/manual/calls/{call_id}` | Manual call detail |
| GET | `/api/manual/calls/{call_id}/recording` | Manual call audio |
| POST | `/api/manual/calls/{call_id}/reanalyze` | Re-analyse manual call |
| POST | `/api/manual/call` | **Place an outbound manual call** |
| GET | `/api/incoming/calls/recent` | Recent inbound calls |
| GET | `/api/incoming/calls/{call_id}` | Inbound call detail |
| GET | `/api/incoming/calls/{call_id}/recording` | Inbound audio |
| POST | `/api/incoming/calls/{call_id}/reanalyze` | Re-analyse inbound call |
| GET | `/api/vobiz/recordings` | List provider recordings |
| GET | `/api/vobiz/recordings/{recording_id}/stream` | Proxy stream recording audio |
| GET | `/api/vobiz/recordings/lookup/{call_uuid}/stream` | Lookup + stream by call uuid |
| GET | `/api/recordings/{date}/{filename}` | Serve local recording file |
| GET | `/api/phone-numbers` | Available caller IDs |
| POST | `/api/phone-numbers/select` | Choose active caller ID |
| POST | `/api/settings/vobiz` | Save Vobiz credentials per role/number |

### Campaigns
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/campaigns/status` | Campaign state, progress, per-role stats |
| POST | `/api/campaigns/control` | start / stop / pause / reset / wipe |
| GET | `/api/campaigns/events` | Campaign event log |
| GET | `/api/campaigns/files` | Uploaded lead files |
| POST | `/api/campaigns/files/upload` | Upload CSV/XLSX leads |
| POST | `/api/campaign/upload` , `/api/campaigns/upload` | Legacy upload alias |
| GET | `/api/campaign/state` | Campaign state alias |
| POST | `/api/campaign/start` , `/stop` , `/reset` , `/wipe` , `/toggle` , `/stop-all` | Control verbs |
| POST | `/api/campaign/inter-call-gap` | Set pacing between calls |
| GET | `/api/campaign/phone-numbers` | Caller IDs for campaigns |
| GET | `/api/campaign/sources` | Lead sources + toggles |
| POST | `/api/campaign/sources/toggle` , `/sources/run-only` | Source control |
| GET | `/api/campaign/manifest` , `/download` , `/kpi-summary` | Reporting |
| POST | `/api/campaign/reanalyze-all` , `/reanalyze-all/cancel` , GET `/reanalyze-all/progress` | Bulk re-analysis |
| GET | `/api/campaign/lead/{lead_id}/attempts` , `/transcript` , `/recording` | Per-lead drill-down |
| POST | `/api/campaign/lead/{lead_id}/analyze` , `/status` , `/whatsapp-sent` , `/send-details` | Per-lead actions |
| POST | `/api/campaign/reschedule` | Reschedule a call |
| GET/POST | `/api/campaign/lead/{lead_id}/virtual-meet` (+ `/cancel`, `/reschedule`) | Virtual meet links |

### Callbacks, schedules, cases, notifications, events
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/callbacks/queue` | Callback queue |
| POST/DELETE | `/api/callbacks`, `/api/callbacks/{id}` | Create/cancel callback |
| GET/POST | `/api/schedules`, DELETE `/api/schedules/{id}` | Scheduled jobs |
| GET/POST/PATCH/DELETE | `/api/cases`, `/api/cases/{id}`, `/activate`, `/deactivate` | Campaign cases |
| GET | `/api/notifications` | Bell feed |
| POST | `/api/notifications/{id}/read` , `/api/notifications/read-all` | Mark read |
| GET | `/api/events/stream` | Server-Sent Events live feed |

### Telephony (Vobiz) — currently disabled, credentials blank
| Method | Path | Purpose |
|---|---|---|
| GET/POST | `/vobiz/answer` | Return answer XML with media WebSocket URL |
| POST | `/vobiz/incoming` | Inbound call entry point |
| GET/POST | `/vobiz/hangup` | Hangup webhook |
| POST | `/vobiz/recording-callback` | Provider recording callback |
| POST | `/vobiz/stream-status` | Stream status callback |
| GET | `/vobiz/greeting/{role}.wav` | Serve pre-recorded greeting |
| WS | `/ws/vobiz` | **Bidirectional audio bridge: Vobiz <-> Gemini Live** |

### WhatsApp
| Method | Path | Purpose |
|---|---|---|
| GET/POST | `/api/whatsapp/webhook` | Cloud API inbound |
| POST | `/api/whatsapp/send-message` , `/send-details` , `/send-dummy` | Outbound |
| GET | `/api/whatsapp/proxy/status` , `/proxy/qr` | OpenWA status + QR |
| POST | `/api/whatsapp/proxy/send` , `/message` , `/analyze` | OpenWA send/analyze |
| GET | `/demo/whatsapp` , `/demo/whatsapp/qr.png` | WhatsApp console page |

### Legacy factory
`GET/POST /agents`, `GET/POST/DELETE /agent/{id}`, `POST /agent/{id}/leads`,
`POST /agent/{id}/start-call`, `/update`, `/upload-doc`, `POST /call`.

### WebSocket
`/ws/vobiz` (telephony audio), `/ws/voice-test`, `/ws/web-demo` (browser audio).

---

## 5. Database (`aicall`, PostgreSQL 16)

| Table | Purpose | Key columns |
|---|---|---|
| `role_state` | **Authoritative per-agent config** | `role` PK, `prompt`, `rag`, `greeting_text`, `prompt_parts` JSON, `delay_sec`, `vobiz_config` JSON, `updated_at` |
| `leads` | Campaign leads | `role`, `name`, `phone`, `status`, `analysis` JSON, `extra` JSON, whatsapp/email flags, `recording_url` |
| `call_attempts` | Each dial attempt | `lead_id`, `role`, `attempt_number`, `status`, `disposition`, `summary`, `rating`, `duration_sec` |
| `manual_calls` | Manual + callback call records | `role`, `camp_id`, `to_phone`, `status`, `duration_sec`, `analysis_json`, `recording_url` |
| `incoming_calls` | Inbound call records | `role`, `camp_id`, `from_phone`, `status`, `vobiz_call_uuid`, `recording_url` |
| `scheduled_callbacks` | Callback queue | `role`, `phone`, `scheduled_at`, `status`, `disposition`, `rating` |
| `schedules` | Scheduled jobs | `role`, `run_at`, `status`, `stop_at` |
| `cases` | Campaign cases | `role`, `name`, `active` |
| `virtual_meets` | Meeting links | `lead_id`, `role`, `meet_date`, `meet_time` |
| `dnc_list` | Do-not-call numbers | `phone` PK |
| `notifications` | Console bell | `role`, `kind`, `title`, `body`, `read`, `created_epoch` |
| `conversation_messages` | Persisted turns | `phone`, `role` (user/assistant), `message` |
| `agents` | Legacy factory agents | `id`, `role`, `name`, `prompt`, `voice`, `knowledge_files` |
| `agent_leads` | Factory agent leads | `agent_id`, `lead_id`, `phone` |
| `app_meta` | Key/value metadata | `key` PK, `value` |

Current data state: **role_state = 14 rows** (`sales_1..sales_14`), everything else **0 rows**
(leads, manual_calls, call_attempts, incoming_calls, scheduled_callbacks, notifications all cleared).

---

## 6. Frontend

```
frontend/
├── templates/
│   ├── console.html   (1724 lines) — the whole console; 8 page sections
│   ├── login.html     — open-access auto sign-in
│   ├── index.html     — slim operator landing
│   ├── voice_test.html— browser mic <-> Gemini
│   ├── DESIGN_SYSTEM.md, README.md, UI_REDESIGN_COMPLETE.md
└── static/
    ├── css/styles.css, material-symbols.css, roboto.css
    ├── fonts/*.woff2, *.ttf
    ├── apexcharts.min.js
    └── js/
        ├── restored.js      (2733) — prompts/RAG/tuning pages, greeting audio, CSV export
        ├── campaign.js      (1656) — campaign UI, lead upload, sources, pacing, leads table
        ├── charts.js        (1042) — ApexCharts dashboard charts
        ├── app.js           (897)  — app shell, role switching, date filters, sidebar, SSE
        ├── api_utils.js     (700)  — auth helper, role normalisers, toast component
        ├── greeting_audio.js (238) — record/upload/preview greeting
        ├── campaign_cases.js (223) — cases panel
        ├── agents.js        (92)  — legacy factory agents
        └── voice.js         (52)  — voice test page
```

**Console page sections** (id attributes): `page-dashboard`, `page-calls`, `page-conversations`,
`page-live`, `page-campaigns`, `page-prompts`, `page-rag`, `page-notifications`.

**Client state**: `localStorage` keys `aicall_token`, `aicall_role`, `aicall_email`;
`sessionStorage` snapshot keys `aicall_dash_snap_*`, `aicall_leads_snap_*`.
Role is resolved by `api_utils.js` from the JWT, falling back to `localStorage`, default `sales_1`.

---

## 7. End-to-end data flows

### 7.1 Outbound manual call
1. Operator picks a number + role in the console -> `POST /api/manual/call?role=sales_N`.
2. `api/routes/console_api.py` resolves the caller ID from `core/outbound_numbers.py` and the
   credentials from `core/vobiz_credentials.py`, then calls the Vobiz REST API
   `POST https://api.vobiz.ai/api/v1/Account/{auth_id}/Call/`.
3. Vobiz is given four URLs built from `VOBIZ_PUBLIC_BASE_URL`:
   answer, hangup, stream-status, recording-callback.
4. Vobiz calls `GET /vobiz/answer`, which returns XML containing a `wss://.../ws/vobiz` stream
   (host from `VOBIZ_STREAM_PUBLIC_BASE_URL` or the request Host).
5. Vobiz opens `WS /ws/vobiz`. `services/vobiz_bridge/__init__.py` resolves the role from the
   camp id (`manual_<role>_<uuid>` / `sched_cb_<role>_<id>`), loads `role_state`
   (prompt, rag, greeting_text, voice), and starts the Gemini Live session.
6. Audio: Vobiz mu-law 8 kHz <-> PCM 16 kHz (`audio.py`) <-> Gemini Live
   `wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent`
   with model `models/gemini-3.1-flash-live-preview`, voice `Leda`.
7. Turn taking: Silero VAD (`backend/models/silero_vad.onnx`) optional, hybrid energy gate by
   default; barge-in needs ~5 consecutive frames with RMS/SNR/dominance thresholds; short
   acknowledgements are soft-forwarded; echo guard ~120 ms; silence watchdog 3 x 8 s; hard cap
   `MAX_CALL_SECONDS=300`.
8. Greeting: `GEMINI_LIVE_FIRST_OPENING=false` plays the pre-recorded PCM first, then the
   Gemini turn starts. `true` makes Gemini speak the opener.
9. Recording: caller + agent tracks, WAV/MP3, optional noise gate (`CALLER_NOISE_GATE_*`) and HPF
   (`CALLER_HPF_*`), written under `call_recordings/` (manual) or `backend/campaign/` (campaign).
10. On hangup: mark the call row, pull the provider recording, run post-call analysis
    (Gemini REST `generateContent`, prompt `GEMINI_CALL_ANALYSIS_PROMPT`), store
    transcript/summary/sentiment/rating in `manual_calls`, push a notification, optionally send
    WhatsApp / email, and emit an SSE event.

### 7.2 Campaign run
1. `POST /api/campaigns/files/upload` (CSV/XLSX) -> `core/campaign_payload.py` normalises rows
   into `leads` with `status='pending'`.
2. Operator starts: `POST /api/campaigns/control` -> `core/worker.py` spawns
   `_campaign_worker_role(role)` per role.
3. Worker loop: honours per-role calling window (`SALES_N_CALL_WINDOW_*`), global quiet hours
   (`CAMPAIGN_QUIET_*`), DNC (`dnc_list`), inter-call gap, retry with backoff, and the daily
   per-phone limit.
4. Each dial -> `manual_calls` row with `camp_id` = Manual/campaign id, then the same Vobiz
   bridge as §7.1.
5. Outcome -> `call_attempts` row; a `callback_requested` disposition -> `scheduled_callbacks`
   row and the callback queue; optional `virtual_meets` link.
6. Re-analysis of completed calls -> `POST /api/campaign/reanalyze-all` (progress polled from
   `/api/campaign/reanalyze-all/progress`).

### 7.3 Inbound call
`POST /vobiz/incoming` -> role resolved from the called number (Vobiz config / `role_state.vobiz_config`)
-> same answer + stream path -> rows land in `incoming_calls`.

### 7.4 RAG
`role_state.rag` (text) is the source of truth. `rag.py` chunks it per role into
`backend/data/rag.db` (`chunks.source = role`). `GET /api/rag/query` returns only that role's
chunks. `POST /api/rag/reindex` rebuilds. The index can always be rebuilt from the DB.

### 7.5 Prompts and greeting
`role_state.prompt` (or `prompt_parts` JSON with sections/version/history/published) is the
authoritative prompt. Sections: System, Greeting, Fallback, Escalation, Closing, Compliance,
Variables, History. Save endpoints call `_verify_role_saved()` and return **HTTP 500** if the
write did not persist. `POST /api/tuning/publish` bumps the version.

### 7.6 WhatsApp
OpenWA container holds the linked device in `ai_agent_openwa_data`. The app talks to it over
`OPENWA_API_URL=http://openwa:2785` (internal DNS). `whatsapp_proxy.py` proxies QR/status to
the browser; `whatsapp.py` handles the Meta Cloud API webhook and sends. The session survives
restarts because it lives in the volume.

### 7.7 Live updates
`core/events.py` is an in-process bus. `GET /api/events/stream` is an SSE channel; the console
subscribes and re-renders affected panels. `core/notifications.py` writes bell rows.

---

## 8. Configuration reference

### `docker-compose.yml` (exact current file)
```yaml
services:
  db:
    image: postgres:16-alpine
    container_name: aicall-postgres
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: aicall
    restart: unless-stopped
    ports: ["5433:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 3s
      retries: 10

  app:
    build: .
    container_name: aicall-bridge
    ports: ["8010:8000"]          # host 8000 was taken by callplatform
    env_file: [.env.production]
    environment:
      DATABASE_URL: postgresql://postgres:CHANGE_ME@db:5432/aicall
      HOST: 0.0.0.0
      PORT: 8000
    volumes:
      - ./call_recordings:/app/backend/data/call_recordings
      - ./backend:/app/backend
    depends_on:
      db: {condition: service_healthy}
    restart: unless-stopped

  openwa:
    image: rmyndharis/openwa:latest
    container_name: aicall-openwa
    ports: ["127.0.0.1:2785:2785"]
    environment:
      - OPENWA_API_KEY=owa_k1_...
      - OPENWA_SESSION_ID=00000000-0000-0000-0000-000000000001
    volumes: [openwa_data:/app/data]
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "curl -fsS http://127.0.0.1:2785/health >/dev/null || exit 1"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  pgdata:
  openwa_data:
```

### `.env.production` — active keys
```
HOST=0.0.0.0
PORT=8000
SERVER_URL=https://your-server.example.com
JWT_SECRET_KEY=<set>
RAG_ENABLED=true
CALL_RECORDING_ENABLED=true
CONVERSATION_LOG_ENABLED=true
CAMPAIGN_QUIET_HOURS_ENABLED=false
CAMPAIGN_QUIET_START=19:30 / CAMPAIGN_QUIET_END=09:30
GEMINI_LIVE_MODEL=models/gemini-3.1-flash-live-preview
GEMINI_LIVE_VOICE=Leda / VOICE_NAME=Leda
GEMINI_LIVE_START_SENSITIVITY=START_SENSITIVITY_HIGH
GEMINI_LIVE_END_SENSITIVITY=END_SENSITIVITY_HIGH
GEMINI_LIVE_VAD_SILENCE_DURATION_MS=550
GEMINI_LIVE_HYBRID_END_SILENCE_MS=700
GEMINI_LIVE_HYBRID_ENERGY_THRESHOLD=500
GEMINI_LIVE_FIRST_OPENING=false
GEMINI_LIVE_HYBRID_VAD_ENABLED=true
SILERO_VAD_ENABLED=true / SILERO_VAD_THRESHOLD=0.5 / SILERO_VAD_BARGE_IN=true
CALLER_NOISE_GATE_ENABLED=true / CALLER_HPF_ENABLED=true / CALLER_HPF_CUTOFF_HZ=80
SALES_1_CALL_WINDOW_START=09:30 / END=18:30
SALES_2_CALL_WINDOW_START=09:30 / END=18:30
MAX_CALL_SECONDS=300
VOBIZ_RECORDING_FORMAT=wav
DATABASE_URL=postgresql://postgres:CHANGE_ME@db:5432/aicall
AUTH_REQUIRED=false
OPEN_ACCESS_EMAIL=operator@aicall.local
```

**Currently blanked on purpose (no calls can be placed or received):**
`VOBIZ_AUTH_ID`, `VOBIZ_AUTH_TOKEN`, `VOBIZ_FROM_NUMBER`, `VOBIZ_PUBLIC_BASE_URL`,
`VOBIZ_STREAM_PUBLIC_BASE_URL`, and every `VOBIZ_SALES_N_PHONE_*`.

`GEMINI_API_KEY` is present and live (the startup probe logs "Gemini credits probe OK").
`DEEPSEEK_API_KEY` is removed. `.env.example` holds the full key list with empty values.

> **Phase 4 target (brief §6.9):** the Vobiz credentials move into the encrypted, masked
> Telephony section. `VOBIZ_*` env keys become a legacy fallback only.

---

## 9. Auth mode

`backend/core/auth.py` has one switch:

| `AUTH_REQUIRED` | Behaviour |
|---|---|
| `false` (current) | `get_current_user` returns a default operator (`sales_1`, `can_switch_roles=true`) even with no token. `verify_password` always returns `sales_1`. `/api/login` issues a real JWT for any input. Login page auto-signs-in and redirects to `/console`. |
| `true` | Original behaviour: bcrypt check against `_VALID_USERS`, 401 without a valid Bearer JWT. |

The JWT machinery (HS256, 24 h, `JWT_SECRET_KEY`) is fully intact and is re-enabled by flipping
the one env var. Nothing else changes.

> **Phase 2 target (brief §7):** this switch is *extended*, not replaced. `true` becomes the
> production default with real sign up, sign in, forgot password, `tenant_id` in the JWT and
> `tenant_id` on every table. `false` stays available for local demos and for running the one-off
> migration of the existing `role_state` sandboxes into the first tenant. The current hard coded
> `_VALID_USERS` store becomes the seed for the first tenant owner.

---

## 10. Public access

- Local: `http://localhost:8010`
- Public: `https://your-tunnel.example.com` (Cloudflare quick tunnel,
  `cloudflared tunnel --url http://localhost:8010`, running as a background process).
  The hostname changes whenever the tunnel restarts.
- Postgres is exposed on `0.0.0.0:5433` (fine locally, firewall it before exposing the host).
- The OpenWA UI is bound to `127.0.0.1:2785` and is not reachable from the tunnel.

---

## 11. Operating commands

```bash
cd C:\Users\dev\aicall\ai_agent

docker compose ps                 # status of the three containers
docker compose up -d --build app  # rebuild image (needed after frontend edits)
docker restart aicall-bridge      # after backend .py edits only
docker compose logs -f app        # live logs
docker compose down               # stop (keeps volumes)

# database
docker exec aicall-postgres psql -U postgres -d aicall -c "SELECT role, length(prompt) FROM role_state ORDER BY role;"
docker exec aicall-postgres pg_dump -U postgres -d aicall -Fc -f /tmp/aicall.dump
docker cp aicall-postgres:/tmp/aicall.dump C:\Users\dev\aicall\export\aicall.dump

# tunnel
& "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://localhost:8010 --no-autoupdate
```

---

## 12. Known quirks to respect before changing anything

1. **Frontend is baked into the image.** `docker-compose.yml` bind-mounts only `./backend`.
   Editing `frontend/` needs a rebuild (`docker compose up -d --build app`) or a temporary
   `docker cp` into the running container.
2. **Backend is live-mounted.** `backend/*.py` edits need only a container restart.
3. **`role_state` is authoritative.** Never seed packaged prompt/RAG files over non-empty DB
   values. `sync_all_role_sandboxes_on_startup` only fills empty fields and only for `sales_1..sales_6`.
4. **DB outages silently break saves.** `restart: unless-stopped` on `db` plus the
   `_verify_role_saved()` check (HTTP 500 on failure) guard this. Keep Postgres healthy.
5. **Dynamic roles.** `ALL_CONSOLE_ROLES` lists only `sales_1..sales_6`, but the code and the UI
   accept any `^sales_\d+$` via `core.role_sandbox.is_console_role()`. Do not hard-code 6.
6. **Save endpoints verify persistence** and return 500 instead of a false success.
7. **Timestamps** are stored as text in the DB; the campaign worker and the console use
   `Asia/Kolkata` for windows. Keep this consistent if you add timezone support.
8. **Recordings live in two trees**: `call_recordings/` (manual, host-mounted) and
   `backend/campaign/` (campaign). Copy both for a faithful clone.
9. **The Vobiz provider is disabled** (blank credentials). `validate_critical_config()` will
   report "Vobiz is partially configured" only if a credential is half-set. With everything blank
   the app simply cannot place calls.
10. **OpenWA API key** is defined in both `.env.production` and the compose `environment` block.
    The compose value wins for the container.
11. **`.env.production` and the DB dump are git-ignored.** `.env.example` documents every key.

---

## 13. Where the remaining legacy brand strings are (Phase 2 work)

These still carry the old product names and are scheduled for the rebrand pass:

| Where | Strings |
|---|---|
| `frontend/templates/login.html` | `AICall`, `AICall` (title, brand block, footer) |
| `frontend/templates/console.html` | `AICall`, `AICall`, tenant labels in headers and footers |
| `frontend/templates/index.html` | `AICall Bridge` (already renamed), other tenant copy |
| `backend/prompts/*`, `backend/prompts/rag/*` | `AICall`, `AICall`, `AICall` domain content |
| `backend/core/auth.py` | `_VALID_USERS` emails (`admin@aicall.ai`), `AICall@2026` password hash |
| `backend/core/role_sandbox.py` | `ROLE_DISPLAY_NAMES` ("Agent 1" ... "Agent 6") |
| `frontend/static/js/*` | `__AICALL_SESSION__`, `aicall-api-root` meta names |
| `backend/api/lifespan.py` | `AICALL_DATA_DIR` env var name |
| `backend/core/auth.py` | `AICALL_JWT_EPHEMERAL` salt prefix |
| `backend/services/sandbox_manager.py`, `backend/core/state.py` | legacy role aliases |

The database itself is clean: a full scan of every `text` column across all 15 tables returns
zero occurrences of the old names, and no phone numbers remain in prompts, RAG or greetings.
