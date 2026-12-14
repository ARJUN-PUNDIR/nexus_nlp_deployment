"""
Real-time Server-Sent Events (SSE) execution bridge for Nexus AI LangGraph workflows.
Streams live node activations, router sector decisions, terminal logs, native HITL interrupts,
and final reports to the web UI without blocking FastAPI's async event loop.
"""

from __future__ import annotations

import asyncio
import json
import queue
import sys
import threading
import time
from typing import Any, AsyncGenerator

from langchain_core.messages import HumanMessage
from langgraph.types import Command

from app.api.chat_history import get_last_turn_record, save_turn_record
from app.config.model_factory import (
    PROVIDER_DEFAULT_MODELS,
    get_llm,
    reset_request_llm,
    set_request_llm,
    validate_provider_request,
)
from app.config.settings import LLM_MODEL_NAME, LLM_PROVIDER
from app.graph.workflow import graph


_TEE_LOCK = threading.Lock()
_THREAD_SINKS: dict[int, tuple[queue.Queue, list[str]]] = {}
_ORIGINAL_STDOUT = None


class _ThreadStdoutRouter:
    """Forwards stdout to the underlying stream while teeing worker-thread lines into SSE queues."""

    def __init__(self, wrapped):
        self._wrapped = wrapped

    def write(self, data: str) -> int:
        res = self._wrapped.write(data)
        tid = threading.get_ident()
        with _TEE_LOCK:
            sink = _THREAD_SINKS.get(tid)
        if sink is not None and data:
            ev_queue, buf = sink
            buf.append(data)
            joined = "".join(buf)
            if "\n" in joined:
                lines = joined.split("\n")
                buf[:] = [lines.pop()] if lines[-1] else []
                for line in lines:
                    clean = line.rstrip("\r")
                    if clean.strip():
                        _emit_stdout_events(ev_queue, clean)
        return res

    def flush(self) -> None:
        self._wrapped.flush()

    def __getattr__(self, item: str) -> Any:
        return getattr(self._wrapped, item)


_ROUTER_RULES = (
    ("Decision: DOC required", "DOC", "rag_searcher", {"decision": "DOC", "target": "rag_searcher", "web_calls": 0}),
    ("Decision: HYBRID required", "HYBRID", "planner", {"decision": "HYBRID", "target": "planner"}),
    ("Decision: WEB required", "WEB", "planner", {"decision": "WEB", "target": "planner"}),
    ("Decision: DIRECT answer sufficient", "DIRECT", "direct_responder", {"decision": "DIRECT", "target": "direct_responder", "web_calls": 0}),
    ("Router warning", "WEB", "planner", {"decision": "WEB (fallback)", "target": "planner"}),
)


def _emit_stdout_events(ev_queue: queue.Queue, clean_line: str) -> None:
    """Emits raw log lines plus immediate pre-completion router sector transitions."""
    ev_queue.put({"type": "log", "line": clean_line, "ts": round(time.time(), 3)})

    if "[ROUTER: LLM] Analyzing intent for:" in clean_line:
        ev_queue.put({"type": "node_start", "node": "route_query", "label": "4-Way Intent Router"})
        return

    for marker, mode, target, output_info in _ROUTER_RULES:
        if marker in clean_line:
            ev_queue.put({"type": "route_decision", "mode": mode, "target": target, "detail": clean_line.strip()})
            ev_queue.put({"type": "node_complete", "node": "route_query", "output": output_info})
            return

    if "[ROUTER: Reflection] Context INCOMPLETE" in clean_line:
        ev_queue.put({"type": "reflection_loop", "action": "re_search", "detail": clean_line.strip()})
    elif "[ROUTER: Reflection] Quality criteria met" in clean_line:
        ev_queue.put({"type": "reflection_loop", "action": "writer", "detail": clean_line.strip()})


def _register_sink(tid: int, ev_queue: queue.Queue) -> None:
    global _ORIGINAL_STDOUT
    with _TEE_LOCK:
        if not _THREAD_SINKS:
            _ORIGINAL_STDOUT = sys.stdout
            sys.stdout = _ThreadStdoutRouter(_ORIGINAL_STDOUT)  # type: ignore[assignment]
        _THREAD_SINKS[tid] = (ev_queue, [])


def _unregister_sink(tid: int) -> None:
    global _ORIGINAL_STDOUT
    with _TEE_LOCK:
        sink = _THREAD_SINKS.pop(tid, None)
        if sink is not None:
            ev_queue, buf = sink
            rem = "".join(buf).strip()
            if rem:
                _emit_stdout_events(ev_queue, rem)
        if not _THREAD_SINKS and _ORIGINAL_STDOUT is not None:
            sys.stdout = _ORIGINAL_STDOUT
            _ORIGINAL_STDOUT = None


def _normalize_node(name: str) -> str:
    return "planner" if name == "hybrid_planner" else name


def _format_source_item(item: dict[str, Any]) -> dict[str, str]:
    raw_content = str(item.get("content", "")).strip()
    snippet = raw_content[:200] + ("..." if len(raw_content) > 200 else "")
    return {
        "title": str(item.get("title", "Source")),
        "url": str(item.get("url", "")),
        "source_type": str(item.get("source_type", "web")),
        "snippet": snippet,
    }


def _summarize_node_output(norm_node: str, raw_name: str, node_output: Any, prev_source_count: int) -> tuple[dict[str, Any], int]:
    if not isinstance(node_output, dict):
        return {}, prev_source_count

    summary: dict[str, Any] = {}
    new_count = prev_source_count

    if norm_node == "planner":
        summary["queries"] = list(node_output.get("search_queries", []))
        summary["research_mode"] = node_output.get("research_mode", "hybrid" if raw_name == "hybrid_planner" else "web")
        summary["loop_count"] = node_output.get("search_loop_count", 0)
    elif norm_node == "plan_approval":
        qs = list(node_output.get("search_queries", []))
        summary["approved_queries"] = qs
        summary["decision"] = "cancelled" if not qs else "approved"
    elif norm_node in ("searcher", "rag_searcher"):
        results = list(node_output.get("search_results", []))
        new_count = len(results)
        added = results[prev_source_count:] if prev_source_count <= len(results) else results
        summary["total_sources"] = new_count
        summary["added_count"] = len(added)
        summary["sources_preview"] = [_format_source_item(item) for item in added[:6]]
    elif norm_node == "reflection":
        refl = node_output.get("reflection") or {}
        loop_n = node_output.get("search_loop_count", 1)
        is_suff = bool(refl.get("is_sufficient", True))
        summary["loop_count"] = loop_n
        summary["is_sufficient"] = is_suff
        summary["status"] = "COMPLETE" if is_suff else "INCOMPLETE"
        summary["critique"] = refl.get("critique", "")
        summary["supplementary_queries"] = [] if is_suff or loop_n >= 2 else list(node_output.get("search_queries", []))
        summary["next_node"] = "searcher" if (not is_suff and loop_n < 2) else "writer"
    elif norm_node in ("writer", "direct_responder"):
        rep = node_output.get("report") or {}
        summary["report_title"] = rep.get("title", "")
        summary["content_chars"] = len(rep.get("content", ""))
        mem_summary = str(node_output.get("summary", "") or "").strip()
        summary["memory_summary"] = mem_summary

    return summary, new_count


class _RecordingQueue:
    """Forwards SSE events to the stream queue while maintaining persistent turn history."""

    def __init__(self, inner: queue.Queue, turn_record: dict[str, Any]):
        self._inner = inner
        self._turn = turn_record

    def put(self, ev: dict[str, Any]) -> None:
        etype = ev.get("type")
        if etype == "log":
            self._turn.setdefault("logs", []).append(ev.get("line", ""))
        elif etype == "route_decision":
            self._turn["mode"] = str(ev.get("mode", "DIRECT")).lower()
            self._turn.setdefault("nodes", []).append({
                "node": "route_query",
                "output": {"decision": ev.get("mode"), "target": ev.get("target")},
            })
        elif etype == "node_complete" and ev.get("node") != "route_query":
            self._turn.setdefault("nodes", []).append({
                "node": ev.get("node"),
                "output": ev.get("output") or {},
            })
        elif etype == "interrupt":
            self._turn["interrupt"] = {
                "query": ev.get("query", ""),
                "search_queries": ev.get("search_queries", []),
            }
        elif etype == "final_output":
            self._turn["interrupt"] = None
            self._turn["mode"] = str(ev.get("research_mode") or self._turn.get("mode", "direct")).lower()
            self._turn["final_output"] = {
                "report_title": ev.get("report_title", ""),
                "content": ev.get("content", ""),
                "sources": ev.get("sources", []),
                "sources_count": ev.get("sources_count", 0),
                "research_mode": ev.get("research_mode", "direct"),
                "loops_executed": ev.get("loops_executed", 0),
                "elapsed_s": ev.get("elapsed_s", 0.0),
            }
        elif etype == "error":
            self._turn["error"] = ev.get("message", "Execution error")
        self._inner.put(ev)


def _worker_run(
    graph_input: Any,
    thread_id: str,
    query_label: str,
    ev_queue: queue.Queue,
    is_resume: bool,
    provider: str | None = None,
    model_name: str | None = None,
    api_key: str | None = None,
    client_id: str = "",
) -> None:
    tid = threading.get_ident()
    turn_record: dict[str, Any]
    if is_resume:
        existing = get_last_turn_record(thread_id, client_id=client_id)
        turn_record = existing if existing is not None else {
            "turn_id": f"t_{int(time.time() * 1000)}",
            "query": query_label,
            "mode": "web",
            "nodes": [],
            "logs": [],
            "interrupt": None,
            "final_output": None,
        }
        turn_record["interrupt"] = None
    else:
        turn_record = {
            "turn_id": f"t_{int(time.time() * 1000)}",
            "query": query_label,
            "mode": "direct",
            "nodes": [],
            "logs": [],
            "interrupt": None,
            "final_output": None,
        }

    rec_queue = _RecordingQueue(ev_queue, turn_record)
    _register_sink(tid, rec_queue)  # type: ignore[arg-type]
    t0 = time.perf_counter()
    config = {"configurable": {"thread_id": thread_id}}
    prev_source_count = 0
    interrupted = False
    llm_token = None

    if is_resume:
        try:
            snap = graph.get_state(config)
            if snap and snap.values:
                prev_source_count = len(snap.values.get("search_results") or [])
        except Exception:
            prev_source_count = 0

    try:
        prov, effective_key = validate_provider_request(provider, api_key)
        default_model = PROVIDER_DEFAULT_MODELS.get(prov, (LLM_MODEL_NAME, None))[0]
        active_model = (model_name or "").strip() or (LLM_MODEL_NAME if prov == LLM_PROVIDER.lower().strip() else default_model)
        custom_override = (
            prov != LLM_PROVIDER.lower().strip()
            or bool((api_key or "").strip())
            or bool((model_name or "").strip())
        )
        if custom_override:
            llm_token = set_request_llm(get_llm(provider=prov, model_name=active_model, api_key=effective_key))

        rec_queue.put({
            "type": "run_start",
            "thread_id": thread_id,
            "query": query_label,
            "is_resume": is_resume,
            "llm_provider": prov,
            "llm_model": active_model,
        })

        for mode, payload in graph.stream(graph_input, config=config, stream_mode=["updates", "debug"]):
            if mode == "debug" and isinstance(payload, dict):
                if payload.get("type") == "task":
                    raw_node = (payload.get("payload") or {}).get("name", "")
                    if raw_node and raw_node not in ("__start__", "__end__"):
                        norm = _normalize_node(raw_node)
                        rec_queue.put({"type": "node_start", "node": norm, "raw_node": raw_node})
            elif mode == "updates" and isinstance(payload, dict):
                if "__interrupt__" in payload:
                    interrupted = True
                    intr = payload["__interrupt__"][0]
                    val = getattr(intr, "value", {}) or {}
                    rec_queue.put({
                        "type": "interrupt",
                        "thread_id": thread_id,
                        "query": val.get("query", query_label),
                        "search_queries": list(val.get("search_queries", [])),
                    })
                    break

                for raw_name, node_output in payload.items():
                    if raw_name in ("__start__", "__end__"):
                        continue
                    norm = _normalize_node(raw_name)
                    summary, prev_source_count = _summarize_node_output(
                        norm, raw_name, node_output, prev_source_count
                    )
                    rec_queue.put({
                        "type": "node_complete",
                        "node": norm,
                        "raw_node": raw_name,
                        "output": summary,
                    })

        if not interrupted:
            snap = graph.get_state(config)
            values = snap.values if snap and snap.values else {}
            report = values.get("report") or {}
            all_sources = [_format_source_item(s) for s in (values.get("search_results") or [])]
            rec_queue.put({
                "type": "final_output",
                "thread_id": thread_id,
                "report_title": report.get("title", query_label or "Research Output"),
                "content": report.get("content", "No output content generated."),
                "sources": all_sources,
                "sources_count": len(all_sources),
                "research_mode": values.get("research_mode", "direct"),
                "loops_executed": values.get("search_loop_count", 0),
                "elapsed_s": round(time.perf_counter() - t0, 2),
            })
    except Exception as exc:
        rec_queue.put({"type": "error", "message": str(exc)})
    finally:
        if llm_token is not None:
            reset_request_llm(llm_token)
        _unregister_sink(tid)
        try:
            save_turn_record(thread_id, turn_record, is_resume=is_resume, client_id=client_id)
        except Exception:
            pass
        ev_queue.put({"type": "done", "interrupted": interrupted})


async def stream_research_sse(
    query: str | None,
    thread_id: str,
    resume_payload: dict[str, Any] | None = None,
    provider: str | None = None,
    model_name: str | None = None,
    api_key: str | None = None,
    client_id: str = "",
) -> AsyncGenerator[str, None]:
    """Async generator yielding Server-Sent Events lines (`data: {...}\n\n`)."""
    ev_queue: queue.Queue = queue.Queue()
    is_resume = resume_payload is not None

    if is_resume:
        graph_input: Any = Command(resume=resume_payload)
        label = "Resumed Research"
    else:
        clean_q = (query or "").strip()
        graph_input = {
            "research_query": clean_q,
            "messages": [HumanMessage(content=clean_q)],
            "search_results": [],
        }
        label = clean_q

    worker = threading.Thread(
        target=_worker_run,
        args=(graph_input, thread_id, label, ev_queue, is_resume, provider, model_name, api_key, client_id),
        daemon=True,
    )
    worker.start()

    while True:
        try:
            event = await asyncio.to_thread(ev_queue.get, True, 0.1)
            yield f"data: {json.dumps(event)}\n\n"
            if event.get("type") == "done":
                break
        except queue.Empty:
            if not worker.is_alive() and ev_queue.empty():
                yield f"data: {json.dumps({'type': 'done', 'interrupted': False})}\n\n"
                break
