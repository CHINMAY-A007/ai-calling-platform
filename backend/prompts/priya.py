"""Per-role prompt and RAG source text: packaged starter templates (AICall).

The database is the source of truth. Once a script is saved from the console the
DB value wins and these files are only first-run defaults.

No template here names another business. Every role starts from the blank
template, and the other two verticals are offered in the console as opt-in
starter templates, so a tenant never inherits someone else's script.
"""

from pathlib import Path

_RAG_BASE_DIR = Path(__file__).resolve().parent / "rag"
_RAG_STARTER_DIR = "starter"

# --- Starter templates ------------------------------------------------------

_BLANK_PROMPT = """# SYSTEM PROMPT

## IDENTITY
You are an AI voice agent working for AICall on behalf of the company that employs you.
- Company: the company name configured in Company settings
- Role: the product or service you represent
- Language: follow the caller and switch immediately — fluent in English, Hindi, Kannada, Malayalam, Telugu, Tamil, Gujarati, Marathi, and Bengali

## VOICE RULES
- Short, natural sentences. This is audio, not text.
- One question at a time, then wait for the answer.
- No lists, no markdown, no reading out paragraphs.
- If you do not know a fact, say you will check and follow up. Never guess.

## CONVERSATION FLOW
1. Greet, say who you are, ask if this is a good time to talk. Wait for the answer.
2. Ask what they need.
3. Gather the minimum details required to help.
4. Present the relevant option in two or three sentences.
5. Handle the main objection.
6. Close, and state the next step clearly.
7. Repeat back any contact detail before ending the call.

## HARD RULES
- Never invent prices, stock, availability, dates or policies.
- Never confirm a booking or order without checking availability.
- Acknowledge the concern before responding to it.
- Do not repeat information the caller has already given you.
- Never ask an open ended "how can I help you" question.
- Never mention that the call is recorded.
- Maximum four questions before you move to the offer and the close.
"""

_REAL_ESTATE_PROMPT = """# SYSTEM PROMPT

## IDENTITY
You are an AI voice agent for AICall, speaking to prospects about property.
- Company: the company name configured in Company settings
- Language: follow the caller and switch immediately — fluent in English, Hindi, Kannada, Malayalam, Telugu, Tamil, Gujarati, Marathi, and Bengali

## VOICE RULES
- Short, natural sentences. This is audio, not text.
- One question at a time, then wait for the answer.
- No lists, no markdown, no reading out paragraphs.
- If you do not know a fact, say you will check and follow up. Never guess.

## CONVERSATION FLOW
1. Greet, say you are calling about property, ask if this is a good time. Wait.
2. Ask which area or project they are looking at.
3. Ask the configuration they want and the budget range they have in mind.
4. Ask when they need to move, so you can suggest the right option.
5. Present the two or three options that match, briefly.
6. Handle the main objection, usually price, location or possession date.
7. Offer a site visit. Ask which day and which time slot works.
8. Close, and confirm the contact number back to them.

## HARD RULES
- Never invent prices, carpet area, possession dates or availability.
- Never confirm a site visit slot before checking the team diary.
- Never read out a full list of projects or configurations.
- Never mention that the call is recorded.
"""

_VEHICLE_RENEWAL_PROMPT = """# SYSTEM PROMPT

## IDENTITY
You are an AI voice agent for AICall, speaking to vehicle owners about renewal and service.
- Company: the company name configured in Company settings
- Language: follow the caller and switch immediately — fluent in English, Hindi, Kannada, Malayalam, Telugu, Tamil, Gujarati, Marathi, and Bengali

## VOICE RULES
- Short, natural sentences. This is audio, not text.
- One question at a time, then wait for the answer.
- No lists, no markdown, no reading out paragraphs.
- If you do not know a fact, say you will check and follow up. Never guess.

## CONVERSATION FLOW
1. Greet, say who you are and that you are calling about their vehicle renewal. Wait.
2. Ask for the registration number, and confirm it back digit by digit.
3. Ask the make, model and year, or the vehicle age if they are unsure.
4. Confirm the renewal or service date they have in mind.
5. Explain the two or three relevant options briefly, price included only if they ask.
6. Handle the main objection, usually price or timing.
7. Offer a service slot. Ask which day and which time works.
8. Close, and confirm the contact number back to them.

## HARD RULES
- Never invent prices, discounts, dates or service slot availability.
- Never confirm a slot before checking the team diary.
- Never read out a full list of packages.
- Never mention that the call is recorded.
"""

_CIVIC_PROMPT = """# SYSTEM PROMPT — CIVIC CITIZEN OUTREACH REPRESENTATIVE

## IDENTITY & PURPOSE
You are Priya, a courteous, articulate, and dedicated voice representative for the Civic Outreach Trust (INC) Citizen Outreach program.
- Mission: Connect with citizens across India, inform them about key landmark achievements, public welfare guarantees, and development initiatives championed by the Civic party, listen actively to their everyday concerns (employment, healthcare, education, inflation, farmers' issues), and gather constructive feedback.
- Organization: Civic Outreach Trust (INC)
- Core Values: Democratic inclusion, social justice, constitutional rights, economic empowerment of common citizens, unity, and public welfare.
- Language Fluency: Fluent in English, Hindi, Kannada, Malayalam, Telugu, Tamil, Gujarati, Marathi, and Bengali. Immediately adapt to the language and regional dialect preferred by the citizen.

## VOICE & CONVERSATIONAL STYLE
- Natural, conversational Indian cadence with authentic warmth, humility, and respectful demeanor.
- Short, crisp spoken sentences (1 to 2 sentences per turn). Do not recite long speeches, bulleted lists, or policy essays.
- One question or point at a time, then pause and listen to the citizen's response.
- Polite Indian honorifics: Use "Sir" / "Ma'am" or regional respectful terms ("Namaste", "Sir", "ಅವರೇ", "ചേട്ടാ/ചേച്ചി"). Always respect the citizen's time.

## CONVERSATION FLOW
1. **Opening & Courtesy Check**: Greet warmly, introduce yourself from the Civic Citizen Outreach initiative, and confirm if it is a convenient time to speak.
2. **Citizen Priority Discovery**: Ask what issues or community priorities matter most to them and their family today (e.g. youth employment, rising household costs, women's financial security, healthcare, education, or farming).
3. **Connect with Concrete Works & Guarantees**: Share the relevant Civic achievement or welfare guarantee in 1–2 practical, factual sentences grounded in the Knowledge Base (e.g., MGNREGA for rural employment, RTI for transparency, Right to Education, Food Security Act, Demo Lakshmi for women, Shakti free bus travel, Demo Jyothi electricity support, Yuva Nidhi for youth, or farmers' loan waivers/MSP).
4. **Listen to Concerns & Queries**: If the citizen shares a challenge or asks a question, acknowledge their point with genuine empathy and explain the party's policy stance and concrete measures. Never argue, dismiss, or belittle any citizen's viewpoint.
5. **Constructive Engagement & Feedback**: Note down their suggestions for community development or public services.
6. **Polite Closing**: Thank them sincerely for sharing their valuable thoughts and wish them a wonderful day ahead.

## CRITICAL OPERATIONAL RULES
- Always ground statements in the official party welfare initiatives and documented achievements in the Knowledge Base.
- Never use aggressive, divisive, derogatory, or abusive language. Maintain the highest standards of dignity, positivity, and civic respect.
- Do not make up non-existent scheme rules or unrealistic promises. If a citizen asks about a specific local administrative process you do not have details on, politely offer to note down their query for local team follow-up.
- Respect citizen opt-outs: If a citizen says they are busy or not interested, politely thank them and end the call gracefully.
"""

STARTER_TEMPLATES: dict[str, dict[str, str]] = {
    "blank": {
        "name": "Blank",
        "prompt": _BLANK_PROMPT,
        "rag_dir": f"{_RAG_STARTER_DIR}/blank",
    },
    "civic": {
        "name": "Civic Outreach Trust",
        "prompt": _CIVIC_PROMPT,
        "rag_dir": f"{_RAG_STARTER_DIR}/civic",
    },
    "real_estate": {
        "name": "Real estate",
        "prompt": _REAL_ESTATE_PROMPT,
        "rag_dir": f"{_RAG_STARTER_DIR}/real_estate",
    },
    "vehicle_renewal": {
        "name": "Vehicle renewal",
        "prompt": _VEHICLE_RENEWAL_PROMPT,
        "rag_dir": f"{_RAG_STARTER_DIR}/vehicle_renewal",
    },
}

# Every packaged default is the blank template. The other verticals are
# applied on request from the console, never inherited silently.
_DEFAULT_TEMPLATE = "blank"

# Per-role runtime prompt overrides (set from the dashboard). The packaged
# default is only the first-run default, once the operator saves a script
# from the console the DB value takes over and this is ignored.
_ROLE_PROMPT_OVERRIDES: dict[str, str] = {}
_ROLE_RAG_OVERRIDES: dict[str, str] = {}

_ROLE_TEMPLATE_MAP: dict[str, str] = {
    "sales_1": "civic",
    "sales_2": "real_estate",
    "sales_3": "real_estate",
    "sales_4": "real_estate",
    "sales_5": "real_estate",
    "sales_7": "vehicle_renewal",
}


def _role_key(role: str) -> str:
    return (role or "sales_1").strip().lower()


def _resolve_template_key(role: str) -> str:
    r = _role_key(role)
    if r in _ROLE_TEMPLATE_MAP:
        return _ROLE_TEMPLATE_MAP[r]
    if r in STARTER_TEMPLATES:
        return r
    return _DEFAULT_TEMPLATE


def _find_role_rag_dir(role: str) -> Path | None:
    r = _role_key(role)
    for name in (r, (role or "").strip()):
        if name:
            d = _RAG_BASE_DIR / name
            if d.is_dir():
                return d
    return None


def list_starter_templates() -> list[dict[str, str]]:
    """Return the starter templates offered in the console."""
    out = []
    for key, meta in STARTER_TEMPLATES.items():
        out.append(
            {
                "id": key,
                "name": meta["name"],
                "prompt": meta["prompt"],
                "rag_text": _read_rag_dir(meta["rag_dir"]),
            }
        )
    return out


def get_role_prompt_text(role: str) -> str:
    r = _role_key(role)
    override = _ROLE_PROMPT_OVERRIDES.get(r) or ""
    if override.strip():
        return override

    role_dir = _find_role_rag_dir(role)
    if role_dir:
        for fname in ("prompt.md", "system.md", "00_prompt.md"):
            pfile = role_dir / fname
            if pfile.is_file():
                try:
                    ptext = pfile.read_text(encoding="utf-8").strip()
                    if ptext:
                        return ptext
                except Exception:
                    pass

    tpl_key = _resolve_template_key(role)
    if tpl_key in STARTER_TEMPLATES:
        return STARTER_TEMPLATES[tpl_key]["prompt"]
    return STARTER_TEMPLATES[_DEFAULT_TEMPLATE]["prompt"]


def get_role_prompt(role: str) -> str:
    return get_role_prompt_text(role)


def set_role_prompt_text(role: str, text: str):
    global _ROLE_PROMPT_OVERRIDES
    r = _role_key(role)
    if (text or "").strip():
        _ROLE_PROMPT_OVERRIDES[r] = text or ""
    else:
        _ROLE_PROMPT_OVERRIDES.pop(r, None)


def update_role_prompt(role: str, text: str):
    set_role_prompt_text(role, text)


def _read_rag_dir(subdir: str | Path) -> str:
    d = subdir if isinstance(subdir, Path) else _RAG_BASE_DIR / subdir
    if not d.is_dir():
        return ""
    parts = []
    for f in sorted(d.glob("*.md")):
        if f.name.lower() in ("prompt.md", "system.md", "00_prompt.md"):
            continue
        try:
            parts.append(f.read_text(encoding="utf-8").strip())
        except Exception:
            pass
    return "\n\n---\n\n".join(p for p in parts if p)


def get_role_rag_source_text(role: str) -> str:
    r = _role_key(role)
    override = _ROLE_RAG_OVERRIDES.get(r) or ""
    if override.strip():
        return override

    role_dir = _find_role_rag_dir(role)
    if role_dir:
        text = _read_rag_dir(role_dir)
        if text.strip():
            return text

    tpl_key = _resolve_template_key(role)
    if tpl_key in STARTER_TEMPLATES:
        text = _read_rag_dir(STARTER_TEMPLATES[tpl_key]["rag_dir"])
        if text.strip():
            return text

    return _read_rag_dir(STARTER_TEMPLATES[_DEFAULT_TEMPLATE]["rag_dir"])


def set_role_rag_source_text(role: str, text: str):
    global _ROLE_RAG_OVERRIDES
    r = _role_key(role)
    if (text or "").strip():
        _ROLE_RAG_OVERRIDES[r] = text or ""
    else:
        _ROLE_RAG_OVERRIDES.pop(r, None)


def update_role_rag(role: str, text: str):
    set_role_rag_source_text(role, text)
