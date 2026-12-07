"""Outbound greeting line text (CSV / role defaults)."""

from __future__ import annotations

import re


_ROLE_FALLBACK_GREETINGS = {
    "sales_1": (
        "Namaste, this is Priya calling from the citizen outreach program. Is it a good time to speak?"
    ),
    "sales_2": (
        "Hi, this is Priya from the AI Calling Platform team. Is it the right time to speak?"
    ),
}


def packaged_fallback_greeting(role: str) -> str:
    """Default opener line packaged with the repo (no DB); used after coercion/UI fallbacks.

    ``VOBIZ_OPENING_LINE_DEFAULT`` (when set) overrides the packaged per-role
    opener so a deployment can ship a client-specific greeting without editing
    code — e.g. the configured insurance line.
    """
    try:
        from config import settings

        env_line = (getattr(settings, "vobiz_opening_line_default", "") or "").strip()
    except Exception:
        env_line = ""
    if env_line:
        return env_line
    r = (role or "sales_1").strip().lower()
    return _ROLE_FALLBACK_GREETINGS.get(r, "")


def looks_like_real_name(value: str) -> bool:
    if not value:
        return False
    s = str(value).strip()
    if not s or s.lower() in ("nan", "none", "null", "n/a", "na", "unknown", "-"):
        return False
    return any(ch.isalpha() for ch in s)


def _interpolate_first_name(text: str, first_name: str, title: str = "Mr.") -> str:
    if not text or not looks_like_real_name(first_name):
        return text
    clean_name = first_name.strip()
    for p in ("mr. ", "mr ", "mrs. ", "mrs ", "ms. ", "ms ", "miss "):
        if clean_name.lower().startswith(p):
            clean_name = clean_name[len(p):].strip()
            break
    if not clean_name:
        return text

    t = (title or "Mr.").strip()
    if t.lower() in ("mr", "mr."):
        t = "Mr."
        gj_sal = "શ્રી"
        hi_sal = "श्री"
    elif t.lower() in ("mrs", "mrs."):
        t = "Mrs."
        gj_sal = "શ્રીમતી"
        hi_sal = "श्रीमती"
    elif t.lower() in ("miss", "ms", "ms."):
        t = "Miss"
        gj_sal = "શ્રીમતી"
        hi_sal = "सुश्री"
    else:
        gj_sal = "શ્રી"
        hi_sal = "श्री"

    # Replace combined slashes if present in prompt/greeting
    if "શ્રી/શ્રીમતી" in text:
        text = text.replace("શ્રી/શ્રીમતી", gj_sal)
    if "श्री/श्रीमती" in text:
        text = text.replace("श्री/श्रीमती", hi_sal)
    if "Mr./Mrs." in text:
        text = text.replace("Mr./Mrs.", t)
    if "Mr/Mrs" in text:
        text = text.replace("Mr/Mrs", t)

    if "{name}" in text:
        return text.replace("{name}", f"{t} {clean_name}")
    if clean_name.lower() in text.lower():
        return text
    # Bengali salutation
    if text.startswith("নমস্কার,"):
        rest = text[len("নমস্কার,"):].lstrip()
        return f"নમস্কার {t} {clean_name}, {rest}" if rest else f"নમস্কার {t} {clean_name}"
    if text.startswith("নমস্কার "):
        rest = text[len("নমস্কার "):].lstrip()
        return f"নમস্কার {t} {clean_name}, {rest}" if rest else f"নમস্কার {t} {clean_name}"
    # Gujarati salutation
    if text.startswith("નમસ્તે,"):
        rest = text[len("નમસ્તે,"):].lstrip()
        return f"નમસ્તે {t} {clean_name}, {rest}" if rest else f"નમસ્તે {t} {clean_name}"
    if text.startswith("નમસ્તે "):
        rest = text[len("નમસ્તે "):].lstrip()
        return f"નમસ્તે {t} {clean_name}, {rest}" if rest else f"નમસ્તે {t} {clean_name}"
    # Hindi salutation
    if text.startswith("नमस्ते,"):
        rest = text[len("नमस्ते,"):].lstrip()
        return f"नमस्ते {t} {clean_name}, {rest}" if rest else f"नमस्ते {t} {clean_name}"
    if text.startswith("नमस्ते "):
        rest = text[len("नमस्ते "):].lstrip()
        return f"नमस्ते {t} {clean_name}, {rest}" if rest else f"नमस्ते {t} {clean_name}"
    # English & Romanized Indian salutations
    for prefix in ("Hi,", "Hello,", "Hey,", "Namaste,"):
        if text.startswith(prefix):
            rest = text[len(prefix):].lstrip()
            return f"{prefix[:-1]} {t} {clean_name}, {rest}" if rest else f"{prefix[:-1]} {t} {clean_name}"
        prefix_space = prefix[:-1] + " "
        if text.startswith(prefix_space):
            rest = text[len(prefix_space):].lstrip()
            return f"{prefix[:-1]} {t} {clean_name}, {rest}" if rest else f"{prefix[:-1]} {t} {clean_name}"
    return text


def _interpolate_company(text: str, company: str) -> str:
    if not text or not looks_like_real_name(company):
        return text
    if company.lower() in text.lower():
        return text
    insert_phrase = f", calling for {company}"
    m = re.search(r"([.!?])(\s|$)", text)
    if m:
        return text[: m.start()] + insert_phrase + text[m.start() :]
    return f"{text.rstrip()} {insert_phrase.lstrip(', ').capitalize()}."


def build_opening_line(row_data: dict, role: str = "sales_1") -> str:
    # Static opening line for pre-recorded greeting playout
    r = (role or "sales_1").strip().lower()
    return _ROLE_FALLBACK_GREETINGS.get(r, "")

