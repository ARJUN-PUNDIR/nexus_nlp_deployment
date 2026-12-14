"""
SQLite Chat History Persistence for Nexus AI Web UI.
Stores UI conversation threads, per-turn node telemetry, terminal logs, HITL state,
and final Markdown outputs alongside LangGraph checkpoints inside nexus_memory.db.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage

from app.graph.workflow import graph

DB_PATH = "nexus_memory.db"
_DB_LOCK = threading.Lock()
_IGNORED_PREFIXES = ("test_", "live_bench_", "eval_")


def _ensure_client_id_column(conn: sqlite3.Connection) -> None:
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(ui_threads)").fetchall()}
    if "client_id" not in cols:
        conn.execute("ALTER TABLE ui_threads ADD COLUMN client_id TEXT NOT NULL DEFAULT ''")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ui_threads_client ON ui_threads(client_id, updated_at DESC);")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ui_threads (
            thread_id TEXT PRIMARY KEY,
            client_id TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL,
            research_mode TEXT NOT NULL DEFAULT 'direct',
            updated_at REAL NOT NULL,
            turns_json TEXT NOT NULL DEFAULT '[]'
        )
        """
    )
    _ensure_client_id_column(conn)
    return conn


def _is_ignored_thread(thread_id: str) -> bool:
    low = (thread_id or "").lower()
    return any(low.startswith(prefix) for prefix in _IGNORED_PREFIXES)


def _derive_title(query: str) -> str:
    clean = " ".join((query or "New Chat").strip().split())
    return clean[:52] + ("..." if len(clean) > 52 else "")


def save_turn_record(
    thread_id: str,
    turn_record: dict[str, Any],
    is_resume: bool = False,
    client_id: str = "",
) -> None:
    """Inserts a new turn or updates an existing/interrupted turn scoped to client_id."""
    if not thread_id or _is_ignored_thread(thread_id):
        return

    now = time.time()
    mode = str(turn_record.get("mode") or "direct").lower()
    clean_cid = (client_id or "").strip()

    with _DB_LOCK:
        with _connect() as conn:
            row = conn.execute(
                "SELECT client_id, title, turns_json FROM ui_threads WHERE thread_id = ?",
                (thread_id,),
            ).fetchone()

            if row:
                owner = (row["client_id"] or "").strip()
                if owner and clean_cid and owner != clean_cid:
                    return
                turns = json.loads(row["turns_json"] or "[]")
                title = row["title"]
                if turns and (is_resume or turns[-1].get("turn_id") == turn_record.get("turn_id")):
                    turns[-1] = turn_record
                else:
                    turns.append(turn_record)
                effective_cid = owner or clean_cid
            else:
                title = _derive_title(str(turn_record.get("query", "")))
                turns = [turn_record]
                effective_cid = clean_cid

            conn.execute(
                """
                INSERT INTO ui_threads (thread_id, client_id, title, research_mode, updated_at, turns_json)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(thread_id) DO UPDATE SET
                    client_id = COALESCE(NULLIF(ui_threads.client_id, ''), excluded.client_id),
                    research_mode = excluded.research_mode,
                    updated_at = excluded.updated_at,
                    turns_json = excluded.turns_json
                """,
                (thread_id, effective_cid, title, mode, now, json.dumps(turns)),
            )
            conn.commit()


def get_last_turn_record(thread_id: str, client_id: str = "") -> dict[str, Any] | None:
    """Returns the latest saved turn dictionary for resuming an interrupted turn."""
    if not thread_id or _is_ignored_thread(thread_id):
        return None
    clean_cid = (client_id or "").strip()
    with _DB_LOCK:
        with _connect() as conn:
            row = conn.execute(
                "SELECT turns_json FROM ui_threads WHERE thread_id = ? AND client_id = ?",
                (thread_id, clean_cid),
            ).fetchone()
            if not row:
                return None
            turns = json.loads(row["turns_json"] or "[]")
            return turns[-1] if turns else None


def list_threads(limit: int = 40, client_id: str = "") -> list[dict[str, Any]]:
    """Lists user conversation threads for client_id sorted newest-first."""
    clean_cid = (client_id or "").strip()
    with _DB_LOCK:
        with _connect() as conn:
            rows = conn.execute(
                """
                SELECT thread_id, title, research_mode, updated_at, turns_json
                FROM ui_threads
                WHERE client_id = ?
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (clean_cid, limit),
            ).fetchall()

    results = []
    for row in rows:
        tid = row["thread_id"]
        if _is_ignored_thread(tid):
            continue
        turns = json.loads(row["turns_json"] or "[]")
        results.append({
            "thread_id": tid,
            "title": row["title"],
            "research_mode": row["research_mode"],
            "updated_at": row["updated_at"],
            "turn_count": len(turns),
        })
    return results


def get_thread_detail(thread_id: str, client_id: str = "") -> dict[str, Any] | None:
    """Returns full conversation turns scoped to client_id."""
    clean_cid = (client_id or "").strip()
    with _DB_LOCK:
        with _connect() as conn:
            row = conn.execute(
                "SELECT thread_id, client_id, title, research_mode, updated_at, turns_json FROM ui_threads WHERE thread_id = ?",
                (thread_id,),
            ).fetchone()

    if row:
        if (row["client_id"] or "").strip() != clean_cid:
            return None
        return {
            "thread_id": row["thread_id"],
            "title": row["title"],
            "research_mode": row["research_mode"],
            "updated_at": row["updated_at"],
            "turns": json.loads(row["turns_json"] or "[]"),
        }

    # Fallback reconstruct from LangGraph checkpoint state only for unscoped CLI/REST calls
    if clean_cid:
        return None
    try:
        snap = graph.get_state({"configurable": {"thread_id": thread_id}})
        if not snap or not snap.values:
            return None
        vals = snap.values
        msgs = vals.get("messages") or []
        turns = []
        pending_q = None
        for msg in msgs:
            if isinstance(msg, HumanMessage):
                pending_q = str(msg.content)
            elif isinstance(msg, AIMessage) and pending_q is not None:
                turns.append({
                    "query": pending_q,
                    "mode": str(vals.get("research_mode") or "direct"),
                    "nodes": [],
                    "logs": [],
                    "interrupt": None,
                    "final_output": {
                        "report_title": pending_q,
                        "content": str(msg.content),
                        "sources": [],
                        "sources_count": 0,
                        "research_mode": str(vals.get("research_mode") or "direct"),
                        "loops_executed": vals.get("search_loop_count", 0),
                        "elapsed_s": 0.0,
                    },
                })
                pending_q = None
        if not turns:
            return None
        return {
            "thread_id": thread_id,
            "title": _derive_title(turns[0]["query"]),
            "research_mode": str(vals.get("research_mode") or "direct"),
            "updated_at": time.time(),
            "turns": turns,
        }
    except Exception:
        return None


def delete_thread(thread_id: str, client_id: str = "") -> bool:
    """Deletes a conversation thread owned by client_id from UI history and LangGraph checkpoints."""
    clean_cid = (client_id or "").strip()
    with _DB_LOCK:
        with _connect() as conn:
            cur = conn.execute(
                "DELETE FROM ui_threads WHERE thread_id = ? AND client_id = ?",
                (thread_id, clean_cid),
            )
            if cur.rowcount > 0:
                try:
                    conn.execute("DELETE FROM checkpoints WHERE thread_id = ?", (thread_id,))
                    conn.execute("DELETE FROM writes WHERE thread_id = ?", (thread_id,))
                except sqlite3.OperationalError:
                    pass
            conn.commit()
            return cur.rowcount > 0
