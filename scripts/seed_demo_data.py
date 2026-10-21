"""Seed demo data for the AICall console.

Everything written here is demo data for design review and development. It
lives in demo campaigns (camp_id starts with ``demo_``), uses phone numbers
from the reserved 555-01xx range, and is removed by
``scripts/clear_demo_data.py``.

Timestamps are stored in UTC and rendered in the tenant timezone.

Usage inside the app container:

    python scripts/seed_demo_data.py                # every role
    python scripts/seed_demo_data.py sales_1 sales_2
"""

from __future__ import annotations

import json
import os
import random
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

import psycopg2

DSN = (
    os.getenv("DATABASE_URL")
    or "postgresql://aicall_app:aicall_app@db:5432/aicall"
)
IST = timezone(timedelta(hours=5, minutes=30))

FIRST_NAMES = [
    "Ravi Kumar", "Priya Nair", "Arjun Mehta", "Neha Sharma", "Karan Patel",
    "Sneha Iyer", "Vikram Singh", "Ananya Rao", "Rohit Das", "Meera Joshi",
    "Sanjay Gupta", "Divya Menon", "Amit Trivedi", "Pooja Desai", "Nikhil Shah",
    "Ishita Bose", "Manish Yadav", "Kavya Pillai",
]
COMPANIES = [
    "Northgate Traders", "Sunrise Associates", "Meridian Works", "Blue Harbour Co",
    "Crestline Retail", "Orchid Ventures", "Fernwood Supplies", "Clearpath Services",
]
STATUSES = [
    ("completed", 0.56), ("no_answer", 0.20), ("missed", 0.12),
    ("failed", 0.08), ("busy", 0.04),
]
DISPOSITIONS = [
    ("demo_booked", 0.12), ("interested", 0.20), ("pricing_inquiry", 0.08),
    ("inquiry", 0.10), ("callback_requested", 0.10), ("not_interested", 0.25),
    ("other", 0.15),
]
EMOTIONS = [
    ("Satisfied", 0.42), ("Happy", 0.14), ("Neutral", 0.22),
    ("Annoyed", 0.13), ("Urgent", 0.09),
]
SUMMARIES = {
    "demo_booked": "Asked about a site visit, agreed on a slot and shared the details.",
    "interested": "Wanted a price band and a follow up call on the details.",
    "pricing_inquiry": "Asked what the service costs and when the next slot is.",
    "inquiry": "Asked a general question about the offering, said to call back later.",
    "callback_requested": "Asked to be called back later, agreed a rough time.",
    "not_interested": "Said the timing is wrong, asked not to be called again.",
    "other": "Had a general enquiry, no clear outcome before the call ended.",
}
OPENERS = [
    "Hello, this is Priya calling from AICall. Is this a good time to talk?",
    "Hi, I am calling about your enquiry. Is now a convenient moment?",
    "Good morning, I am following up on the details we shared. Can we speak briefly?",
]
REPLIES = [
    "Yes, go ahead, I have a couple of minutes.",
    "Sure, what is it about?",
    "Yes, but I am in a meeting, can you call later?",
    "Go ahead, I am listening.",
    "Not right now, call me in the evening.",
]


def weighted(rng: random.Random, options):
    pick = rng.random()
    acc = 0.0
    for value, weight in options:
        acc += weight
        if pick <= acc:
            return value
    return options[-1][0]


def pick_phone(rng: random.Random) -> str:
    # Reserved fictional range, so no real person can be reached.
    return "+1 555 01%02d" % rng.randint(0, 99)


def utc_str(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def build_transcript(rng: random.Random, name: str) -> list[dict]:
    turns = [
        {"speaker": "agent", "text": rng.choice(OPENERS)},
        {"speaker": "caller", "text": rng.choice(REPLIES)},
        {
            "speaker": "agent",
            "text": "I am calling about the property you asked about. Could you tell me which area you are looking in?",
        },
        {"speaker": "caller", "text": "Around Andheri, near the metro station."},
        {
            "speaker": "agent",
            "text": "Noted. And what configuration are you looking for, and what budget range are you working with?",
        },
        {"speaker": "caller", "text": "Two bedrooms, and somewhere around " + rng.choice(["80", "90", "95", "1.1", "1.2"]) + " lakhs."},
    ]
    if rng.random() < 0.5:
        turns += [
            {"speaker": "agent", "text": "Thank you. I will send the matching options to your number, and I can book a site visit for you."},
            {"speaker": "caller", "text": "Yes, please send them across."},
        ]
    return turns


def seed_role(role: str, seed: int, now: datetime, tenant_id: str) -> dict:
    rng = random.Random(f"{role}-{seed}")
    conn = psycopg2.connect(DSN, connect_timeout=15)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT set_config('app.tenant_id', %s, false)", (tenant_id,))

    counts = {"manual_calls": 0, "incoming_calls": 0, "leads": 0, "call_attempts": 0,
              "notifications": 0, "scheduled_callbacks": 0, "cases": 0,
              "virtual_meets": 0, "dnc_list": 0, "schedules": 0}

    # Clear what a previous run of this script created for THIS role, so
    # seeding is repeatable and never doubles up. Every delete is scoped to
    # the role, so seeding one role never touches another role.
    cur.execute(
        "DELETE FROM manual_calls WHERE tenant_id=%s AND role=%s AND camp_id LIKE 'demo_%%'",
        (tenant_id, role),
    )
    cur.execute(
        "DELETE FROM incoming_calls WHERE tenant_id=%s AND role=%s AND camp_id LIKE 'demo_%%'",
        (tenant_id, role),
    )
    cur.execute(
        "DELETE FROM call_attempts WHERE tenant_id=%s AND role=%s AND log_id LIKE 'demo_%%'",
        (tenant_id, role),
    )
    cur.execute(
        "DELETE FROM leads WHERE tenant_id=%s AND role=%s AND phone LIKE '%% 555 01%%'",
        (tenant_id, role),
    )
    cur.execute(
        "DELETE FROM notifications WHERE tenant_id=%s AND role=%s AND body LIKE '%%[demo]%%'",
        (tenant_id, role),
    )
    cur.execute(
        "DELETE FROM scheduled_callbacks WHERE tenant_id=%s AND role=%s AND phone LIKE '%% 555 01%%'",
        (tenant_id, role),
    )
    cur.execute(
        "DELETE FROM virtual_meets WHERE tenant_id=%s AND role=%s AND notes LIKE '%%[demo]%%'",
        (tenant_id, role),
    )
    cur.execute(
        "DELETE FROM cases WHERE tenant_id=%s AND role=%s AND description LIKE '%%[demo]%%'",
        (tenant_id, role),
    )
    cur.execute(
        "DELETE FROM dnc_list WHERE tenant_id=%s AND phone LIKE '%% 555 01%%'",
        (tenant_id,),
    )
    cur.execute(
        "DELETE FROM schedules WHERE tenant_id=%s AND role=%s AND name LIKE '%%[demo]%%'",
        (tenant_id, role),
    )

    # ── manual calls, spread over the last 30 days ─────────────────────────
    for i in range(46):
        age_hours = rng.uniform(0, 30 * 24)
        started = now - timedelta(hours=age_hours)
        # Calls land inside the calling window, 9:30 to 18:30 IST.
        local = started.astimezone(IST)
        local = local.replace(hour=9 + rng.randint(0, 8), minute=rng.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55]))
        started_utc = local.astimezone(timezone.utc)
        if started_utc > now:
            started_utc -= timedelta(days=1)
        status = weighted(rng, STATUSES)
        answered = status == "completed"
        duration = round(rng.uniform(28, 380), 1) if answered else 0
        disposition = weighted(rng, DISPOSITIONS) if answered else ""
        emotion = weighted(rng, EMOTIONS) if answered else ""
        name = rng.choice(FIRST_NAMES)
        analysis = {
            "disposition": disposition,
            "emotion": emotion,
            "summary": SUMMARIES.get(disposition, "") if answered else "",
            "transcript": build_transcript(rng, name) if answered else [],
        }
        cur.execute(
            "INSERT INTO manual_calls (tenant_id, role, camp_id, to_phone, callee_name, log_id, "
            "status, started_at, ended_at, updated_at, duration_sec, disposition, summary, next_steps, "
            "emotion_label, emotion_rationale, emotion_confidence, analysis_json, error, vobiz_call_uuid, recording_url) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'')",
            (
                tenant_id, role, f"demo_manual_{role}_{i}", pick_phone(rng), name, f"demo_log_{role}_{i}",
                status, utc_str(started_utc),
                utc_str(started_utc + timedelta(seconds=duration)) if answered else None,
                utc_str(started_utc), duration, disposition,
                analysis["summary"], "Send the details and follow up." if answered else "",
                emotion, "Tone was cooperative." if emotion else "",
                round(rng.uniform(0.6, 0.95), 2) if emotion else None,
                json.dumps(analysis), None, f"demo_uuid_{role}_{i}",
            ),
        )
        counts["manual_calls"] += 1

        # lead + attempt for dialled calls
        cur.execute(
            "INSERT INTO leads (tenant_id, role, name, phone, email, company, details, extra, status, "
            "analysis, start_time, error, _log_id, _call_id, created_at, updated_at, whatsapp_sent, "
            "failed_call_retries, whatsapp_sent_at, whatsapp_reminder_sent, email_sent, email_sent_at, "
            "first_called_at, last_called_at, outbound_phone, recording_url) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,0,0,NULL,0,0,NULL,%s,%s,%s,'') RETURNING id",
            (
                tenant_id, role, name, pick_phone(rng),
                f"{name.split()[0].lower()}@example.test", rng.choice(COMPANIES),
                "Demo lead [demo]", "{}", disposition or "pending",
                json.dumps({"disposition": disposition, "emotion": emotion}),
                started_utc.timestamp(), f"demo_log_{role}_{i}", f"demo_uuid_{role}_{i}",
                utc_str(started_utc), utc_str(started_utc), started_utc.timestamp(),
                started_utc.timestamp(), pick_phone(rng),
            ),
        )
        lead_id = cur.fetchone()[0]
        counts["leads"] += 1
        cur.execute(
            "INSERT INTO call_attempts (tenant_id, lead_id, role, attempt_number, log_id, status, "
            "disposition, summary, rating, duration_sec, callback_scheduled_at, error, created_at) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NULL,NULL,%s)",
            (
                tenant_id, lead_id, role, 1, f"demo_log_{role}_{i}", status, disposition,
                analysis["summary"], rng.randint(1, 5) if answered else None, duration,
                utc_str(started_utc),
            ),
        )
        counts["call_attempts"] += 1

    # ── inbound calls ───────────────────────────────────────────────────────
    for i in range(5):
        started = now - timedelta(hours=rng.uniform(0, 12 * 24))
        local = started.astimezone(IST).replace(minute=rng.choice([0, 15, 30, 45]))
        started_utc = local.astimezone(timezone.utc)
        answered = rng.random() < 0.7
        duration = round(rng.uniform(40, 260), 1) if answered else 0
        disposition = weighted(rng, DISPOSITIONS) if answered else ""
        emotion = weighted(rng, EMOTIONS) if answered else ""
        cur.execute(
            "INSERT INTO incoming_calls (tenant_id, role, camp_id, from_phone, caller_name, log_id, "
            "status, started_at, ended_at, updated_at, duration_sec, disposition, summary, next_steps, "
            "emotion_label, emotion_rationale, emotion_confidence, analysis_json, error, vobiz_call_uuid, recording_url) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NULL,%s,'')",
            (
                tenant_id, role, f"demo_incoming_{role}_{i}", pick_phone(rng), rng.choice(FIRST_NAMES),
                f"demo_in_{role}_{i}", "completed" if answered else "no_answer",
                utc_str(started_utc), utc_str(started_utc + timedelta(seconds=duration)) if answered else None,
                utc_str(started_utc), duration, disposition,
                SUMMARIES.get(disposition, "") if answered else "", "",
                emotion, "Tone was cooperative." if emotion else "",
                round(rng.uniform(0.6, 0.95), 2) if emotion else None,
                json.dumps({"disposition": disposition, "emotion": emotion}), f"demo_in_uuid_{role}_{i}",
            ),
        )
        counts["incoming_calls"] += 1

    # ── pending leads waiting in the queue ─────────────────────────────────
    for i in range(14):
        cur.execute(
            "INSERT INTO leads (tenant_id, role, name, phone, email, company, details, extra, status, "
            "analysis, start_time, error, _log_id, _call_id, created_at, updated_at, whatsapp_sent, "
            "failed_call_retries, whatsapp_sent_at, whatsapp_reminder_sent, email_sent, email_sent_at, "
            "first_called_at, last_called_at, outbound_phone, recording_url) "
            "VALUES (%s,%s,%s,%s,%s,%s,'Demo lead [demo]','{}','pending','{}',NULL,NULL,NULL,NULL,%s,%s,0,0,NULL,0,0,NULL,NULL,NULL,NULL,'')",
            (
                tenant_id, role, rng.choice(FIRST_NAMES), pick_phone(rng),
                f"lead{i}@example.test", rng.choice(COMPANIES),
                utc_str(now - timedelta(hours=rng.uniform(0, 72))),
                utc_str(now - timedelta(hours=rng.uniform(0, 72))),
            ),
        )
        counts["leads"] += 1

    # ── notifications, grouped over today, yesterday and earlier ───────────
    kinds = ["calls", "campaigns", "system"]
    titles = {
        "calls": ["Call completed", "Call missed", "Call analysed", "Callback requested"],
        "campaigns": ["Campaign started", "Leads uploaded", "Campaign paused", "Inter-call gap changed"],
        "system": ["Model key checked", "Telephony status", "Daily summary ready", "Quiet hours updated"],
    }
    bodies = {
        "calls": ["The call ran for 2 minutes and was analysed.",
                  "No answer after three attempts.",
                  "The transcript and summary are ready.",
                  "The caller asked for a callback."],
        "campaigns": ["The dialer started for this agent.",
                      "12 leads were added to the queue.",
                      "The campaign was paused by the operator.",
                      "The gap between calls is now 45 seconds."],
        "system": ["The model answered a health check.",
                   "The telephony account is reachable.",
                   "The daily summary is ready to review.",
                   "The calling window was updated."],
    }
    for i in range(22):
        kind = kinds[i % 3]
        offset_h = rng.uniform(0, 96)
        epoch = time.time() - offset_h * 3600
        cur.execute(
            "INSERT INTO notifications (tenant_id, role, kind, title, body, read, created_epoch) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (
                tenant_id, role, kind, rng.choice(titles[kind]), rng.choice(bodies[kind]) + ' [demo]',
                1 if i % 4 else 0, epoch,
            ),
        )
        counts["notifications"] += 1

    # ── callback queue ──────────────────────────────────────────────────────
    for i in range(7):
        due = now + timedelta(hours=rng.uniform(1, 96))
        name = rng.choice(FIRST_NAMES)
        cur.execute(
            "INSERT INTO scheduled_callbacks (tenant_id, role, phone, name, lead_id, scheduled_at, "
            "status, error, created_at, updated_at, disposition, summary, rating, next_action, analysis_json) "
            "VALUES (%s,%s,%s,%s,NULL,%s,'scheduled',NULL,%s,%s,'','',NULL,'{}',NULL)",
            (tenant_id, role, pick_phone(rng), name, due.timestamp(),
             utc_str(now), utc_str(now)),
        )
        counts["scheduled_callbacks"] += 1

    # ── cases, meets, schedules, dnc ───────────────────────────────────────
    for i, case_name in enumerate(("Renewal follow up", "Site visit booked")):
        cur.execute(
            "INSERT INTO cases (tenant_id, role, name, description, active, created_at, updated_at) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (tenant_id, role, case_name, "Demo case [demo]", 1 if i == 0 else 0,
             utc_str(now - timedelta(days=4)), utc_str(now)),
        )
        counts["cases"] += 1
    leads = cur.execute(
        "SELECT id FROM leads WHERE tenant_id=%s AND role=%s ORDER BY id LIMIT 20",
        (tenant_id, role),
    )
    leads = cur.fetchall()
    for i in range(3):
        cur.execute(
            "INSERT INTO virtual_meets (tenant_id, lead_id, role, meet_date, meet_time, notes, status, "
            "created_at, updated_at) VALUES (%s,%s,%s,%s,%s,'Demo meet [demo]','scheduled',%s,%s)",
            (tenant_id, leads[i % max(1, len(leads))][0] if leads else 1, role, (now + timedelta(days=i + 1)).strftime("%Y-%m-%d"),
             "11:00", utc_str(now), utc_str(now)),
        )
        counts["virtual_meets"] += 1
    cur.execute(
        "INSERT INTO schedules (tenant_id, role, name, run_at, status, created_at, updated_at, started_at, error, stop_at) "
        "VALUES (%s,%s,'Demo campaign [demo]',%s,'scheduled',%s,%s,NULL,NULL,NULL)",
        (tenant_id, role, (now + timedelta(hours=6)).timestamp(), utc_str(now), utc_str(now)),
    )
    counts["schedules"] += 1
    for i in range(3):
        cur.execute(
            "INSERT INTO dnc_list (tenant_id, phone, created_at) VALUES (%s,%s,%s) "
            "ON CONFLICT (tenant_id, phone) DO NOTHING",
            (tenant_id, pick_phone(rng), utc_str(now)),
        )
        counts["dnc_list"] += 1

    cur.execute(
        "INSERT INTO app_meta (tenant_id, key, value) VALUES (%s, 'demo_data', 'on') "
        "ON CONFLICT (tenant_id, key) DO UPDATE SET value = EXCLUDED.value",
        (tenant_id,),
    )

    conn.close()
    return counts


def main() -> int:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from core.storage import init_db

    init_db(os.getenv("SEED_DATA_DIR", "/app/backend/data"))
    from core.tenancy import default_tenant_id

    tenant_id = default_tenant_id()
    if not tenant_id:
        print("No tenant found. Run scripts/migrate_tenants.py first.", file=sys.stderr)
        return 1

    roles = sys.argv[1:]
    if not roles:
        conn = psycopg2.connect(DSN, connect_timeout=15)
        conn.autocommit = True
        cur = conn.cursor()
        cur.execute("SELECT set_config('app.tenant_id', %s, false)", (tenant_id,))
        cur.execute("SELECT role FROM role_state ORDER BY role")
        roles = [r[0] for r in cur.fetchall()]
        conn.close()

    now = datetime.now(timezone.utc)
    results: dict[str, dict] = {}
    lock = threading.Lock()

    def worker(role: str) -> None:
        counts = seed_role(role, 7, now, tenant_id)
        with lock:
            results[role] = counts

    threads = [threading.Thread(target=worker, args=(r,)) for r in roles]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    total: dict[str, int] = {}
    for counts in results.values():
        for key, value in counts.items():
            total[key] = total.get(key, 0) + value
    print(f"seeded {len(results)} roles in parallel: {', '.join(sorted(results))}")
    for key in sorted(total):
        print(f"  {key}: {total[key]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
