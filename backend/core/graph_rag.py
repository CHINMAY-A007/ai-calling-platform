"""GraphRAG for AICall.

Plain retrieval only finds chunks that share words with the question. A graph
index also knows which entities live in the same chunk and which entities
mention each other, so a question about one thing can pull in the chunks
that talk about the things it is connected to.

The graph lives next to the chunk index, in the same SQLite file:

  ``graph_entities``  one row per entity, per role
  ``graph_edges``     one row per pair of entities that appear together
  ``graph_chunks``    which entities belong to which chunk
  ``graph_meta``      counts and build time

Retrieval walks the graph: entities that match the question become seeds,
their neighbours are added, and chunks are scored by how much of that
expanded set they contain, plus the plain word overlap.
"""

from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path
from typing import Iterable

from loguru import logger

# Words that are noise when they become an entity.
_STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else", "of", "to", "in",
    "on", "for", "with", "by", "at", "from", "as", "is", "are", "was", "were", "be",
    "been", "being", "it", "its", "this", "that", "these", "those", "we", "you",
    "they", "he", "she", "i", "our", "your", "their", "my", "me", "us", "them",
    "will", "would", "can", "could", "should", "shall", "may", "might", "must",
    "do", "does", "did", "done", "not", "no", "yes", "so", "than", "too", "very",
    "just", "also", "any", "all", "some", "such", "only", "own", "same", "up",
    "down", "out", "off", "over", "under", "again", "more", "most", "other",
    "when", "where", "what", "which", "who", "whom", "how", "why", "there", "here",
    "call", "calls", "called", "calling", "customer", "customers", "lead", "leads",
    "number", "numbers", "phone", "time", "day", "days",
    "get", "gets", "got", "getting", "please", "thank", "thanks", "hello", "hi", "hey",
    "details", "information", "info", "per", "via", "about",
    "located", "starting", "special", "available", "included", "ranging", "ready",
    "move", "based", "confirm", "guide", "guided", "schedule", "scheduled",
    "booked", "book", "keep", "replace", "suggested", "suggest", "overview", "process",
}

_ENTITY_RE = re.compile(
    r"\b[A-Z][A-Za-z0-9&'\-]*(?:[ \t]+[A-Z][A-Za-z0-9&'\-]*){0,4}\b"
)
_MEASURE_RE = re.compile(
    r"\b(?:₹|rs\.?|inr)?\s*\d+(?:,\d+)*(?:\.\d+)?\s*(?:%|percent|rupees?|rs\.?|inr|₹|lakh|lakhs|crore|crores|"
    r"minutes?|mins?|hours?|hrs?|days?|months?|years?|km|kilometres?|kilometers?|sq\.?\s*ft|bhk)(?!\w)",
    re.IGNORECASE,
)
_WORD_RE = re.compile(r"[a-z0-9][a-z0-9'\-]{1,}")

# Words that carry a lot of meaning on their own.
_SIGNAL_WORDS = {
    "renewal", "service", "vehicle", "savings", "price", "pricing", "warranty",
    "coverage", "policy", "claim", "booking", "appointment", "callback",
    "property", "handover", "possession", "emi", "loan", "broker",
    "discount", "offer", "amenities", "location", "locations", "maintenance",
    "payment", "budget", "clubhouse", "carpet area", "penthouse",
    "villa", "villas", "apartment", "apartments", "residence", "residences",
}


def _db_path() -> Path:
    from config import settings

    return Path(settings.rag_db_path)


def _connect() -> sqlite3.Connection:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS graph_entities (
            role text NOT NULL,
            name text NOT NULL,
            kind text NOT NULL DEFAULT 'term',
            weight real NOT NULL DEFAULT 0,
            PRIMARY KEY (role, name)
        );
        CREATE TABLE IF NOT EXISTS graph_edges (
            role text NOT NULL,
            source text NOT NULL,
            target text NOT NULL,
            weight real NOT NULL DEFAULT 1,
            PRIMARY KEY (role, source, target)
        );
        CREATE TABLE IF NOT EXISTS graph_chunks (
            role text NOT NULL,
            chunk_id integer NOT NULL,
            entity text NOT NULL,
            weight real NOT NULL DEFAULT 1,
            PRIMARY KEY (role, chunk_id, entity)
        );
        CREATE TABLE IF NOT EXISTS graph_meta (
            role text PRIMARY KEY,
            built_at real NOT NULL DEFAULT 0,
            chunk_count integer NOT NULL DEFAULT 0,
            entity_count integer NOT NULL DEFAULT 0,
            edge_count integer NOT NULL DEFAULT 0
        );
        """
    )


def extract_entities(text: str) -> list[str]:
    """Pull the entities out of a piece of text."""
    if not text:
        return []
    found: dict[str, int] = {}

    for line in text.splitlines():
        line = line.strip().lstrip("#-* \t").strip()
        if not line:
            continue
        # Split on sentence boundaries so capitalized words across sentences don't merge
        sentences = re.split(r"[\.\?\!]+(?:\s+|$)", line)
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            for match in _ENTITY_RE.finditer(sentence):
                phrase = match.group(0).strip(" .,'&-")
                if not phrase or len(phrase) < 3:
                    continue
                words = phrase.split()
                if len(words) == 1:
                    word = words[0]
                    if word.lower() in _STOP_WORDS or len(word) < 3:
                        continue
                    # A single capitalised word is an entity, a lowercase one is not
                    # unless it is a strong signal word.
                    if not word[0].isupper() and word.lower() not in _SIGNAL_WORDS:
                        continue
                else:
                    if all(w.lower() in _STOP_WORDS for w in words):
                        continue
                key = phrase.lower()
                found[key] = found.get(key, 0) + 1

            for match in _MEASURE_RE.finditer(sentence):
                phrase = match.group(0).strip()
                key = phrase.lower()
                found[key] = found.get(key, 0) + 1

        for word in _SIGNAL_WORDS:
            if re.search(r"\b" + re.escape(word) + r"\w*", line, re.IGNORECASE):
                found[word] = found.get(word, 0) + 1

    return [name for name, _ in sorted(found.items(), key=lambda kv: -kv[1])]


def _chunks_of_role(conn: sqlite3.Connection, role: str) -> list[sqlite3.Row]:
    try:
        return conn.execute(
            "SELECT id, text FROM chunks WHERE source = ? ORDER BY id", (role,)
        ).fetchall()
    except sqlite3.Error:
        return []


def build_graph(role: str, text: str = "") -> dict:
    """Build the entity graph for a role from its chunk index."""
    from rag import get_rag_store

    store = get_rag_store()
    try:
        chunk_count = store.build_role_index(role, text)
    except Exception as exc:
        logger.warning("GraphRAG could not index role={}: {}", role, exc)
        chunk_count = 0

    conn = _connect()
    _ensure_schema(conn)

    conn.execute("DELETE FROM graph_entities WHERE role = ?", (role,))
    conn.execute("DELETE FROM graph_edges WHERE role = ?", (role,))
    conn.execute("DELETE FROM graph_chunks WHERE role = ?", (role,))

    chunks = _chunks_of_role(conn, role)
    if not chunks:
        # The chunk index is empty, fall back to the raw text.
        if text:
            from rag import _chunk_text

            pieces = _chunk_text(text, 900, 180)
            chunks = [
                {"id": i, "text": p} for i, p in enumerate(pieces)
            ]

    entity_weight: dict[str, float] = {}
    edges: dict[tuple[str, str], float] = {}
    chunk_links = 0

    for chunk in chunks:
        chunk_id = int(chunk["id"])
        chunk_text = str(chunk["text"] or "")
        entities = extract_entities(chunk_text)
        for name in entities:
            entity_weight[name] = entity_weight.get(name, 0) + 1.0
            conn.execute(
                "INSERT OR REPLACE INTO graph_chunks (role, chunk_id, entity, weight) "
                "VALUES (?,?,?,?)",
                (role, chunk_id, name, 1.0),
            )
            chunk_links += 1
        # Entities that appear in the same chunk are connected.
        for i, left in enumerate(entities):
            for right in entities[i + 1 : i + 9]:
                key = (left, right) if left < right else (right, left)
                edges[key] = edges.get(key, 0) + 1.0

    for name, weight in entity_weight.items():
        conn.execute(
            "INSERT OR REPLACE INTO graph_entities (role, name, kind, weight) VALUES (?,?,?,?)",
            (role, name, "measure" if any(c.isdigit() for c in name) else "term", weight),
        )
    for (source, target), weight in edges.items():
        conn.execute(
            "INSERT OR REPLACE INTO graph_edges (role, source, target, weight) VALUES (?,?,?,?)",
            (role, source, target, weight),
        )

    conn.execute(
        "INSERT OR REPLACE INTO graph_meta (role, built_at, chunk_count, entity_count, edge_count) "
        "VALUES (?,?,?,?,?)",
        (role, time.time(), len(chunks), len(entity_weight), len(edges)),
    )
    conn.commit()
    result = {
        "role": role,
        "chunks": len(chunks),
        "entities": len(entity_weight),
        "edges": len(edges),
        "links": chunk_links,
    }
    conn.close()
    return result


def stats(role: str) -> dict:
    """Counts of what is stored, for the knowledge base page."""
    conn = _connect()
    _ensure_schema(conn)
    row = conn.execute(
        "SELECT chunk_count, entity_count, edge_count, built_at FROM graph_meta WHERE role = ?",
        (role,),
    ).fetchone()
    try:
        chunk_total = conn.execute(
            "SELECT count(*) c FROM chunks WHERE source = ?", (role,)
        ).fetchone()["c"]
    except sqlite3.Error:
        chunk_total = 0
    try:
        entity_total = conn.execute(
            "SELECT count(*) c FROM graph_entities WHERE role = ?", (role,)
        ).fetchone()["c"]
        edge_total = conn.execute(
            "SELECT count(*) c FROM graph_edges WHERE role = ?", (role,)
        ).fetchone()["c"]
    except sqlite3.Error:
        entity_total = edge_total = 0
    conn.close()
    return {
        "role": role,
        "chunks": int(chunk_total or 0),
        "entities": int(entity_total or 0),
        "edges": int(edge_total or 0),
        "built_at": float(row["built_at"]) if row else 0,
        "has_graph": bool(row and row["built_at"] and (entity_total > 0 or chunk_total == 0)),
    }


def _tokens(text: str) -> set[str]:
    return {w for w in _WORD_RE.findall((text or "").lower()) if len(w) > 2 and w not in _STOP_WORDS}


def search(role: str, query: str, top_k: int = 6) -> list[dict]:
    """Graph aware retrieval: seeds, neighbours, then the chunks that hold them."""
    conn = _connect()
    _ensure_schema(conn)
    tokens = _tokens(query)

    seeds: list[tuple[str, float]] = []
    if tokens:
        for row in conn.execute(
            "SELECT name, weight FROM graph_entities WHERE role = ?", (role,)
        ).fetchall():
            name = str(row["name"])
            name_tokens = _tokens(name)
            if not name_tokens:
                continue
            overlap = len(name_tokens & tokens)
            if overlap:
                seeds.append((name, float(row["weight"]) + overlap))
    seeds.sort(key=lambda item: -item[1])
    seeds = seeds[:8]

    # Expand one hop over the edges.
    expanded: dict[str, float] = {}
    for name, score in seeds:
        expanded[name] = max(expanded.get(name, 0), score)
    for name, _ in seeds:
        for row in conn.execute(
            "SELECT target, weight FROM graph_edges WHERE role = ? AND source = ? "
            "UNION ALL SELECT source, weight FROM graph_edges WHERE role = ? AND target = ?",
            (role, name, role, name),
        ).fetchall():
            other = str(row[0])
            score = float(row[1]) * 0.4
            if other not in expanded or score > expanded[other]:
                expanded[other] = score

    try:
        chunk_rows = conn.execute(
            "SELECT id, text, source FROM chunks WHERE source = ? ORDER BY id", (role,)
        ).fetchall()
    except sqlite3.Error:
        chunk_rows = []

    # Pre-fetch all chunk-entity links for this role in one query
    chunk_entities: dict[int, list[tuple[str, float]]] = {}
    try:
        for link_row in conn.execute(
            "SELECT chunk_id, entity, weight FROM graph_chunks WHERE role = ?", (role,)
        ).fetchall():
            cid = int(link_row["chunk_id"])
            chunk_entities.setdefault(cid, []).append((str(link_row["entity"]), float(link_row["weight"])))
    except sqlite3.Error:
        pass

    conn.close()

    results: list[dict] = []
    for chunk in chunk_rows:
        chunk_id = int(chunk["id"])
        links = chunk_entities.get(chunk_id, [])
        graph_score = 0.0
        matched: list[str] = []
        for entity, weight in links:
            if entity in expanded:
                graph_score += expanded[entity] * weight
                matched.append(entity)
        chunk_tokens = _tokens(str(chunk["text"] or ""))
        word_score = len(chunk_tokens & tokens) / (len(tokens) or 1)
        score = graph_score + word_score * 2.0
        if score <= 0:
            continue
        results.append(
            {
                "chunk_id": chunk_id,
                "score": round(score, 4),
                "text": str(chunk["text"] or ""),
                "entities": sorted(matched)[:12],
                "words": round(word_score, 4),
            }
        )

    results.sort(key=lambda item: -item["score"])
    if results:
        return results[:top_k]

    # The graph found nothing, so fall back to plain full text search.
    try:
        from rag import query_role_chunks

        plain = query_role_chunks(role, query, top_k=top_k)
        return [
            {
                "chunk_id": 0,
                "score": 0.0,
                "text": item.get("text") or item.get("chunk") or "",
                "entities": [],
                "words": 0.0,
                "fallback": True,
            }
            for item in plain
        ]
    except Exception:
        return []


def top_entities(role: str, limit: int = 20) -> list[dict]:
    conn = _connect()
    _ensure_schema(conn)
    rows = conn.execute(
        "SELECT name, kind, weight FROM graph_entities WHERE role = ? ORDER BY weight DESC LIMIT ?",
        (role, limit),
    ).fetchall()
    conn.close()
    return [
        {"name": str(r["name"]), "kind": str(r["kind"]), "weight": float(r["weight"])}
        for r in rows
    ]
