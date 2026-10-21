"""Prompt variables.

A variable is a placeholder inside a prompt or a knowledge document:
``{{company}}``, ``{customer_name}``, ``[Lead Name]`` or ``<<city>>``.

When a document is uploaded, the placeholders in it are detected and written
into the Variables section of the prompt set, so the operator can see what
the agent will fill in without hunting through the text.
"""

from __future__ import annotations

import re

# {{name}}, {name}, <<name>>, [Name]
_PATTERNS = [
    re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_ ]{0,40})\s*\}\}"),
    re.compile(r"<<\s*([A-Za-z_][A-Za-z0-9_ ]{0,40})\s*>>"),
    re.compile(r"\[\s*([A-Za-z_][A-Za-z0-9_ ]{0,40})\s*\]"),
    re.compile(r"(?<!\{)\{\s*([A-Za-z_][A-Za-z0-9_ ]{0,40})\s*\}(?!\})"),
]

# Words that are placeholders in the template sense, not a variable.
_STOP = {
    "and", "or", "not", "if", "else", "the", "a", "an", "of", "to", "in", "on",
    "for", "with", "by", "at", "is", "are", "was", "were", "be", "do", "does",
    "yes", "no", "ok", "okay", "hi", "hello", "thanks", "thank", "you",
}

# Common words that are formatting, not a variable.
_FORMATTING = {
    "json", "csv", "html", "xml", "url", "uri", "id", "uuid", "iso", "utc",
    "amp", "nbsp", "n", "t", "br",
}


def _label(raw: str) -> str:
    """Turn a raw placeholder into a readable label."""
    text = raw.strip().replace("_", " ").replace("-", " ").strip()
    return " ".join(word.capitalize() for word in text.split())


def extract_variables(text: str) -> list[str]:
    """Return the distinct variable labels found in the text."""
    found: list[str] = []
    seen: set[str] = set()
    for pattern in _PATTERNS:
        for match in pattern.finditer(text or ""):
            raw = match.group(1).strip()
            key = raw.lower()
            if not raw or key in _STOP or key in _FORMATTING:
                continue
            if len(raw) < 2:
                continue
            if key in seen:
                continue
            seen.add(key)
            found.append(_label(raw))
    return found


def merge_variables(existing: list, found: list) -> list:
    """Add newly found variables, keep the order, do not duplicate."""
    out = list(existing or [])
    seen = {str(v).strip().lower() for v in out}
    for item in found or []:
        key = str(item).strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item)
    return out


def variables_section(variables: list) -> str:
    """Render the Variables section of a prompt set."""
    if not variables:
        return ""
    lines = ["## VARIABLES", "", "These values are filled in per call:"]
    for name in variables:
        lines.append(f"- {name}")
    lines += ["", "If a value is not available, say so instead of guessing."]
    return "\n".join(lines)
