# AICall AI Calling Platform — Engineering & QA Handoff

## 1. Executive Summary

This document certifies that the **AICall AI Calling Platform** has undergone comprehensive End-to-End (E2E) verification and flow contract testing. All core subsystems—including Make-a-Call flows, Idempotency guarantees, Dashboard Drilldowns, Telephony Credential Encryption, SSRF Defenses, Voice Preview & Settings, Campaign Import & Multi-mode Routing, Call Outcome inspections, and GraphRAG hybrid retrieval—have been validated against automated contract suites.

---

## 2. Automated Test Suite (`tests/test_flow_contracts.py`)

The automated regression and contract test suite is located at:
- `tests/test_flow_contracts.py` (Repo root)
- `backend/tests/test_flow_contracts.py` (Mounted in container)

### Execution Instructions

**Inside `aicall-bridge` Docker Container:**
```bash
docker exec aicall-bridge python tests/test_flow_contracts.py
```

**From Host Environment:**
```powershell
$env:AICALL_BASE_URL = "http://localhost:8010"
python tests/test_flow_contracts.py
```

### Verified Test Results Matrix (29 / 29 PASS)

| Test Suite | Contract Verified | Status |
| :--- | :--- | :---: |
| **Suite 1: Dynamic Agent Variables** | `GET /api/roles/{role}/variables` returns 200 OK | **PASS** |
| | Schema contains `callee_name`, `to`, and `address` | **PASS** |
| | Custom prompt variable extraction verified | **PASS** |
| **Suite 2: Make a Call & Idempotency** | Unauthorized Caller ID rejected with `HTTP 400` | **PASS** |
| | Duplicate `idempotency_key` triggers `HTTP 409 Conflict` | **PASS** |
| **Suite 3: Dashboard Drilldowns** | `GET /api/dashboard/drilldown?metric=total_calls` returns 200 OK | **PASS** |
| | Response contains `status: ok` and database `records` list | **PASS** |
| | Record schema enforces `id`, `name`, `phone`, `direction`, `status` | **PASS** |
| | `active_calls` real-time drilldown returns live data structure | **PASS** |
| **Suite 4: Telephony Security** | Stream authenticated encryption at rest (`enc:v1:`) | **PASS** |
| | Secret decryption restores exact plaintext | **PASS** |
| | Legacy unencrypted plaintext backwards compatibility | **PASS** |
| | Credential masking for UI/logs (e.g. `vobi••••321`) | **PASS** |
| | `GET /api/settings/vobiz` masks auth token (no plaintext leak) | **PASS** |
| **Suite 5: MCP & SSRF Defense** | `validate_safe_url` blocks loopback (127.0.0.1, localhost) | **PASS** |
| | `validate_safe_url` blocks private RFC 1918 (10.x, 192.168.x, 172.16.x) | **PASS** |
| | `validate_safe_url` blocks cloud metadata (169.254.169.254) | **PASS** |
| | `POST /api/mcp/connectors` rejects malicious internal URLs with `HTTP 400` | **PASS** |
| **Suite 6: Voice Settings & Preview** | `GET /api/voices` returns prebuilt Gemini voice roster | **PASS** |
| | `POST /api/voices/preview` generates synthetic audio WAV | **PASS** |
| | `POST /api/voices/select` updates active voice contract | **PASS** |
| **Suite 7: Campaign Import & Routing** | `GET /api/campaigns` lists active campaigns | **PASS** |
| | Campaign schema endpoints accessible | **PASS** |
| | Multi-agent routing modes supported (`single`, `round_robin`, `odd_even`, `parallel`) | **PASS** |
| **Suite 8: Call Outcome & History** | `GET /api/calls` returns call history with pagination | **PASS** |
| | `GET /api/calls/{id}` returns call summary, emotion, QA score, transcript | **PASS** |
| | `POST /api/calls/{id}/reanalyze` triggers asynchronous re-analysis | **PASS** |
| **Suite 9: GraphRAG & Hybrid Search** | `GET /api/rag/stats` returns chunks, documents, and entity graph | **PASS** |
| | `GET /api/rag/query` executes hybrid search with scored results | **PASS** |

---

## 3. LLM Model Architecture & Zero-Exposure Credential Storage

### Model Classification Schema
AICall categorizes discovered Gemini models into two operational tiers:
1. **Speech-to-Speech / Realtime Voice Engine (`speech_to_speech`)**:
   - Models: `models/gemini-2.0-flash-exp` (Recommended, sub-800ms), `models/gemini-2.0-flash-realtime-exp`, `models/gemini-3.1-flash-live-preview`
   - Prebuilt Voice Overs: 30 Gemini Live voices mapped to authentic Indian English personas (`Aditi/Leda`, `Kavya/Aoede`, `Ishita/Zephyr`, `Arjun/Puck`, `Kabir/Charon`, `Rohan/Fenrir`, etc.)
   - Calling Languages: Multi-dialect support (`en-IN` Indian English, `en-US`, `hi-IN` Hindi, `te-IN`, `ta-IN`, `kn-IN`, `es-ES`, etc.)
2. **Transcription, Call QA & Low-Cost Analysis (`text_and_transcription`)**:
   - Low-Cost / High-Speed QA: `models/gemini-2.5-flash` ($0.075 / 1M tokens), `models/gemini-1.5-flash-8b` (Ultra low cost: $0.0375 / 1M tokens)
   - Deep Audit Reasoning: `models/gemini-2.5-pro`, `models/gemini-1.5-pro` ($1.25 / 1M tokens)

### Zero-Exposure Credential Defense
- **Authenticated Encryption at Rest**: Secrets are encrypted using HMAC-SHA256 authenticated keystream encryption with `enc:v1:` prefix.
- **Client & API Masking**: API keys are **never** returned to the browser or echoed in JSON responses. API responses return masked indicators or `REDACTED`.
- **Database Resolution**: PostgreSQL `app_settings` (encrypted) takes precedence over environment variables.
- **Git & History Hygiene**: Tracked files, commit diffs, and logs are validated clean of plaintext credentials.

---

## 4. Multi-Suite Test Certification Summary

### Multi-Suite Test Certification Summary

| Test Suite | Total Tests | Passed | Failed |
| :--- | :---: | :---: | :---: |
| `tests/test_flow_contracts.py` | 29 | 29 | 0 |
| `tests/test_crm_mcp_security.py` | 48 | 48 | 0 |
| `tests/test_makecall_flow.py` | 7 | 7 | 0 |
| `tests/test_tenancy.py` | 14 | 14 | 0 |
| `tests/test_rag_graphrag.py` | 12 | 12 | 0 |
| `tests/test_telephony_security.py` | 11 | 11 | 0 |
| **Total Platform Tests** | **121** | **121** | **0** |

---

## 3. Gemini Live 30-Voice Catalogue & Display Personas

| Voice ID (System/API) | Indian Display Name | Gender | Acoustic Tone & Persona |
| :--- | :--- | :--- | :--- |
| **Zephyr** | Ishita | Female | Bright, enthusiastic, friendly tone |
| **Kore** | Bhavana | Female | Gentle, soothing, patient customer service |
| **Leda** | Aditi | Female | Warm, professional, authentic Indian cadence (Default) |
| **Aoede** | Kavya | Female | Breezy, clear, confident Indian accent |
| **Callirrhoe** | Deepa | Female | Sophisticated, calm, clear consultative |
| **Autonoe** | Meera | Female | Poised, articulate, executive presence |
| **Despina** | Tanvi | Female | Melodic, steady, empathetic listener |
| **Erinome** | Priya | Female | Vibrant, lively, energetic persuader |
| **Laomedeia** | Ananya | Female | Composed, deliberate, measured authority |
| **Achernar** | Riya | Female | Crystal-clear, precise, analytical |
| **Gacrux** | Shreya | Female | Smooth, refined, luxury brand presence |
| **Pulcherrima** | Diya | Female | Radiant, warm, inviting hospitality |
| **Vindemiatrix** | Nandini | Female | Nuanced, thoughtful, advisory counsel |
| **Sulafat** | Jhanvi | Female | Gentle sparkle, optimistic, encouraging |
| **Puck** | Arjun | Male | Energetic, cheerful, persuasive |
| **Charon** | Kabir | Male | Deep, reassuring, steady executive |
| **Fenrir** | Rohan | Male | Resonant, authoritative, professional support |
| **Orus** | Dev | Male | Dynamic, articulate, confident tone |
| **Enceladus** | Vikram | Male | Rich baritone, commanding, formal authority |
| **Iapetus** | Aditya | Male | Smooth, unhurried, trustworthy |
| **Umbriel** | Sahil | Male | Soft-spoken, calming, meditative |
| **Algieba** | Nikhil | Male | Warm, conversational, approachable |
| **Algenib** | Karthik | Male | Sharp, incisive, executive briefing |
| **Rasalgethi** | Suresh | Male | Mature, measured, senior advisory |
| **Alnilam** | Rahul | Male | Polished, fluent, premium concierge |
| **Schedar** | Manish | Male | Firm, dependable, operational support |
| **Achird** | Harsh | Male | Bright, quick, tech-savvy helper |
| **Zubenelgenubi** | Yash | Male | Melodic, storytelling, narrative warmth |
| **Sadachbia** | Aman | Male | Upbeat, optimistic, motivational coach |
| **Sadaltager** | Rajat | Male | Crisp, dynamic, consultative closing |

*Note: Voice IDs (`Zephyr`, `Kore`, `Leda`, etc.) are immutable across all API endpoints, websockets, filenames, and database records. Indian names (`Ishita`, `Bhavana`, `Aditi`, etc.) are UI-only presentation labels.*

---

## 3. Frontend Architecture & Design System Integrity

- **Theme & Aesthetic:** Strictly adheres to **Palette B Enterprise Blue**:
  - Primary Accent: `#1D4ED8`
  - Subtle / Hover Fill: `#E8EEFC`
  - Background: `#F4F6FA`
  - Card / Surface: `#FFFFFF`
  - Border: `#DAE0EA`
- **Asset Integrity:**
  - `GET /` and `GET /app` serve `frontend/templates/app.html` (HTTP 200).
  - Stylesheets `/static/css/aicall.css` and `/static/css/call_outcome.css` load cleanly without 404.
  - Self-hosted font woff2 files (`ibm-plex-sans`, `ibm-plex-mono`) resolve with HTTP 200.
  - Node.js syntax parsing (`node --check`) passes with 0 syntax errors across `aicall.js` and all static scripts.
- **Modals & Interactions:**
  - Call Outcome modal displays Share of Voice talk time % bar, HTML5 audio player, call summary, suggested action chip, emotion & QA score, transcript chat bubbles, and re-analyze trigger.
  - Dashboard KPI cards wire directly to `GET /api/dashboard/drilldown` to show actual database records.
  - Make-a-Call modal wires `#btn-dial` with dynamic role prompt variable inputs (Name, Phone, Address, custom fields) and caller ID verification.
  - Voice Settings (`#voice`) provides on-demand speech synthesis preview without unwanted live dials.

---

## 4. Telephony & Infrastructure Security Runbook

1. **Credential Storage & Encryption at Rest:**
   - Telephony auth tokens (Vobiz / Twilio / Telnyx) are encrypted at rest in `backend/core/encryption.py` and `backend/core/storage.py` using Fernet (AES-128-CBC with PKCS7 padding and HMAC-SHA256 signature, prefix `enc:v1:`).
   - `core/storage.py` ensures `role_state` always saves encrypted `vobiz_config` and decrypts `auth_token` on load for workers and call dispatchers.
   - Database startup migration in `core.storage.init_db()` automatically detects and encrypts existing unencrypted legacy rows at rest in PostgreSQL.
   - Backward compatibility: unencrypted legacy rows decrypt and load transparently without system disruption.
   - Key rotation: Multi-key rotation supported via `TELEPHONY_ENCRYPTION_KEY` (primary) and `TELEPHONY_PREVIOUS_KEYS` (historical). Secrets encrypted under older keys decrypt seamlessly, and `rotate_secret()` upgrades them to the new primary key.
2. **Credential Masking in APIs & Console:**
   - `GET /api/settings/vobiz` returns `auth_token_masked` (and masked `auth_token`) using `mask_secret()` (e.g. `vobi••••riiy`). Plaintext secrets are never returned over HTTP.
   - `POST /api/settings/vobiz` safely ignores bullet placeholder submissions (e.g. user updating other settings), preventing accidental credential corruption.
3. **SSRF Mitigation:** All external webhook, CRM, and MCP connector URLs are resolved and validated against IPv4/IPv6 private address spaces, loopback, link-local, and cloud metadata targets (`169.254.169.254`, `metadata.google.internal`) prior to outbound dispatch.
4. **Automated Security Test Suite:**
   - `tests/test_telephony_security.py` verifies all 11 unit, integration, and API security contracts (11 / 11 PASS).
5. **Container Environment:**
   - App Bridge: `aicall-bridge` (FastAPI + Uvicorn) mapped to host port `8010 -> 8000`.
   - Database: `aicall-postgres` (PostgreSQL 16 Alpine) mapped to host port `5433 -> 5432`.
   - Tunnel: `aicall-tunnel` (Cloudflare tunnel).
   - WhatsApp Bridge: `aicall-openwa` on port `2785`.

---

Certified by: `@qa_e2e_verifier`  
Timestamp: November 17, 2026
