"""Call outcome data pipeline: share of voice, QA rating, emotion, suggestions & transcripts."""

from __future__ import annotations

import json
import re
from typing import Any, Optional


def normalize_transcript_lines(
    raw_transcript: Any,
    summary: str = "",
) -> tuple[str, list[dict[str, str]]]:
    """Parse various transcript representations into (readable_text, list of turn dicts).

    Each turn dict has format: {"speaker": "assistant" | "prospect", "text": "..."}.
    """
    turns: list[dict[str, str]] = []

    def _normalize_speaker(spk: str) -> str:
        s = str(spk or "").strip().lower()
        if any(k in s for k in ("agent", "assistant", "ai", "bot", "aicall", "representative")):
            return "assistant"
        return "prospect"

    # 1. If already a list of objects or strings
    if isinstance(raw_transcript, list):
        for item in raw_transcript:
            if isinstance(item, dict):
                speaker = _normalize_speaker(item.get("speaker") or item.get("role") or "")
                text = str(item.get("text") or item.get("content") or item.get("message") or "").strip()
                if text:
                    turns.append({"speaker": speaker, "text": text})
            elif isinstance(item, str):
                line = item.strip()
                if not line:
                    continue
                m = re.match(
                    r"^(?:\[?(assistant|ai|bot|agent|representative|aicall)\]?|"
                    r"(?:\[?(prospect|user|customer|caller|lead|client)\]?))\s*[:\-]\s*(.*)$",
                    line,
                    re.I,
                )
                if m:
                    spk = "assistant" if m.group(1) else "prospect"
                    txt = m.group(3).strip()
                    if txt:
                        turns.append({"speaker": spk, "text": txt})
                else:
                    turns.append({"speaker": "prospect", "text": line})

    # 2. If it is a string (JSONL, JSON, or multiline text)
    elif isinstance(raw_transcript, str) and raw_transcript.strip():
        text_str = raw_transcript.strip()
        # Check if entire string is a JSON array
        if text_str.startswith("[") and text_str.endswith("]"):
            try:
                parsed_arr = json.loads(text_str)
                if isinstance(parsed_arr, list):
                    return normalize_transcript_lines(parsed_arr, summary)
            except Exception:
                pass

        for line in text_str.splitlines():
            line = line.strip()
            if not line:
                continue
            # Try JSONL line
            if line.startswith("{") and line.endswith("}"):
                try:
                    obj = json.loads(line)
                    role = obj.get("role") or obj.get("type", "")
                    content = obj.get("content") or obj.get("text") or obj.get("message", "")
                    if content:
                        speaker = _normalize_speaker(role)
                        turns.append({"speaker": speaker, "text": str(content).strip()})
                        continue
                except Exception:
                    pass

            # Regex match speaker prefix
            m = re.match(
                r"^(?:\[?(assistant|ai|bot|agent|representative|aicall)\]?|"
                r"(?:\[?(prospect|user|customer|caller|lead|client)\]?))\s*[:\-]\s*(.*)$",
                line,
                re.I,
            )
            if m:
                spk = "assistant" if m.group(1) else "prospect"
                txt = m.group(3).strip()
                if txt:
                    turns.append({"speaker": spk, "text": txt})
            else:
                turns.append({"speaker": "prospect", "text": line})

    # 3. Fallback to summary if no turns found
    if not turns and summary and summary.strip():
        turns.append({"speaker": "assistant", "text": summary.strip()})

    # Build readable text string
    if turns:
        readable = "\n".join(f"{t['speaker'].capitalize()}: {t['text']}" for t in turns)
    else:
        readable = str(raw_transcript or summary or "").strip()

    return readable, turns


def calc_share_of_voice(
    transcript_lines: list[dict[str, str]],
    duration_sec: float = 0.0,
    explicit: Optional[dict] = None,
) -> dict[str, Any]:
    """Calculate share of voice breakdown between AI assistant and prospect."""
    duration = max(0.0, float(duration_sec or 0.0))

    if explicit and isinstance(explicit, dict):
        asst_val = explicit.get("assistant_pct")
        if asst_val is None:
            asst_val = explicit.get("assistant")
        if asst_val is not None:
            try:
                a_pct = max(0, min(100, int(round(float(asst_val)))))
                p_pct = max(0, min(100, 100 - a_pct))
                a_sec = round((a_pct / 100.0) * duration, 1)
                p_sec = round(max(0.0, duration - a_sec), 1)
                return {
                    "assistant_pct": a_pct,
                    "prospect_pct": p_pct,
                    "assistant_sec": a_sec,
                    "prospect_sec": p_sec,
                    "basis": str(explicit.get("basis") or "explicit_analysis"),
                    "assistant": a_pct,
                    "prospect": p_pct,
                }
            except Exception:
                pass

    asst_chars = 0
    prospect_chars = 0
    for turn in transcript_lines:
        txt_len = len(turn.get("text", ""))
        if turn.get("speaker") == "assistant":
            asst_chars += txt_len
        else:
            prospect_chars += txt_len

    total = asst_chars + prospect_chars
    if total > 0:
        a_pct = int(round((asst_chars / total) * 100))
        a_pct = max(10, min(90, a_pct))
        p_pct = 100 - a_pct
        basis = "turn_character_count"
    else:
        a_pct = 54
        p_pct = 46
        basis = "default_balanced"

    a_sec = round((a_pct / 100.0) * duration, 1)
    p_sec = round(max(0.0, duration - a_sec), 1)

    return {
        "assistant_pct": a_pct,
        "prospect_pct": p_pct,
        "assistant_sec": a_sec,
        "prospect_sec": p_sec,
        "basis": basis,
        "assistant": a_pct,
        "prospect": p_pct,
    }


def build_suggested_action(
    disposition: str = "",
    next_action: Any = None,
    suggested_action: Any = None,
    next_steps: Any = None,
) -> dict[str, str]:
    """Generate structured suggested_action object with 'label' and 'text'."""
    # 1. Existing suggested_action dict
    if isinstance(suggested_action, dict):
        lbl = str(suggested_action.get("label") or suggested_action.get("title") or "").strip()
        txt = str(suggested_action.get("text") or suggested_action.get("details") or "").strip()
        if lbl and txt:
            return {"label": lbl, "text": txt}

    # 2. Next action from LLM analysis
    if isinstance(next_action, dict):
        act_type = str(next_action.get("action_type") or next_action.get("label") or "").strip()
        detail = str(next_action.get("detail") or next_action.get("text") or "").strip()
        if act_type or detail:
            lbl = act_type.replace("_", " ").title() if act_type else "Recommended Next Action"
            return {"label": lbl, "text": detail or f"Follow up with prospect regarding {lbl.lower()}."}
    elif isinstance(next_action, str) and next_action.strip():
        return {"label": "Recommended Next Action", "text": next_action.strip()}

    # 3. Next steps string/list
    if isinstance(next_steps, list) and next_steps:
        first = str(next_steps[0]).strip().lstrip("•-*").strip()
        if first:
            return {"label": "Follow-up Action", "text": ". ".join(str(s).strip() for s in next_steps if str(s).strip())}
    elif isinstance(next_steps, str) and next_steps.strip():
        return {"label": "Follow-up Action", "text": next_steps.strip()}

    # 4. Standard playbook by disposition
    disp = (disposition or "").strip().lower()
    disp_playbook = {
        "demo_booked": (
            "Confirm Calendar Demo",
            "Send calendar invite with Google Meet link and confirm product demo with sales engineering.",
        ),
        "interested": (
            "Priority Lead Follow-up",
            "Contact prospect within 2 hours. Send WhatsApp catalog and pricing brochure.",
        ),
        "pricing_inquiry": (
            "Dispatch Pricing Proposal",
            "Forward standardized pricing tier proposal and schedule commercial negotiation review.",
        ),
        "callback_requested": (
            "Scheduled Callback",
            "Prospect requested a follow-up call. Ensure caller is queued and dialled at designated time.",
        ),
        "service_booking": (
            "Lock Workshop Slot",
            "Confirm slot in service manager and trigger automated SMS appointment details.",
        ),
        "complaint": (
            "Customer Escalation Support",
            "Assign supervisor to review audio and reach out with resolution priority.",
        ),
        "not_interested": (
            "Mark as Nurture Lead",
            "Do not dial for 30 days. Maintain periodic newsletter update in CRM.",
        ),
    }

    if disp in disp_playbook:
        lbl, txt = disp_playbook[disp]
        return {"label": lbl, "text": txt}

    return {
        "label": "Review Call Outcome",
        "text": "Review transcript notes and synchronize current deal status in CRM workspace.",
    }


def build_emotion(
    emotion_raw: Any = None,
    confidence_raw: Any = None,
    rationale_raw: Any = None,
) -> dict[str, Any]:
    """Generate structured emotion object with 'label', 'confidence' (0-1), and 'rationale'."""
    if isinstance(emotion_raw, dict):
        label = str(emotion_raw.get("label") or emotion_raw.get("emotion") or "Neutral").strip().title()
        conf = emotion_raw.get("confidence")
        rat = emotion_raw.get("rationale") or emotion_raw.get("emotion_rationale")
    else:
        label = str(emotion_raw or "Neutral").strip().title()
        conf = confidence_raw
        rat = rationale_raw

    if not label or label in ("—", "-", "None"):
        label = "Neutral"

    # Confidence normalization (0.0 to 1.0)
    try:
        conf_val = float(conf) if conf is not None else 0.88
        if conf_val > 1.0:
            conf_val = conf_val / 100.0
        conf_val = round(max(0.0, min(1.0, conf_val)), 2)
    except Exception:
        conf_val = 0.88

    # Rationale
    if not rat or not str(rat).strip():
        rat = f"Customer expressed {label} conversational tone with stable pacing."
    else:
        rat = str(rat).strip()

    return {
        "label": label,
        "confidence": conf_val,
        "rationale": rat,
    }


def build_qa_rating(
    rating_raw: Any = None,
    basis_raw: Any = None,
    status: str = "",
    disposition: str = "",
) -> tuple[int, str]:
    """Calculate 1-5 integer QA score and descriptive explanation."""
    rating_num: Optional[int] = None
    if rating_raw is not None:
        try:
            r = float(rating_raw)
            if r > 0:
                if r > 5.0:
                    r = r / 2.0  # Scale 1-10 down to 1-5
                rating_num = max(1, min(5, int(round(r))))
        except Exception:
            pass

    status_clean = str(status or "").strip().lower()
    disp_clean = str(disposition or "").strip().lower()

    if rating_num is None:
        if status_clean == "completed":
            if disp_clean in ("demo_booked", "interested"):
                rating_num = 5
            elif disp_clean in ("pricing_inquiry", "service_booking", "callback_requested"):
                rating_num = 4
            elif disp_clean in ("inquiry", "other"):
                rating_num = 3
            else:
                rating_num = 3
        elif status_clean in ("busy", "no_answer", "missed"):
            rating_num = 2
        else:
            rating_num = 1

    if basis_raw and str(basis_raw).strip():
        basis_str = str(basis_raw).strip()
    else:
        bases = {
            5: "High customer engagement, strong rapport established, and explicit next milestone confirmed.",
            4: "Constructive conversation with good engagement; clear next steps established.",
            3: "Standard interaction with neutral customer sentiment; core inquiry addressed.",
            2: "Brief contact; prospect unavailable or requested callback at a later time.",
            1: "Call incomplete, dropped, or customer unreachable.",
        }
        basis_str = bases.get(rating_num, "Evaluation based on call structure, customer sentiment, and task completion.")

    return rating_num, basis_str


def build_recommended_actions(
    raw_actions: Any = None,
    phone: str = "",
    direction: str = "Outbound",
    duration_disp: str = "",
    disposition: str = "",
    qa_rating: int = 4,
    qa_score: Optional[int] = None,
    emotion_label: str = "Neutral",
    suggested_action: Optional[dict[str, str]] = None,
    **kwargs: Any,
) -> list[str]:
    """Generate clean list of actionable bullet strings for Call Outcome view."""
    if qa_score is not None:
        qa_rating = qa_score
    bullets: list[str] = []

    if isinstance(raw_actions, list):
        for item in raw_actions:
            clean = str(item).strip().lstrip("•-*").strip()
            if clean and not re.match(r"^disposition\s*:", clean, re.I):
                bullets.append(clean)
    elif isinstance(raw_actions, str) and raw_actions.strip():
        for line in re.split(r"[\n;]+", raw_actions):
            clean = line.strip().lstrip("•-*").strip()
            if clean and not re.match(r"^disposition\s*:", clean, re.I):
                bullets.append(clean)

    if not bullets:
        phone_txt = f"Verify contact details: {phone} ({direction}, {duration_disp})" if phone else "Review call notes and verify contact details"
        bullets.append(phone_txt)
        bullets.append(f"Customer sentiment evaluated as {emotion_label} with QA Rating {qa_rating}/5")
        if suggested_action and suggested_action.get("text"):
            bullets.append(suggested_action["text"])
        elif disposition == "demo_booked":
            bullets.append("Sync appointment with CRM calendar and notify account executive")
        elif disposition == "callback_requested":
            bullets.append("Ensure automated callback task is active in dialler queue")
        else:
            bullets.append("Push call transcript and interaction summary to CRM")

    return bullets[:12]


def enrich_call_outcome(call_dict: dict[str, Any], raw_transcript_override: str = "") -> dict[str, Any]:
    """Enrich any call detail or summary dictionary with complete Call Outcome fields."""
    out = dict(call_dict)

    # 1. Parse analysis dictionary
    an: dict[str, Any] = {}
    raw_an = out.get("analysis") or out.get("analysis_json")
    if isinstance(raw_an, dict):
        an = raw_an
    elif isinstance(raw_an, str) and raw_an.strip():
        try:
            parsed = json.loads(raw_an)
            if isinstance(parsed, dict):
                an = parsed
        except Exception:
            an = {}

    # Extract core properties
    status_str = out.get("status") or out.get("outcome") or ""
    out["status"] = status_str
    out["outcome"] = status_str
    disposition = (
        out.get("intent")
        or out.get("disposition")
        or an.get("disposition")
        or ""
    )
    out["disposition"] = disposition
    out["intent"] = disposition or out.get("intent") or ""
    duration_sec = float(out.get("duration_sec") or 0.0)
    duration_disp = out.get("duration") or ("%dm %02ds" % divmod(int(duration_sec), 60) if duration_sec > 0 else "—")
    phone = out.get("phone") or out.get("to_phone") or out.get("from_phone") or ""
    direction = out.get("direction") or "Outbound"
    summary = out.get("summary") or an.get("summary") or ""

    # 2. Transcripts: parse turns and lines
    transcript_src = raw_transcript_override or out.get("transcript_lines") or out.get("transcript") or an.get("transcript")
    readable_str, turn_lines = normalize_transcript_lines(transcript_src, summary=summary)
    out["transcript_lines"] = turn_lines
    out["transcript_readable"] = readable_str

    # 3. Share of Voice
    explicit_sov = out.get("share_of_voice") or an.get("share_of_voice")
    sov = calc_share_of_voice(turn_lines, duration_sec=duration_sec, explicit=explicit_sov)
    out["share_of_voice"] = sov

    # 4. Suggested Action
    next_act = an.get("next_action") or out.get("next_action")
    sugg_act_raw = out.get("suggested_action") or an.get("suggested_action")
    next_steps = an.get("next_steps") or out.get("next_steps")
    suggested_action = build_suggested_action(
        disposition=disposition,
        next_action=next_act,
        suggested_action=sugg_act_raw,
        next_steps=next_steps,
    )
    out["suggested_action"] = suggested_action

    # 5. Emotion
    emo_raw = out.get("emotion") or out.get("emotion_label") or an.get("emotion") or an.get("emotion_label")
    conf_raw = out.get("emotion_confidence") if out.get("emotion_confidence") is not None else an.get("emotion_confidence")
    rat_raw = out.get("emotion_rationale") or an.get("emotion_rationale")
    emotion = build_emotion(emotion_raw=emo_raw, confidence_raw=conf_raw, rationale_raw=rat_raw)
    out["emotion"] = emotion
    out["emotion_label"] = emotion["label"]
    out["emotion_confidence"] = emotion["confidence"]
    out["emotion_rationale"] = emotion["rationale"]
    if "sentiment" not in out or not out["sentiment"] or out["sentiment"] == "—":
        out["sentiment"] = emotion["label"]

    # 6. QA Rating & Basis
    rating_raw = out.get("qa_rating") if out.get("qa_rating") is not None else (out.get("rating") if out.get("rating") is not None else an.get("rating"))
    basis_raw = out.get("qa_rating_basis") or an.get("qa_rating_basis")
    qa_rating, qa_rating_basis = build_qa_rating(
        rating_raw=rating_raw,
        basis_raw=basis_raw,
        status=out.get("outcome") or out.get("status") or "",
        disposition=disposition,
    )
    out["qa_rating"] = qa_rating
    out["qa_rating_basis"] = qa_rating_basis
    out["rating"] = qa_rating

    # 7. Recommended Actions
    raw_actions = (
        out.get("recommended_actions")
        or an.get("recommended_actions")
        or an.get("action_items")
        or an.get("next_steps")
        or out.get("next_steps")
    )
    recommended_actions = build_recommended_actions(
        raw_actions=raw_actions,
        phone=phone,
        direction=direction,
        duration_disp=duration_disp,
        disposition=disposition,
        qa_score=qa_rating,
        emotion_label=emotion["label"],
        suggested_action=suggested_action,
    )
    out["recommended_actions"] = recommended_actions

    # Keep analysis dictionary populated
    if "analysis" not in out:
        out["analysis"] = an

    return out
