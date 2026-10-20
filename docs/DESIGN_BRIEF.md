# AICall — Design Brief

Status: **awaiting approval.** No code is written until this brief is signed off.

Context that shapes everything below: this is **our own product**. The existing AICall/AICall
codebase in this repo is a **decision reference** (what a real AI voice console must do), not
something we ship. Per the standing constraint, **AICall must not depend on any third-party
server or hosted API.** No Gemini, no Vobiz, no WhatsApp Cloud API, no OpenWA, no DeepSeek, no
hosted SMTP, no hosted vector DB, no cloud TTS/STT. Everything runs on infrastructure we control.

---

## 1. Product definition

**AICall** is a self-hosted, multi-tenant AI voice agent platform. A company signs up, connects
its own telephony and model stack, uploads leads into a campaign, and runs AI agents that place
outbound calls with live monitoring, transcripts, recordings and analytics, all on our own
servers.

Two decisions follow from self-hosting, and they are the backbone of this brief:

1. **Every external capability becomes an adapter.** LLM, speech-to-text, text-to-speech,
   telephony, messaging, email and object storage each sit behind a provider interface with a
   self-hosted default implementation. The UI never names a vendor. Swapping a provider is a
   config change, not a code change.
2. **The product is the console, not the model.** The model is a component. The value is the
   campaign pipeline, the operator control surface, and the audit trail.

---

## 2. Concept

**Concept.** A calm, dense operator console for running phone campaigns: every screen answers
"what is happening right now, and what should I do next" in under five seconds, with a single
visual language so muscle memory carries from screen to screen.

**Signature element.** The **Call Pulse strip**: a persistent 3px vertical bar on the left edge
of every live call row, campaign row and notification row, whose colour and animation state
encode the call state machine at a glance (grey idle, primary ringing, success answered,
warning in progress, danger failed). One element, one meaning, everywhere. It is the only place
in the product where motion is allowed, and it is decorative-free: it carries state, never
ambience.

---

## 3. Design tokens (Palette A, pending your switch to B or C)

### Colour

| Token | Value | Use |
|---|---|---|
| `bg` | `#F6F8F9` | App background |
| `surface` | `#FFFFFF` | Cards, tables, popovers, modals |
| `border` | `#DDE3E7` | 1px card and table borders, input borders |
| `text` | `#12181D` | Headings, body, table primary |
| `muted` | `#55616B` | Secondary text, labels, empty copy |
| `primary` | `#0F766E` | Primary buttons, active nav, links, call pulse (ringing) |
| `primary-hover` | `#0B5E58` | Primary button hover |
| `primary-subtle` | `#E6F2F1` | Selected rows, active tab, subtle badge fills |
| `success` | `#15803D` | Completed, answered, Online badge, satisfied sentiment |
| `warning` | `#B45309` | Missed, in progress, callback due |
| `danger` | `#B91C1C` | Failed, dissatisfied, destructive actions |
| `info` | `#1D4ED8` | Informational badges, scheduled state |
| `chart-neutral` | `#8A94A0` | No answer, neutral sentiment, empty series |

Rules: no gradients anywhere including chart fills, no glassmorphism, no glow, no shadows on
cards, no ad-hoc colours. Chart series draw only from the tokens above.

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

- Fonts: **Inter** (UI) and **JetBrains Mono** (mono). Self-hosted as woff2, no external font CDN.
- Nothing below 12px. No 10 to 11px uppercase grey labels, ever.
- Mono is reserved for phone numbers, IDs, durations and transcripts, nothing else.
- Prose max line length **72 characters**. Transcript max line length **80 characters**.
- Tabular numerals on all KPI values and any column of numbers.

### Spacing, radius, borders

- Spacing scale: **4, 8, 12, 16, 24, 32, 48** only.
- Cards: 1px `border`, **8px** radius, **20px** padding, no shadow.
- Buttons and inputs: **6px** radius, **36px** high on desktop, **44px** on mobile.
- Icon stroke 1.5px, Lucide icons only, no emoji anywhere in the product.

---

## 4. Grid and layout

One app shell on every page.

```
+--------------------------------------------------------------------------+
| TOP BAR 56px                                                               |
| [AICall logo] | [divider] | [Company name - muted]   [search][bell][admin]| 56
+--------------------------------------------------------------------------+
| SIDEBAR 248px | CONTENT                                                    |
|               | +------------------------------------------------------+ |
| Main          | | PAGE HEADER                                          | |
|  Dashboard    | | Title 24/32  + subtitle 14/22      [primary action] | |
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
| [status pill] | |                                                      | |
| [Log Out]     | |  footer: Powered by AICall                            | |
+---------------+------------------------------------------------------+
```

- Content max width **1440px**, gutters **24px** desktop / **16px** mobile.
- 12-column grid, 24px column gap.
- Every page uses the identical page header: title, one line subtitle, one primary action on the
  right. No page invents its own header layout.

### Shell anatomy

**Top bar.** Left: AICall logo, thin 1px divider, then the tenant company name in `muted`. The
strapline "AI Voice Agent" appears only under the company name, never as a second brand. Document
title is `{Company} | AICall`. Right: search, notifications bell with unread count, admin menu.

**Admin menu.** Dropdown with Profile, Company settings, Log out. **Log out must not destroy the
session in open-access mode.** In open-access mode the item is hidden and the menu shows only
Profile and Company settings, because there is no session to end. This is the fix for the current
behaviour where clicking Log out immediately drops the operator out of the console.

**Sidebar.** Grouped exactly as Main, Configuration, System. The AI agent status pill sits in the
same place on every page, directly above Log Out. Footer reads "Powered by AICall".

**Status pill.** One shared health source. Voice backend, telephony and model key are all healthy
means Online. Any one down means the pill shows the failing component and its reason on hover,
and the dashboard header badge shows the same reason. One source, two surfaces.

---

## 5. Component inventory

Nine components, built once, reused everywhere. No page-local variants.

| Component | Spec |
|---|---|
| **Button** | 6px radius, 36px height (44px mobile), 14/22, weight 600. Variants: primary (bg `primary`, text white), secondary (surface bg, 1px `border`), ghost (transparent, `muted` text), danger (`danger` bg). One primary per view. Disabled is visibly disabled: 40% opacity, `not-allowed` cursor, and the reason in the tooltip. Never a pill. |
| **Input** | 6px radius, 36px height (44px mobile), 1px `border`, 14/22, placeholder in `muted`. Focus: 3px `primary-subtle` ring. Error: 1px `danger` border plus 12/16 message below. Types: text, phone (mono, live E.164 format), password, select, textarea. |
| **Select** | Same metrics as Input, custom chevron (Lucide `chevron-down`), 1px `border`, 8px radius, options list on `surface` with 1px `border`, selected option highlighted with `primary-subtle`. |
| **Badge** | Height 22px, 6px radius, 12/16 weight 500, padding 0 8px. Tones: success, warning, danger, info, neutral, primary. Never a pill shape, never uppercase, never below 12px. |
| **Table** | 1px `border`, 8px radius, no shadow. Header row: `muted` 12/16 weight 500, `bg` fill. Body rows 14/22, 1px row separators in `border`. Row height 48px. Numbers right-aligned, tabular. Empty state replaces the body, never a blank area. Sortable columns show a Lucide arrow, sorted state marked with `primary`. On mobile each row becomes a stacked card. |
| **Modal** | Overlay `rgba(18,24,29,0.4)`, panel `surface`, 8px radius, 20px padding, 24px title area, footer actions right aligned. Desktop max width 640px. Mobile becomes a full-screen sheet with a sticky header and a close button. Escape closes, focus is trapped, focus returns to the trigger. |
| **Tab** | Horizontal, 1px bottom border, active tab `primary` 2px underline, inactive `muted`. Content scrolls independently. Tab count shown in 12/16 `muted` after the label. |
| **Toast** | Bottom right on desktop, top on mobile. `surface`, 1px `border`, 8px radius, 14/22, 4px left border in the tone colour. Types: success, warning, danger, info. Auto-dismiss 6s, dismiss button always present. Errors stay until dismissed. |
| **Empty state** | Real empty copy, never lorem, never a fake number. One primary action, maximum. Icon in `muted` at 24px, title 15/24, body 14/22 `muted`, action below. |

---

## 6. Page by page

Every page states its purpose, its sections, and where each piece of data comes from.

### 6.1 Dashboard
**Purpose.** Answer "how are my calls doing right now" in under five seconds, then "what needs
my attention".

**Removals.** Navy welcome banner, quick action buttons, Check Alerts tile, AI Status card, AI
success rate card, and every duplicated number that appears in more than one place.

**Header.** Company name (from the tenant). Subtitle "AI Voice Agent overview". Date range
control: Today, 7 days, 30 days. Agent status badge from the shared health source, showing the
reason when not Online.

**Row 1, live.** Active Calls, In Queue, Answered, Callbacks.
**Row 2, performance.** Total Calls, Today's Calls, Bookings, Interested Leads, Average Call
Duration, Satisfaction, Success Rate.

**Metric formulas (shown in a tooltip on every tile).**

| Metric | Formula |
|---|---|
| Active Calls | Rows in `manual_calls` and `incoming_calls` with status in `dialing`, `ringing`, `answered` right now |
| In Queue | Leads with status `pending` plus scheduled callbacks with status `scheduled` due within the next hour |
| Answered | Calls in the range with status `answered` |
| Callbacks | Rows in `scheduled_callbacks` with status `scheduled` |
| Total Calls | Every lead uploaded in the range plus every manual call in the range, counted once (manual calls live under the Manual campaign) |
| Today's Calls | Calls whose start time falls on today in the tenant timezone |
| Bookings | Calls whose analysis disposition is `demo_booked` |
| Interested Leads | Leads whose analysis disposition is in `interested`, `pricing_inquiry`, `callback_requested` |
| Average Call Duration | Total duration of **answered** calls divided by the number of answered calls, in seconds |
| Satisfaction | Share of analysed calls whose sentiment is `Satisfied` |
| Success Rate | Completed calls divided by total dialled attempts, where Completed counts as success and Missed, Failed, No answer and Busy do not |

**Charts.** All charts get real axes, integer ticks, value labels, tenant-timezone dates, zero days
shown as zero, and a proper empty state.

| Chart | Type | Rules |
|---|---|---|
| Call Timeline | Column chart | 7 day and 30 day toggle, x labels like "Mon 19 Oct" |
| Call Outcomes | One donut | Centre shows the total, legend lists each outcome with count and percent. Completed = success, Missed = warning, Failed = danger, No answer = chart-neutral |
| Sentiment | One donut | Satisfied = success, Neutral = chart-neutral, Dissatisfied = danger |
| Hourly Distribution | Flat bar chart | Bars by hour in the tenant timezone |

**Below the charts.** Recent Activity: name, outcome, status badge, date and time, no stray
separators, Completed renders green. Callback Queue: real queued callbacks with their due time and
a Call action.

### 6.2 Call History
**Purpose.** Find a call, read it, judge it.
Sections: filter bar (campaign, outcome, sentiment, date range), call table, call detail.
The detail opens in a modal on desktop and a full-screen sheet on mobile, and shows the summary,
outcome and sentiment at the top, the transcript as chat bubbles, and a single audio player that
seeks to the selected turn.

### 6.3 Conversations
**Purpose.** Read the actual conversation, not just the summary.
Transcript as chat bubbles, Agent on the left, Caller on the right, per-turn timestamps, no
wrapping quote characters. Summary, outcome and sentiment pinned at the top. Search box plus
filters for outcome, sentiment, campaign and date. Clicking a turn seeks the audio to that moment.
Only one audio player may play at a time across the whole page, enforced in one place.

### 6.4 Live Monitoring
**Purpose.** Watch active calls in real time.
Sections: active call list (Call Pulse strip shows the state), selected call detail with live
transcript, live duration, and a Hang up action. Behaviour is preserved, only restyled.

### 6.5 Campaigns
**Purpose.** Build, run and judge a campaign.
Existing layout and controls stay as they are. Added on top: a **Create Campaign** button and a
**campaign switcher** in the page header. Each campaign is an isolated workspace inside the
tenant with its own leads and column schema, prompt set, language, numbers, schedule and stats.

### 6.6 Make a Call
**Purpose.** Place a one-off outbound call and watch it.
Sections: target number (mono input, E.164 validated), campaign selector (defaults to the Manual
campaign), caller ID selector, agent selector, a Call button, and the live call panel. The form
renders from the selected campaign's lead schema, so no field is hard coded.

### 6.7 Prompts
**Purpose.** Author and publish the agent's behaviour.
Tabs: System, Greeting, Fallback, Escalation, Closing, Compliance, Variables, History.
Editor is at least 60vh tall and user-resizable, with a live character count and a token count.
The header holds **one Save draft and one Publish**. The duplicate bottom buttons are removed.
Each tab shows its state, Draft or Published, and warns on unsaved changes before leaving.
The version number increases on publish only. History shows diffs against any prior version and
offers Restore. Prompt sets are assigned per campaign. Starter templates ship per vertical
(real estate, vehicle renewal, blank) so no tenant inherits another business's prompt.

### 6.8 Knowledge Base
**Purpose.** Control what the agent knows.
Sections: role-linked source editor, upload, reindex, query preview. RAG query results are scoped
to the selected role, and the page states that scope in the UI.

### 6.9 Telephony (new, under Configuration)
**Purpose.** Connect the phone system and manage caller IDs.
Provider cards. Our self-hosted SIP provider is listed first. The provider adapter interface
defines: `connect`, `list_numbers`, `place_call`, `enable_recording`, `get_recording`,
`parse_webhook`. The same interface admits Plivo, Twilio, Exotel, Telnyx or a custom SIP trunk
later, but the shipped default is our own.

Flow: choose provider, enter credentials, **Test and connect**, show status. On success the
system automatically enables recording at the provider. The account's phone numbers are then
fetched from the provider and listed, each with an **Add** button that becomes **Added**, plus
**Remove**. Added numbers appear as caller IDs in Campaigns and calls go out from them.
Parallel agent count is derived from the number of selected lines. The "Both Numbers" and
parallel-mode wording appears only when two or more lines are added.

Credentials are encrypted at rest, shown masked with the last four characters only, never sent
back to the browser, and offer **Rotate** and **Disconnect**.

Audio is never stored in our database. We keep only the provider recording id, the URL and
metadata, and play audio through an authenticated backend proxy.

### 6.10 LLM and Language (new, under Configuration)
**Purpose.** Choose the model and the language the agent speaks.
Model key field with **Test key**, encrypted and masked. Model dropdown populated from the
provider's model list API. Default language per tenant with a per-campaign override, listing
only the languages the selected model supports.

The selected language sets four things at once: the STT language hint, the voice, the greeting
text, and an instruction to speak only that language. The STT hint is locked so a Hindi caller
is never transcribed as Spanish. A voice preview control and a test call button sit at the
bottom.

### 6.11 Notifications
**Purpose.** Catch up on what happened.
Items are grouped by Today, Yesterday, then by date, each showing date and time. Tabs: All,
Calls, Campaigns, System. Mark all read. The bell badge and the page read from one unread count.
Every item has a title and a detail line. Repeated events are deduplicated. Prompt save events go
to an audit log, not the notification feed.

### 6.12 Company settings
**Purpose.** The tenant's own configuration.
Company name (which drives the top bar and the dashboard heading), default timezone, default
language, and account management. No tenant name is hard coded anywhere in the codebase.

---

## 7. Auth and tenancy

**Sign up** takes name, work email, password and company name. **Sign in** and **forgot
password** exist. Company name is stored on the tenant and shown in the top bar and the
dashboard heading.

**Isolation.** Every table carries `tenant_id`. Every query is scoped in middleware, never in
hand-written SQL scattered across handlers. The JWT carries `tenant_id`. Recordings, leads,
prompts, campaigns, numbers and keys are all tenant scoped. Automated tests prove tenant A
cannot read or write tenant B data. Logical isolation, not a container per tenant.

**Campaigns** are isolated workspaces inside a tenant: own leads and column schema, prompt set,
language, numbers, schedule and stats.

---

## 8. Call pipeline and data correctness

**One status machine**, used everywhere:

```
pending -> dialing -> ringing -> answered -> completed
                                     |             |
                                     |             +-> no_answer
                                     |             +-> busy
                                     |             +-> failed
                                     +-> busy
completed -> callback_requested
any -> do_not_call
```

- Driven by provider webhooks (signature verified, idempotent) plus a reconciliation job that
  sweeps calls stuck in `dialing`.
- Every transition writes exactly one event row. Dashboard, campaign progress, call history and
  notifications all read from these rows, so the four can never disagree.
- Retries have a max attempt count and exponential backoff.
- A `callback_requested` lead enters the Callback Queue automatically.
- Manual calls are stored under the Manual campaign so totals match.
- All timestamps stored in UTC, rendered in the tenant timezone (default Asia/Kolkata). This is
  the fix for the 9 AM versus 15:00 hourly chart.
- Average duration equals total duration of answered calls divided by answered calls. This is the
  fix for the 9 second bug.
- Per campaign calling window and Do Not Disturb handling. Current TRAI rules are checked before
  launch.
- Lead columns are defined per campaign (Variables tab). Upload maps columns to them and Make a
  Call renders from the same schema. Hard coded HR and vehicle fields and copy are removed.
  Salutation is optional and defaults to none, never "Mr.".

---

## 9. Mobile

Tested at 360, 390, 768, 1024 and 1440.

- Below 1024 the sidebar becomes an off-canvas drawer with a hamburger.
- Top bar shows the logo and a truncated company name.
- KPIs are 2 columns.
- Tables become stacked cards.
- Modals become full screen sheets.
- Charts resize with no horizontal scroll.
- Touch targets are 44px.
- No horizontal page scroll anywhere.

---

## 10. Phases

Each phase ends with a change list and screenshots at 1440px and 390px. I audit and fix my own
work before showing it.

| Phase | Deliverable |
|---|---|
| 1 | Design Brief and approval. Nothing else. |
| 2 | Tokens, app shell, rebrand to AICall, auth and tenancy (sign up, sign in, forgot password, tenant_id scoping, isolation tests) |
| 3 | Pipeline and dashboard data fixes, status machine, event rows, charts |
| 4 | Telephony and LLM and Language sections, multi-campaign support, provider adapter interfaces |
| 5 | Prompts, Conversations and Notifications cleanup |
| 6 | Mobile pass and QA across every page |

**Rebrand scope.** Every trace of AICall, AICall, AICall and Demo Motors is renamed to
AICall across UI text, page titles, footer, emails, code strings and env names. The current
inventory of leftovers is listed in section 13 of `docs/SYSTEM_MAP.md`. No tenant name is hard
coded anywhere.

---

## 11. Launch checklist

- Custom domain `aicall.ai`
- Favicon
- Remove any "Made with AI" or builder badge
- Privacy Policy page
- Terms and Conditions page
- Both linked at sign up behind a required agree checkbox

---

## 12. Five blocking questions

These are the only things I need answered to start Phase 2. Everything else I can decide.

1. **Palette.** The brief is written on **A, Clinical Teal** (Inter + JetBrains Mono). You said
   you would swap the letter. Which one is final, A, B or C? If C, note that C's primary is
   Graphite `#1F2933` with an Amber accent `#C2410C`, and I would apply the accent only to
   primary actions and the Call Pulse strip.
2. **Model host.** "No third-party APIs" means we run the model ourselves. Which do you have or
   want: a GPU box we control (then which one, and is the model Llama class or something else),
   a CPU-only box (then we need a small model and a queue, not a live stream), or a model server
   you already run? This decides whether the live voice path is real time or turn based.
3. **Telephony.** Do we have our own SIP trunk and a PBX (Asterisk or FreeSWITCH) that we
   operate, or do we buy minutes from a carrier? The first is self-hosted, the second is a
   vendor we pay but which is unavoidable for PSTN. Either way the adapter interface is the
   same, so this does not block Phase 2, only Phase 4.
4. **Tenancy model.** Logical isolation with a `tenant_id` column on every table, which is what
   the brief assumes, or one database per tenant for bigger customers later? I recommend logical
   with a clean path to split later.
5. **Scope of the first shippable.** Do you want Phase 2 to land on the current console shell
   (rebrand, shell, auth, tenancy) so the product is presentable quickly, or should I build the
   new console as a separate frontend alongside the old one and cut over at the end of Phase 6?
   The first is faster, the second keeps the working system intact the whole time.
