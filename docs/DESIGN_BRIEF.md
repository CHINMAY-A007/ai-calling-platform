# AICall — Design Brief v2

Status: **awaiting approval.** No code is written until this brief is signed off.
Authority: this document wins over `docs/SYSTEM_MAP.md` where they disagree, and SYSTEM_MAP is
updated to match.

Scope in one line: **new AICall UI on the same working engine, plus tenant sign up and sign in,
multiple campaigns, a Telephony section (connect a Vobiz account from the browser), an LLM and
Language section (Gemini key, multilingual mirroring), cloud recordings, correct dashboard data,
and a real mobile layout.**

The backend, call pipeline, prompt engine and RAG already work and pitch correctly. They are not
rewritten or retuned. Before and after the rebuild, the same stored test calls are replayed and
the agent responses are shown to be equivalent. The only runtime addition to the agent is the
language instruction block, and it sits behind a flag.

---

## 1. Current state of this repo (what Phase 2 starts from)

| Item | State today |
|---|---|
| Engine | FastAPI + Uvicorn, Postgres 16 (`aicall`), OpenWA, Vobiz bridge, Gemini Live. Working. |
| Containers | `aicall-bridge` (8010), `aicall-postgres` (5433), `aicall-openwa` (2785) |
| Auth | `AUTH_REQUIRED=false` open-access mode. Real signup/signin does not exist yet. |
| Telephony | Vobiz credentials **blanked** on purpose. No call can be placed or received. |
| LLM | `GEMINI_API_KEY` restored and live (probe passes). `DEEPSEEK_API_KEY` removed, Gemini only. |
| Data | Call records, leads, notifications **intentionally wiped** by request. 0 rows. |
| Agent sandboxes | `role_state` has 14 rows, `sales_1` to `sales_14`, with prompts, RAG and greetings intact. **This is the dataset to migrate into the first tenant.** |
| Branding | Old names remain in ~20 files. Full checklist in SYSTEM_MAP section 13. |
| Frontend | One 1724 line `console.html` plus 9 JS files. Five different button styles. |

---

## 2. Concept

**Concept.** A calm, dense operator console for running phone campaigns: every screen answers
"what is happening right now, and what should I do next" in under five seconds, in one visual
language, so muscle memory carries from screen to screen.

**Signature element (one only).** The **Call Rail**: a 3px vertical bar on the left edge of every
live call row, campaign lead row and notification row, whose colour and animation state encode
the call state machine. Grey idle, primary ringing, success answered, warning in progress,
danger failed. It is the only motion in the product and it always carries state, never ambience.
Everything else is still.

---

## 3. Tokens (Palette B, Enterprise Blue)

### Colour

| Token | Value | Use |
|---|---|---|
| `bg` | `#F4F6FA` | App background |
| `surface` | `#FFFFFF` | Cards, tables, popovers, modals, drawers |
| `border` | `#DAE0EA` | 1px card and table borders, input borders |
| `text` | `#0E1626` | Headings, body, table primary |
| `muted` | `#526074` | Secondary text, labels, empty copy |
| `primary` | `#1D4ED8` | Primary buttons, active nav, links, Call Rail ringing |
| `primary-hover` | `#1739A6` | Primary button hover |
| `primary-subtle` | `#E8EEFC` | Selected rows, active tab, subtle badge fills |
| `success` | `#15803D` | Completed, answered, Online badge, satisfied sentiment |
| `warning` | `#B45309` | Missed, in progress, callback due |
| `danger` | `#B42318` | Failed, dissatisfied, destructive actions |
| `info` | `#0E7490` | Informational badges, scheduled state |
| `chart-neutral` | `#8A94A0` | No answer, neutral sentiment, empty series |

Only these values. No gradients anywhere including chart fills, no glassmorphism, no glow, no
shadows on cards, no ad-hoc colours. Chart series draw only from the tokens above.

### Typography

| Style | Size / line height | Weight | Use |
|---|---|---|---|
| Page title | 24 / 32 | 600 | Every page header |
| Section title | 18 / 28 | 600 | Section headings |
| Card title | 15 / 24 | 600 | Card headers |
| Body | 14 / 22 | 400 | Paragraphs, table cells |
| Secondary | 13 / 20 | 400 | Helper text, table meta |
| Caption | 12 / 16 | 500 | Timestamps, table sub-labels, status detail |
| KPI value | 28 / 36 | 600 | Metric values, tabular numerals |
| Mono | 13 / 20 | 400 | Phone numbers, IDs, durations, transcripts |

- **IBM Plex Sans** for UI, **IBM Plex Mono** for mono. Self-hosted woff2 in `frontend/static/fonts`,
  no external font CDN, no Google Fonts request.
- Nothing below 12px. No 10 to 11px uppercase grey labels.
- Mono is reserved for phone numbers, IDs, durations and transcripts.
- Prose max line length **72 characters**, transcripts **80 characters**.
- Tabular numerals on all KPI values and numeric columns.

### Spacing, radius, border

- Spacing scale: **4, 8, 12, 16, 24, 32, 48** only.
- Cards: 1px `border`, **8px** radius, **20px** padding, no shadow.
- Buttons and inputs: **6px** radius, **36px** high desktop, **44px** mobile.
- Lucide icons only, 1.5px stroke. No emoji. No stock images or illustrations.

---

## 4. Grid and layout

One app shell on every page.

```
+--------------------------------------------------------------------------+
| TOP BAR 56px                                                               |
| [AICall] | [divider] | [Company name - muted]      [search][bell][admin]| 56
+--------------------------------------------------------------------------+
| SIDEBAR 248px | CONTENT                                                    |
|               | +------------------------------------------------------+ |
| Main          | | PAGE HEADER                                          | |
|  Dashboard    | | Title 24/32 + subtitle 14/22      [primary action] | |
|  Call History | +------------------------------------------------------+ |
|  Conversations| | 12-column grid, 24px gutters, max width 1440        | |
|  Live Monitor | |                                                      | |
|  Campaigns    | |                                                      | |
|  Make a Call  | |                                                      | |
|               | |                                                      | |
| Configuration | |                                                      | |
|  Prompts      | |                                                      | |
|  Knowledge    | |                                                      | |
|  Telephony    | |                                                      | |
|  LLM & Lang   | |                                                      | |
|               | |                                                      | |
| System        | |                                                      | |
|  Notifications| |                                                      | |
|               | |                                                      | |
| [status pill] | | footer: Powered by AICall                            | |
| [Log Out]     | |                                                      | |
+---------------+------------------------------------------------------+
```

- Content max width **1440px**, gutters **24px** desktop / **16px** mobile, 12 columns, 24px gap.
- Every page header: title, one line subtitle, one primary action on the right. No exceptions.

**Top bar.** Left: AICall wordmark, thin 1px divider, tenant company name in `muted`. Strapline
"AI Voice Agent" appears only under the company name. Document title `{Company} | AICall`. Right:
search, notifications bell with unread count, admin menu.

**Admin menu.** Dropdown with Profile, Company settings, Log out. **Log out must not destroy the
session.** Today it logs out on click, which is the bug. In a real session it ends the session and
returns to sign in. The menu never navigates away on open.

**Sidebar.** Grouped Main, Configuration, System, exactly as listed above. The agent status pill
sits in the same place on every page, directly above Log Out. Footer reads "Powered by AICall".
Below **1024px** the sidebar becomes an off-canvas **drawer** with a hamburger in the top bar.

**Status pill.** One health source, two surfaces. Voice backend, telephony account and Gemini key
all healthy means Online. Otherwise the pill shows the failing component and its reason, and the
dashboard header badge shows the same reason. This is the fix for Online in the sidebar and
Offline on the dashboard.

---

## 5. Components (11, built once, reused everywhere)

The current UI has five button styles. All are replaced by this one system.

| Component | Spec |
|---|---|
| **Button** | 6px radius, 36px high (44px mobile), 14/22 weight 600. Variants: primary (`primary` bg, white text), secondary (`surface` bg, 1px `border`), ghost (transparent, `muted`), danger (`danger` bg). One primary per view. Disabled: 40% opacity, `not-allowed` cursor, reason in tooltip. Never a pill, never a gradient. |
| **Input** | 6px radius, 36px high (44px mobile), 1px `border`, 14/22, placeholder `muted`. Focus 3px `primary-subtle` ring. Error 1px `danger` plus 12/16 message below. Types: text, phone (mono, E.164 validated), password, url, number, textarea. |
| **Select** | Same metrics, Lucide `chevron-down`, 8px radius, options on `surface` with 1px `border`, selected option on `primary-subtle`. |
| **Badge** | 22px high, 6px radius, 12/16 weight 500, padding 0 8px. Tones: success, warning, danger, info, neutral, primary. Never pill shaped, never uppercase, never below 12px. |
| **Table** | 1px `border`, 8px radius, no shadow. Header 12/16 weight 500 on `bg`. Body 14/22, 1px row separators, 48px row height, numbers right aligned with tabular numerals, sortable columns show a Lucide arrow and the sorted column is marked `primary`. Empty state replaces the body, never a blank area. Mobile: each row becomes a stacked card. |
| **Modal** | Overlay `rgba(14,22,38,0.4)`, panel `surface`, 8px radius, 20px padding, footer actions right aligned, desktop max width 640px. Mobile: full screen sheet with sticky header and close button. Escape closes, focus trapped, focus returns to trigger. |
| **Drawer** | Off-canvas panel, 320px wide (100% on mobile), `surface`, 1px `border` on the trailing edge, 20px padding, 8px radius on the visible edge, no shadow. Used for sidebar below 1024px and for filter panels. |
| **Tab** | Horizontal, 1px bottom border, active `primary` 2px underline, inactive `muted`, content scrolls independently, count shown after the label in 12/16 `muted`. |
| **Toast** | Bottom right desktop, top mobile. `surface`, 1px `border`, 8px radius, 14/22, 4px left border in the tone colour. Auto dismiss 6s, dismiss button always present, errors stay until dismissed. |
| **Empty state** | Real empty copy, no lorem, no fake numbers. Lucide icon 24px in `muted`, title 15/24, body 14/22 `muted`, one primary action maximum. |
| **Chart card** | `surface`, 1px `border`, 8px radius, 20px padding, no shadow. Header row: card title 15/24 left, controls right, legend or "updated" caption 12/16 `muted` below. Chart body: real axes, integer ticks, value labels, no gradient fills, zero days shown as zero, and the empty state component when there is no data. Fixed height per chart type so the grid never jumps. |

---

## 6. Page by page

### 6.1 Dashboard (rebuild)
**Purpose.** "How are my calls doing right now" in five seconds, then "what needs my attention".

**Removed.** Navy welcome banner, quick action buttons (View Call History, Live Monitor, Manage
Prompts), Check Alerts tile, AI Status card, AI success rate card, and every duplicated number.

**Header.** Company name, subtitle "AI Voice Agent overview", date range (Today, 7 days, 30 days),
agent status badge from the shared health source with the reason when not Online.

**Row 1, live.** Active Calls, In Queue, Answered, Callbacks.
**Row 2, performance.** Total Calls, Today's Calls, Bookings, Interested Leads, Average Call
Duration, Satisfaction, Success Rate.

**Formulas (to be approved).** Every tile shows its formula in a tooltip.

| Metric | Formula |
|---|---|
| Active Calls | Rows in `manual_calls` and `incoming_calls` currently in `dialing`, `ringing` or `answered` |
| In Queue | Leads in `pending` plus scheduled callbacks in `scheduled` due within the next hour |
| Answered | Calls in range with status `answered` |
| Callbacks | Rows in `scheduled_callbacks` with status `scheduled` |
| Total Calls | Every lead uploaded in range plus every manual call in range, counted once, manual calls living under the Manual campaign |
| Today's Calls | Calls whose start time falls on today in the tenant timezone |
| Bookings | Calls whose analysis disposition is `demo_booked` |
| Interested Leads | Leads whose analysis disposition is `interested`, `pricing_inquiry` or `callback_requested` |
| Average Call Duration | Total duration of **answered** calls divided by the number of answered calls, in seconds |
| Satisfaction | Share of **analysed** calls whose sentiment is `Satisfied` |
| Success Rate | **Positive outcomes only**, divided by **answered** calls, as a percentage with one decimal |

**Success Rate, defined (approved).** Only a positive outcome counts. A call is a **positive
outcome** when its analysis disposition is one of `demo_booked`, `interested` or
`pricing_inquiry`, that is, a booking or a clear commercial interest. `inquiry`, `other`,
`not_interested` and `callback_requested` are not positive outcomes for this metric.
**Success Rate = positive outcome calls divided by answered calls.** Missed, No answer, Busy and
Failed calls are excluded from both sides of the ratio, so an unreachable number never inflates or
deflates the rate. The tooltip shows the numerator, the denominator and the outcome set, so the
number is never a black box.

**Charts.** Real axes, integer ticks, value labels, tenant timezone dates, zero days shown as zero,
no gradient fills, empty state when there is no data.

| Chart | Type | Rules |
|---|---|---|
| Call Timeline | Columns | 7 and 30 day toggle, labels like "Mon 19 Oct" |
| Call Outcomes | One donut | Centre total, legend with count and percent. Completed = success, Missed = warning, Failed = danger, No answer = chart-neutral |
| Sentiment | One donut | Satisfied = success, Neutral = chart-neutral, Dissatisfied = danger |
| Hourly Distribution | Flat bars | Bars by hour in the tenant timezone |

**Below.** Recent Activity: name, outcome, status badge, date and time, no stray separators,
Completed in green. Callback Queue: real queued callbacks with due time and a Call action.

### 6.2 Call History
**Purpose.** Find a call, read it, judge it.
Filter bar (campaign, outcome, sentiment, date range), call table, call detail in a modal on
desktop and a full screen sheet on mobile. Content and behaviour unchanged, restyled only.

### 6.3 Conversations
**Purpose.** Read the actual conversation, not only the summary.
Transcript as chat bubbles, Agent left, Caller right, per-turn timestamp, **detected language**
per turn, no wrapping quote characters. Summary, outcome and sentiment pinned at the top.
Search plus filters for outcome, sentiment, campaign, language and date. Clicking a turn seeks the
audio to that moment. **One audio player at a time** across the whole page, enforced in one place.

### 6.4 Live Monitoring
**Purpose.** Watch active calls.
Active call list with the Call Rail, selected call detail with live transcript, live duration,
Hang up action. Behaviour preserved, restyled only.

### 6.5 Campaigns
**Purpose.** Build, run and judge a campaign.
**Current layout and controls stay as they are.** Added on top:
- **Create Campaign** button in the page header.
- **Campaign switcher** in the page header, showing the active campaign.
Each campaign is an isolated workspace inside the tenant: own leads and column schema, prompt set,
language settings, numbers, calling window and stats. Switching campaigns re-scopes every panel on
the page to that workspace.

### 6.6 Make a Call
**Purpose.** Place a one-off outbound call and watch it.
Target number (mono input, E.164 validated), campaign selector (defaults to the Manual
campaign), caller ID selector, agent selector, Call button, live call panel. **Fields render from
the selected campaign's column schema**, so the current hard coded vehicle fields and the "HR
list only" upload hint are removed. Salutation is optional and defaults to none, never "Mr.".

### 6.7 Prompts
**Purpose.** Author and publish agent behaviour.
Tabs kept: System, Greeting, Fallback, Escalation, Closing, Compliance, Variables, History.
Editor at least **60vh** and user resizable, with live character count and token count.
**One Save draft and one Publish in the header.** The duplicate bottom buttons are removed.
Each tab shows Draft or Published state and warns on unsaved changes before leaving. The version
number increments **on publish only**. History shows diffs against any prior version with Restore.
Prompt sets are assigned per campaign. Starter templates per vertical (real estate, vehicle
renewal, blank) so no tenant inherits another business's prompt.

**Language rules (auto)**: the runtime language instruction block from §8.5 is shown here
**read-only**, under a clearly separated heading, so operators can see it but not edit it.

### 6.8 Knowledge Base
**Purpose.** Control what the agent knows.
Restyle only, same behaviour: document list with status, upload, reindex, query preview, empty
state.

### 6.9 Telephony (new, under Configuration)
**Purpose.** Connect the phone system, manage caller IDs.
Provider cards on a small provider interface: `connect`, `list_numbers`, `place_call`,
`enable_recording`, `get_recording`, `parse_webhook`. **Vobiz ships now** (Auth ID, Auth Token).
Other providers are shown only if they are really built, so the page shows one working card, not
a roadmap.

Flow: choose provider, enter credentials, **Test and connect**, show status. **On connect, enable
recording at the provider automatically.** Then the account's phone numbers are fetched from the
provider and listed, each with **Add**, which becomes **Added** with **Remove**. Added numbers
appear as caller IDs in Campaigns and calls go out from them. Parallel agent count is derived from
the number of selected lines, so "Parallel (2 Agents)" and "Both Numbers" only appear when two or
more lines are added.

Credentials are **encrypted at rest**, shown **masked (last 4 only)**, **never returned to the
browser**, with **Rotate** and **Disconnect**.

**Cloud recordings.** Audio is never stored in our database. We keep only the provider recording
id, the URL and metadata, and play audio through an **authenticated backend proxy**. Only one
audio player plays at a time.

### 6.10 LLM and Language (new, under Configuration)
**Purpose.** Choose the model and the language the agent speaks.
**Gemini only.** One service module, no model adapters, no self hosting.

- **Gemini API key** field with **Test key**, encrypted and masked (last 4 only).
- **Model dropdown populated from the API**, not a hard coded list.
- **Language mode per tenant with a per campaign override.** Two modes:
  1. **Mirror the caller** (default). The agent replies in the language the caller is using and
     switches when the caller switches, including mid-sentence and code-mixed speech, without
     asking the caller to repeat.
  2. **Fixed language.** The agent always uses the chosen language.
- **Allowed languages**: multi select, limited to the languages the configured Gemini model
  actually supports. Mirroring and speech detection only choose among the allowed set, so
  background noise or an unclear word is never labelled as an unrelated language. The current
  build once transcribed an English or Indian-language caller as Spanish, and the allowed set is
  the structural fix.
- **Opening language per campaign** for the greeting, or taken from a language column in the lead
  file when one is present.
- **Language handling is a runtime addition**: one instruction block, behind a flag, shown
  read-only on the Prompts page as "Language rules (auto)". It must not change the pitch from the
  prompt and RAG.
- **Detected language is stored per transcript turn** and shown in Conversations.
- **Voice preview** and a **Test call** button.
- No language is claimed as supported until it passes a test on real recordings. We report
  **pass or fail per language**.

### 6.11 Notifications
**Purpose.** Catch up on what happened.
Grouped by Today, Yesterday, then by date, each item showing date and time. Tabs: All, Calls,
Campaigns, System. Mark all read. The bell badge and the page read from **one unread count**.
Every item has a title and a detail line. Repeated events are deduplicated. **Prompt save events
go to an audit log, not the notification feed.**

### 6.12 Company settings
**Purpose.** The tenant's own configuration.
Company name (drives the top bar and the dashboard heading), default timezone, default language,
account management. No tenant name is hard coded anywhere in the codebase.

### 6.13 Legal pages
Privacy Policy and Terms and Conditions, both linked at sign up behind a **required agree
checkbox**.

---

## 7. Auth and tenancy

**Extend the existing auth switch** rather than replacing it. `AUTH_REQUIRED` keeps working:
- `true` (target default for production): real sign up, sign in, forgot password, JWT required.
- `false`: the current open-access mode, kept for local demos and for the Phase 2 migration.

**Sign up** takes name, work email, password, company name, and a required checkbox for Terms and
Privacy. **Sign in** and **forgot password** exist. Company name is stored on the tenant and
shown in the top bar and the dashboard heading.

**Isolation.** `tenant_id` on every table. Every query scoped in middleware, never in scattered
hand written SQL. The JWT carries `tenant_id`. Leads, campaigns, prompts, knowledge base, numbers,
keys, recording metadata and notifications are all tenant scoped. **Logical isolation, not a
container per tenant.**

**Automated tests** prove tenant A cannot read or write tenant B data, including recordings
metadata and provider keys.

**Migration.** The existing 14 `role_state` sandboxes (prompts, RAG, greetings) plus any
remaining rows are migrated into the **first tenant** without loss. The migration runs once,
is idempotent, and is verified by row counts and prompt lengths before and after.

**Campaigns** are isolated workspaces inside a tenant: own leads and column schema, prompt set,
language settings, numbers, calling window and stats.

---

## 8. Data bugs to trace and fix

Every one of these is **traced to its cause first**. The pipeline is not rewritten.

| # | Symptom | Root cause to find | Target behaviour |
|---|---|---|---|
| 1 | Sidebar says Online, dashboard says Offline | Two independent health checks | One health source, two surfaces |
| 2 | Average duration shows 9s for minute-long calls | Answered calls excluded or divided by wrong set, or seconds parsed as minutes | Total answered duration / answered calls |
| 3 | Hourly chart peaks 9 to 10 AM for calls made at 15:00 | Timestamps stored in local time, or rendered without conversion | Store UTC, render in tenant timezone (default Asia/Kolkata) |
| 4 | `callback_requested` never reaches the Callback Queue | Transition not writing the event row, or the queue reading a different source | One event row per transition, queue reads events |
| 5 | Campaign progress shows 0 leads while calls happened | Manual calls stored outside the campaign namespace | Manual calls stored under a Manual campaign |
| 6 | Upload, dial, webhook, status, dashboard and history disagree | Multiple sources of truth for status | One status machine, one event row per transition, all readers read events |
| 7 | Notification badge counts 10, 21, 19 | Three different count queries | One unread count source |
| 8 | "Parallel (2 Agents)" and "Both Numbers" with one line | Count hard coded or read from the wrong field | Derived from the number of selected lines |
| 9 | "HR list only" hint and hard coded vehicle fields | Fields hard coded in the frontend | Fields and hints come from the campaign column schema (Variables tab) |

### 8.1 One status machine

```
pending -> dialing -> ringing -> answered -> completed
                                     |            |
                                     |            +-> no_answer
                                     |            +-> busy
                                     |            +-> failed
                                     +-> busy
completed -> callback_requested
any -> do_not_call
```

- Driven by provider webhooks: **signature verified, idempotent**.
- A **reconciliation job** sweeps calls stuck in `dialing`.
- **One event row per transition.** Dashboard, campaign progress bar, call history and
  notifications all read from those rows, so the four can never disagree.
- Retries have a max attempt count and exponential backoff.
- `callback_requested` leads enter the Callback Queue automatically.
- Manual calls are stored under the Manual campaign so totals match.
- All timestamps stored in **UTC**, rendered in the **tenant timezone** (default Asia/Kolkata).
- Average duration = total duration of answered calls / answered calls.
- Per campaign calling window and Do Not Disturb handling. Current TRAI rules are checked before
  launch.
- Lead columns are defined per campaign (Variables tab). Upload maps columns to them, Make a Call
  renders from the same schema. Salutation optional, defaults to none, never "Mr.".

### 8.2 Diagnosis method

Each bug gets a written trace before a fix: the entry point, the call chain, the table or in-memory
store where the value diverges, the fix, and a test that fails before and passes after. The
dashboard acceptance test is: **dashboard numbers match call history for the same range, and the
hourly chart matches real call times.**

---

## 9. Ship order

Build the new frontend **alongside** the old one against the same API, so the working console
keeps working the whole time.

1. Quick-rebrand the old shell so no old name is visible while both exist.
2. Build the new frontend on a separate path (not `/console` yet).
3. Cut over at the end, then remove the old shell.

Old names must not be visible to a user at any point, even during the overlap.

---

## 10. Rebrand checklist

Every trace of AICall, AICall, AICall and Demo Motors goes, across UI text, page titles,
footer, strapline, emails, error messages, favicons, images, fonts, code strings, comments, docs,
container and compose names, env keys, seed data, default tenant names and sample prompts that
name another business. The file list is SYSTEM_MAP section 13 and is the working checklist.

- Wordmark: the text "AICall", spelled S-P-O-R-V-I.
- Favicon: a simple generated favicon. No stock images or illustrations.
- Container and compose names move from `aicall-*` to a AICall-only scheme, no third-party name.
- Env keys renamed, with the old keys still read for one release so no deployment breaks silently.
- **Before each phase ends, a repo wide case insensitive search for the old names must show zero
  results.** The search list and the command are recorded in the phase report.

---

## 11. Mobile

Tested at **360, 390, 768, 1024 and 1440**.

- Drawer navigation below 1024, hamburger in the top bar.
- Top bar shows the logo and a truncated company name.
- KPIs 2 columns.
- Tables become stacked cards.
- Modals become full screen sheets.
- Charts resize with no horizontal scroll.
- Touch targets 44px.
- No horizontal page scroll anywhere.

---

## 12. Phases and acceptance

| Phase | Content | Accept |
|---|---|---|
| 1 | This brief, approved | Your sign-off |
| 2 | Rebrand, tokens, shell, auth, tenancy, data migration | Zero old names in repo search, cross-tenant tests pass |
| 3 | Data bug fixes and dashboard with charts | Dashboard numbers match call history for the same range, hourly chart matches real call times |
| 4 | Telephony, LLM and Language, multi-campaign | Connect Vobiz from the browser, add a number, place a call from it, recording plays from the provider, mirroring test calls pass |
| 5 | Prompts, Knowledge Base, Conversations, Notifications | Replayed test calls show equivalent agent pitch to before |
| 6 | Mobile pass and launch checklist | Custom domain aicall.ai, favicon, no builder badge, Privacy Policy page, Terms and Conditions page |

**Phase 5 also carries the replay proof.** The same stored test calls are replayed before and
after the rebuild and the agent responses are shown to be equivalent, so the pitch is provably
unchanged.

**Delivery after each phase:** change list, screenshots at 1440px and 390px, test results, open
issues. Then I stop and wait for your go before the next phase.

---

## 13. Launch checklist

- Custom domain aicall.ai
- Favicon
- No "Made with AI" or builder badge anywhere
- Privacy Policy page
- Terms and Conditions page
- Both linked at sign up behind a required agree checkbox

---

## 14. Decision log

### Locked
1. **Success Rate counts positive outcomes only.** A positive outcome is a `demo_booked`,
   `interested` or `pricing_inquiry` disposition. Success Rate = positive outcome calls divided by
   answered calls. Full definition and tooltip wording in §6.1.
2. **Vobiz credentials and the first tenant identity will be supplied later.** Neither blocks
   Phase 2, and neither is guessed or hard coded.

### Defaults I will apply unless you say otherwise
3. **First tenant.** Sign up creates the tenant, so the migration needs no invented identity. The
   one-off migration attaches the existing 14 `role_state` sandboxes to the **first tenant that
   gets created**, and the migration also accepts an explicit target so it can be re-run against
   the tenant you name later. Until you provide the company name and owner email, the first
   tenant displays the name captured at sign up. No placeholder tenant name is seeded.
4. **Gemini key location.** The existing `GEMINI_API_KEY` env key keeps working exactly as it
   does now. The new LLM section stores its key **encrypted in the database** and masked in the
   UI, and at runtime the database value wins when present, the env key is the fallback. No
   break, no forced migration, one source of truth per configuration item.
5. **Frontend cutover path.** During the overlap the new frontend is served at `/app`, the old
   console moves to `/legacy`, and the old shell is quick-rebranded so no old name is visible at
   either path. At Phase 6 cutover, `/app` becomes `/console` and `/legacy` is removed.
6. **Vobiz Phase 4 acceptance.** Built to the full spec: connect from the browser, list numbers,
   Add and Remove, place a call from an added line, recording plays through the authenticated
   proxy. The credentials and the single number safe to test are supplied by you when Phase 4
   starts, and until then the section is built and verified against a fake provider, so no live
   call is ever made by the build. The acceptance line "place a call from it" needs the real
   credentials and your chosen number to close.

### Also scheduled, not blocking
The default allowed-language set for mirroring: English, Hindi, Gujarati, Marathi, Tamil, Telugu,
Kannada, Bengali, Punjabi, Malayalam, Urdu, Arabic, Spanish and French, filtered at runtime to
what the configured Gemini model reports as supported, then narrowed by your real recording tests.
Correct the list if you want something different.
