"""core/mcp/gateway.py — Central FastMCP 4 AI Tool & API Connectivity Gateway.

Provides ONE unified, modular FastMCP 4 gateway for AYAT:
  - Modular domain FastMCP sub-servers mounted under namespaces:
      * core     — terminal, smart home, news, health, observability
      * memory   — memory_facade retrieval & gated personal memory mutations
      * browser  — browser_control & safe web fetch
      * agents   — ORIN task engine, specialist roster, brain routing & tests
      * actions  — auto-registered enabled tools from ActionRegistry
      * plugins  — auto-registered enabled tools from PluginRegistry
      * ext      — live bridged tools from core.mcp.client_manager
  - Single unified tool registry resolving both namespaced FastMCP IDs
    (e.g. ``memory_recall``) and canonical legacy aliases (``recall_memory``).
  - FastMCP 4 Middleware enforcing authentication, agent RBAC/scope isolation
    (blocking web-facing agents from private memory), fail-closed two-step
    args-bound approvals, timeouts, bounded retries, telemetry, and audit logs.
  - Async task execution tracking with live progress streaming and cancellation.
"""
from __future__ import annotations

import asyncio
import contextvars
import hashlib
import inspect
import json
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.tools import FunctionTool, Tool

from core.desktop_services import log_event, redact_secrets
from core.paths import data_dir

try:
    from core.backend_intelligence import record_trace
except Exception:  # pragma: no cover
    def record_trace(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        return {}

try:
    from core.event_bus import publish as publish_event
except Exception:  # pragma: no cover
    def publish_event(*_args: Any, **_kwargs: Any) -> None:
        return None


_WEB_ROLES = frozenset({"researcher", "web", "browser"})
_READ_ONLY_ROLES = frozenset({"monitor", "observer", "readonly"})
_RISK_VERBS = (
    "delete", "remove", "wipe", "shutdown", "restart", "format",
    "exec", "shell", "terminal", "write", "unlock", "disarm", "install",
    "rollback", "revoke", "emergency_stop",
)
_APPROVAL_TTL_SEC = 600.0
_TRANSIENT_HINTS = ("timeout", "temporar", "429", "502", "503", "504", "connection reset", "try again")


@dataclass
class GatewayCallContext:
    """Per-request execution context propagated through ContextVar."""

    actor: str = "owner"
    agent_role: str = "owner"
    authenticated: bool = False
    approval_id: str = ""
    max_retries: int = 1
    timeout_s: float = 45.0
    run_id: str = ""
    trace_id: str = ""
    source: str = "internal"


_CALL_CTX: contextvars.ContextVar[GatewayCallContext] = contextvars.ContextVar(
    "ayat_gateway_call_ctx",
    default=GatewayCallContext(),
)


@dataclass
class ToolSpec:
    """Unified tool registry metadata shared across FastMCP and AI brains."""

    gateway_name: str
    alias: str
    domain: str
    description: str
    parameters: dict[str, Any]
    sensitive: bool = False
    retryable: bool = True
    tags: tuple[str, ...] = ()
    source: str = "gateway"
    timeout_s: float = 45.0
    requires_private_memory_role: bool = False


@dataclass
class ApprovalRecord:
    """Server-owned two-step approval bound to exact tool + args digest."""

    approval_id: str
    tool_name: str
    args_hash: str
    args_preview: str
    actor: str
    agent_role: str
    reason: str
    status: str = "PENDING"  # PENDING | APPROVED | REJECTED | CONSUMED | EXPIRED
    created_at: float = field(default_factory=time.time)
    decided_at: float = 0.0
    decided_by: str = ""


@dataclass
class GatewayTaskRun:
    """Tracked asynchronous gateway tool execution with cancellation & progress."""

    run_id: str
    tool_name: str
    domain: str
    actor: str
    agent_role: str
    trace_id: str
    status: str = "queued"  # queued | running | completed | failed | cancelled | awaiting_approval
    progress: float = 0.0
    progress_message: str = "Queued"
    created_at: float = field(default_factory=time.time)
    started_at: float = 0.0
    finished_at: float = 0.0
    duration_ms: float = 0.0
    retries: int = 0
    result: Any = None
    error: str = ""
    approval_id: str = ""
    task: asyncio.Task[Any] | None = field(default=None, repr=False)


def _args_digest(tool_name: str, args: dict[str, Any] | None) -> str:
    clean = {k: v for k, v in (args or {}).items() if k not in ("approved", "approval_id")}
    encoded = json.dumps({"tool": tool_name, "args": clean}, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _safe_preview(data: Any, limit: int = 240) -> str:
    try:
        raw = json.dumps(data, sort_keys=True, default=str) if not isinstance(data, str) else data
    except Exception:
        raw = str(data)
    return redact_secrets(raw)[:limit]


def _normalize_schema(params: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(params, dict):
        return {"type": "object", "properties": {}}
    out = dict(params)
    out.setdefault("type", "object")
    props = out.get("properties")
    if isinstance(props, dict):
        clean_props: dict[str, Any] = {}
        for k, v in props.items():
            if isinstance(v, dict):
                clean_props[str(k)] = dict(v)
            else:
                clean_props[str(k)] = {"type": "string"}
        out["properties"] = clean_props
    else:
        out["properties"] = {}
    return out


def _is_transient_error(exc: BaseException) -> bool:
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError, ConnectionError, OSError)):
        return True
    msg = str(exc).lower()
    return any(h in msg for h in _TRANSIENT_HINTS)


def _classify_sensitivity(name: str, domain: str, args: dict[str, Any] | None, spec: ToolSpec | None) -> tuple[bool, str]:
    """Return (needs_approval, reason) enforcing fail-closed sensitive policy."""
    lname = name.lower()
    if domain == "core" and lname.endswith("terminal_exec"):
        cmd = str((args or {}).get("command") or "")
        from core.desktop_services import _DESTRUCTIVE_RE
        if _DESTRUCTIVE_RE.search(cmd) or any(tok in cmd.lower() for tok in ("invoke-", "iex", "set-executionpolicy", "shutdown")):
            return True, "Privileged or destructive terminal command requires owner approval."
        return False, ""
    if domain == "core" and lname.endswith("smart_home_control"):
        from core.smart_home import SENSITIVE_DOMAINS_OR_ACTIONS
        entity_id = str((args or {}).get("entity_id") or "")
        service = str((args or {}).get("service") or "")
        dom = entity_id.split(".")[0] if "." in entity_id else "switch"
        if (dom, service) in SENSITIVE_DOMAINS_OR_ACTIONS:
            return True, f"Smart home sensitive action {dom}.{service} requires owner approval."
        return False, ""
    if domain == "memory" and any(lname.endswith(s) for s in ("write_personal", "correct_personal", "delete_personal")):
        return True, "Personal memory mutation requires explicit owner approval."
    if domain == "ext" and lname.endswith("server_call"):
        target_tool = str((args or {}).get("tool_name") or "").lower()
        if any(tok in target_tool for tok in _RISK_VERBS):
            return True, f"External MCP tool {target_tool!r} requires explicit owner approval."
        return False, ""
    if spec and spec.sensitive:
        return True, f"Tool {name!r} is marked sensitive and requires explicit owner approval."
    if any(tok in lname for tok in ("delete", "remove", "wipe", "shutdown", "restart", "format")):
        return True, f"Potentially destructive tool {name!r} requires explicit owner approval."
    return False, ""


class AyatGatewayMiddleware(Middleware):
    """FastMCP 4 middleware for auth, RBAC scope isolation, fail-closed approvals, retries, and observability."""

    def __init__(self, gateway: "AyatFastMcpGateway") -> None:
        self.gateway = gateway

    async def on_list_tools(
        self,
        context: MiddlewareContext[Any],
        call_next: Callable[[MiddlewareContext[Any]], Any],
    ) -> Sequence[Tool]:
        ctx = _CALL_CTX.get()
        if not ctx.authenticated:
            raise ToolError("Unauthorized: missing or invalid AYAT gateway authentication context.")
        tools = list(await call_next(context))
        role = (ctx.agent_role or "owner").strip().lower()
        if role in _WEB_ROLES:
            filtered: list[Tool] = []
            for t in tools:
                spec = self.gateway.resolve_spec(t.name)
                if spec and (spec.domain == "memory" or spec.requires_private_memory_role or spec.sensitive):
                    continue
                if "memory" in t.name.lower() or "terminal" in t.name.lower():
                    continue
                filtered.append(t)
            return filtered
        return tools

    async def on_call_tool(
        self,
        context: MiddlewareContext[Any],
        call_next: Callable[[MiddlewareContext[Any]], Any],
    ) -> Any:
        msg = context.message
        raw_name = str(getattr(msg, "name", "") or "")
        args = dict(getattr(msg, "arguments", None) or {})
        ctx = _CALL_CTX.get()

        if not ctx.authenticated:
            self.gateway._record_metric(raw_name, "auth", False, 0.0, "Unauthorized")
            raise ToolError("Unauthorized: AYAT gateway calls require authenticated context.")

        spec = self.gateway.resolve_spec(raw_name)
        canonical = spec.gateway_name if spec else raw_name
        domain = spec.domain if spec else (raw_name.split("_", 1)[0] if "_" in raw_name else "gateway")
        role = (ctx.agent_role or "owner").strip().lower()

        if role in _WEB_ROLES and (
            domain == "memory"
            or (spec and (spec.requires_private_memory_role or spec.sensitive))
            or "recall_memory" in canonical
            or "terminal" in canonical
        ):
            self.gateway._record_metric(canonical, domain, False, 0.0, "Forbidden for web agent")
            raise ToolError(f"Scope denied: agent role {role!r} cannot invoke {canonical!r}.")

        if role in _READ_ONLY_ROLES and spec and spec.sensitive:
            self.gateway._record_metric(canonical, domain, False, 0.0, "Forbidden for read-only agent")
            raise ToolError(f"Scope denied: read-only role {role!r} cannot invoke sensitive tool {canonical!r}.")

        # Never honor an arbitrary client-supplied `approved: true` without a verified server approval_id.
        clean_args = {k: v for k, v in args.items() if k not in ("approved", "approval_id")}
        needs_approval, reason = _classify_sensitivity(canonical, domain, clean_args, spec)
        provided_approval = str(ctx.approval_id or args.get("approval_id") or "").strip()

        if needs_approval:
            digest = _args_digest(canonical, clean_args)
            ok_approve, approve_note = self.gateway._consume_approval(provided_approval, canonical, digest)
            if not ok_approve:
                pending = self.gateway.create_pending_approval(
                    tool_name=canonical,
                    args=clean_args,
                    actor=ctx.actor,
                    agent_role=role,
                    reason=approve_note or reason,
                )
                self.gateway._record_metric(canonical, domain, False, 0.0, f"APPROVAL_REQUIRED:{pending.approval_id}")
                raise ToolError(
                    json.dumps(
                        {
                            "ok": False,
                            "status": "APPROVAL_REQUIRED",
                            "approval_id": pending.approval_id,
                            "tool": canonical,
                            "error": approve_note or reason,
                        }
                    )
                )
            # Mark downstream adapters that this exact server-approved invocation passed gateway policy.
            clean_args["_gateway_approved"] = True

        # Strip unverified `approved` from external calls, injecting only server-validated approval state.
        if isinstance(getattr(msg, "arguments", None), dict):
            msg.arguments = {
                **clean_args,
                **({"approved": True} if needs_approval else {}),
            }
            msg.arguments.pop("_gateway_approved", None)

        timeout_s = float(ctx.timeout_s or (spec.timeout_s if spec else 45.0))
        max_retries = max(0, min(3, int(ctx.max_retries if (spec is None or spec.retryable) else 0)))
        trace_id = ctx.trace_id or uuid.uuid4().hex[:12]

        fctx: Context | None = getattr(context, "fastmcp_context", None)
        last_exc: Exception | None = None
        t0 = time.perf_counter()

        for attempt in range(max_retries + 1):
            try:
                if fctx is not None:
                    try:
                        await fctx.report_progress(progress=attempt, total=max_retries + 1, message=f"Executing {canonical}")
                    except Exception:
                        pass
                res = await asyncio.wait_for(call_next(context), timeout=timeout_s)
                dur = (time.perf_counter() - t0) * 1000.0
                self.gateway._record_metric(canonical, domain, True, dur, "", retries=attempt, trace_id=trace_id, args=clean_args)
                return res
            except asyncio.CancelledError:
                dur = (time.perf_counter() - t0) * 1000.0
                self.gateway._record_metric(canonical, domain, False, dur, "Cancelled", retries=attempt, trace_id=trace_id, args=clean_args)
                raise
            except Exception as exc:
                last_exc = exc
                if attempt < max_retries and _is_transient_error(exc):
                    await asyncio.sleep(0.15 * (2 ** attempt))
                    continue
                dur = (time.perf_counter() - t0) * 1000.0
                err_txt = redact_secrets(f"{type(exc).__name__}: {exc}")[:300]
                self.gateway._record_metric(canonical, domain, False, dur, err_txt, retries=attempt, trace_id=trace_id, args=clean_args)
                raise ToolError(err_txt) from exc

        raise ToolError(redact_secrets(str(last_exc or "Gateway call failed")))


class AyatFastMcpGateway:
    """Central FastMCP 4 gateway unifying AYAT's tools, agents, brains, memory, and MCPs."""

    def __init__(self) -> None:
        self.root = FastMCP(
            name="AYAT Gateway",
            version="4.2.7",
            instructions=(
                "AYAT Personal AI Operating System Central Gateway (created by Tarik Islam). "
                "Routes core OS tools, memory, browser, specialist agents/tasks, actions, plugins, "
                "and external MCP servers through unified auth, RBAC, approval gates, and observability."
            ),
            mask_error_details=False,
        )
        self.subservers: dict[str, FastMCP] = {
            "core": FastMCP("ayat-core-os", mask_error_details=False),
            "memory": FastMCP("ayat-memory", mask_error_details=False),
            "browser": FastMCP("ayat-browser", mask_error_details=False),
            "agents": FastMCP("ayat-agents-tasks", mask_error_details=False),
            "actions": FastMCP("ayat-actions", mask_error_details=False),
            "plugins": FastMCP("ayat-plugins", mask_error_details=False),
            "ext": FastMCP("ayat-external-mcp", mask_error_details=False),
        }
        self._specs: dict[str, ToolSpec] = {}
        self._aliases: dict[str, str] = {}
        self._approvals: dict[str, ApprovalRecord] = {}
        self._runs: dict[str, GatewayTaskRun] = {}
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self._metrics: dict[str, Any] = {
            "calls_total": 0,
            "calls_ok": 0,
            "calls_failed": 0,
            "retries_total": 0,
            "approvals_requested": 0,
            "approvals_granted": 0,
            "cancellations": 0,
            "by_domain": {},
            "by_tool": {},
            "recent_logs": [],
        }
        self._action_registry = None
        self._plugin_registry = None
        self._initialized = False

    def initialize(self, *, force_refresh: bool = False) -> dict[str, Any]:
        """Discover eligible capabilities once and mount modular FastMCP servers."""
        if self._initialized and not force_refresh:
            return self.health_snapshot()

        if force_refresh:
            self.subservers["actions"] = FastMCP("ayat-actions", mask_error_details=False)
            self.subservers["plugins"] = FastMCP("ayat-plugins", mask_error_details=False)
            self.subservers["ext"] = FastMCP("ayat-external-mcp", mask_error_details=False)
            self._specs.clear()
            self._aliases.clear()

        if not self._initialized:
            self._register_core_tools()
            self._register_memory_tools()
            self._register_browser_tools()
            self._register_agent_tools()
            self._register_external_mcp_tools()
            self._auto_register_actions_and_plugins()

            self.root.add_middleware(AyatGatewayMiddleware(self))
            for ns, srv in self.subservers.items():
                self.root.mount(srv, namespace=ns)
            self._initialized = True
        else:
            # Refresh dynamic registries cleanly.
            self._register_core_tools()
            self._register_memory_tools()
            self._register_browser_tools()
            self._register_agent_tools()
            self._register_external_mcp_tools()
            self._auto_register_actions_and_plugins()
            self.root.mount(self.subservers["actions"], namespace="actions")
            self.root.mount(self.subservers["plugins"], namespace="plugins")
            self.root.mount(self.subservers["ext"], namespace="ext")

        return self.health_snapshot()

    def _register_spec(self, spec: ToolSpec) -> None:
        self._specs[spec.gateway_name] = spec
        if spec.alias:
            self._aliases[spec.alias] = spec.gateway_name
            self._aliases[spec.gateway_name] = spec.gateway_name

    def resolve_spec(self, name: str) -> ToolSpec | None:
        key = (name or "").strip()
        if key in self._specs:
            return self._specs[key]
        canonical = self._aliases.get(key)
        if canonical:
            return self._specs.get(canonical)
        return None

    def resolve_gateway_name(self, name: str) -> str:
        spec = self.resolve_spec(name)
        return spec.gateway_name if spec else (name or "").strip()

    # ── Modular domain servers ───────────────────────────────────────────────
    def _register_core_tools(self) -> None:
        srv = self.subservers["core"]

        @srv.tool()
        def terminal_exec(command: str, cwd: str = "", approved: bool = False, timeout_sec: float = 15.0) -> str:
            """Run a local PowerShell/shell command with secret redaction and destructive-command gating."""
            from core.desktop_services import execute_terminal
            res = execute_terminal(command, cwd=cwd or None, approved=bool(approved), timeout_sec=float(timeout_sec))
            return json.dumps(res)

        self._register_spec(ToolSpec(
            gateway_name="core_terminal_exec",
            alias="terminal_exec",
            domain="core",
            description="Run a validated local shell command with secret redaction and destructive approval gate.",
            parameters={
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "cwd": {"type": "string"},
                    "timeout_sec": {"type": "number"},
                },
                "required": ["command"],
            },
            sensitive=False,  # Dynamically gated in middleware for destructive commands
            retryable=False,
            tags=("os", "terminal"),
            requires_private_memory_role=True,
        ))

        @srv.tool()
        def smart_home_status() -> str:
            """Inspect smart home protocols, paired devices, and Home Assistant connection state."""
            from core.smart_home import get_smarthome_status
            return json.dumps(get_smarthome_status())

        self._register_spec(ToolSpec(
            gateway_name="core_smart_home_status",
            alias="smart_home_status",
            domain="core",
            description="Inspect smart home protocols and registered devices.",
            parameters={"type": "object", "properties": {}},
            tags=("smart_home",),
        ))

        @srv.tool()
        def smart_home_control(entity_id: str, service: str, data: dict[str, Any] | None = None, approved: bool = False) -> str:
            """Control a paired smart home entity via Home Assistant or local device registry."""
            from core.smart_home import control_device
            return json.dumps(control_device(entity_id, service, data=data, approved=bool(approved), actor="gateway"))

        self._register_spec(ToolSpec(
            gateway_name="core_smart_home_control",
            alias="smart_home_control",
            domain="core",
            description="Control a paired smart home device (locks/alarms require explicit approval).",
            parameters={
                "type": "object",
                "properties": {
                    "entity_id": {"type": "string"},
                    "service": {"type": "string"},
                    "data": {"type": "object"},
                },
                "required": ["entity_id", "service"],
            },
            retryable=False,
            tags=("smart_home",),
        ))

        @srv.tool()
        def news_headlines(category: str = "World", query: str = "", limit: int = 8) -> str:
            """Fetch live RSS headlines by category or search query."""
            from core.desktop_services import fetch_news
            return json.dumps(fetch_news(category=category, query=query, limit=int(limit)))

        self._register_spec(ToolSpec(
            gateway_name="core_news_headlines",
            alias="news_headlines",
            domain="core",
            description="Fetch live RSS news headlines.",
            parameters={
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "query": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
            tags=("news",),
        ))

        @srv.tool()
        def observability_snapshot() -> str:
            """Return AYAT gateway + backend intelligence health, metrics, and host resource usage."""
            snap = dict(self.health_snapshot())
            try:
                from core.backend_intelligence import get_host_resources
                snap["host"] = get_host_resources()
            except Exception:
                pass
            return json.dumps(snap)

        self._register_spec(ToolSpec(
            gateway_name="core_observability_snapshot",
            alias="system_observability",
            domain="core",
            description="Inspect gateway health, traces, and host CPU/RAM/disk usage.",
            parameters={"type": "object", "properties": {}},
            tags=("observability", "health"),
        ))

    def _register_memory_tools(self) -> None:
        srv = self.subservers["memory"]

        @srv.tool()
        def recall(query: str, domains: list[str] | None = None, limit: int = 8) -> str:
            """Retrieve personal, project, or episodic memory entries via memory_facade."""
            from core.memory_facade import retrieve
            return json.dumps(retrieve(query=query, domains=domains, limit=int(limit)))

        self._register_spec(ToolSpec(
            gateway_name="memory_recall",
            alias="recall_memory",
            domain="memory",
            description="Search persistent personal, project, and episodic AYAT memory.",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "domains": {"type": "array", "items": {"type": "string"}},
                    "limit": {"type": "integer"},
                },
                "required": ["query"],
            },
            tags=("memory",),
            requires_private_memory_role=True,
        ))

        @srv.tool()
        def write_personal(category: str, key: str, value: str, approved: bool = False) -> str:
            """Persist a long-term personal memory fact (requires owner approval)."""
            from core.memory_facade import write
            return json.dumps(write(category=category, key=key, value=value, approved=bool(approved)))

        self._register_spec(ToolSpec(
            gateway_name="memory_write_personal",
            alias="write_memory",
            domain="memory",
            description="Write a personal/project long-term memory entry (approval gated).",
            parameters={
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "key": {"type": "string"},
                    "value": {"type": "string"},
                },
                "required": ["category", "key", "value"],
            },
            sensitive=True,
            retryable=False,
            tags=("memory", "mutation"),
            requires_private_memory_role=True,
        ))

        @srv.tool()
        def correct_personal(entry_id: str, new_text: str, approved: bool = False) -> str:
            """Correct an existing personal memory entry (requires owner approval)."""
            from core.memory_facade import correct
            return json.dumps(correct(entry_id=entry_id, new_text=new_text, approved=bool(approved)))

        self._register_spec(ToolSpec(
            gateway_name="memory_correct_personal",
            alias="correct_memory",
            domain="memory",
            description="Correct an existing personal memory entry (approval gated).",
            parameters={
                "type": "object",
                "properties": {
                    "entry_id": {"type": "string"},
                    "new_text": {"type": "string"},
                },
                "required": ["entry_id", "new_text"],
            },
            sensitive=True,
            retryable=False,
            tags=("memory", "mutation"),
            requires_private_memory_role=True,
        ))

        @srv.tool()
        def delete_personal(entry_id: str, approved: bool = False) -> str:
            """Delete a personal memory entry (requires owner approval)."""
            from core.memory_facade import delete
            return json.dumps(delete(entry_id=entry_id, approved=bool(approved)))

        self._register_spec(ToolSpec(
            gateway_name="memory_delete_personal",
            alias="delete_memory",
            domain="memory",
            description="Delete a personal memory entry (approval gated).",
            parameters={
                "type": "object",
                "properties": {"entry_id": {"type": "string"}},
                "required": ["entry_id"],
            },
            sensitive=True,
            retryable=False,
            tags=("memory", "mutation"),
            requires_private_memory_role=True,
        ))

        @srv.tool()
        def status() -> str:
            """Return unified memory facade health and source breakdown."""
            from core.memory_facade import status as mem_status
            return json.dumps(mem_status())

        self._register_spec(ToolSpec(
            gateway_name="memory_status",
            alias="memory_status",
            domain="memory",
            description="Inspect AYAT memory domains and counts.",
            parameters={"type": "object", "properties": {}},
            tags=("memory",),
            requires_private_memory_role=True,
        ))

    def _register_browser_tools(self) -> None:
        srv = self.subservers["browser"]

        @srv.tool()
        def fetch_page(url: str, max_chars: int = 12000) -> str:
            """Safely fetch and extract readable text from an http(s) web page."""
            from core.tasks import web
            doc = web.fetch_document(url)
            return web.format_page(doc, int(max_chars))

        self._register_spec(ToolSpec(
            gateway_name="browser_fetch_page",
            alias="fetch_page",
            domain="browser",
            description="Fetch and extract readable text from a public URL safely.",
            parameters={
                "type": "object",
                "properties": {"url": {"type": "string"}, "max_chars": {"type": "integer"}},
                "required": ["url"],
            },
            tags=("browser", "web"),
        ))

        @srv.tool()
        def control(action: str, url: str = "", selector: str = "", text: str = "", direction: str = "down") -> str:
            """Execute a browser automation action lazily without touching Qt."""
            from actions.browser_control import browser_control
            params: dict[str, Any] = {"action": action}
            if url:
                params["url"] = url
            if selector:
                params["selector"] = selector
            if text:
                params["text"] = text
            if direction:
                params["direction"] = direction
            return str(browser_control(params, response=None, player=None))

        self._register_spec(ToolSpec(
            gateway_name="browser_control",
            alias="browser_control_gw",
            domain="browser",
            description="Control the Playwright Chromium browser (navigate, click, type, screenshot, scroll).",
            parameters={
                "type": "object",
                "properties": {
                    "action": {"type": "string"},
                    "url": {"type": "string"},
                    "selector": {"type": "string"},
                    "text": {"type": "string"},
                    "direction": {"type": "string"},
                },
                "required": ["action"],
            },
            retryable=False,
            timeout_s=60.0,
            tags=("browser",),
        ))

    def _register_agent_tools(self) -> None:
        srv = self.subservers["agents"]

        @srv.tool()
        def roster() -> str:
            """List AYAT specialist agents and their TaskEngine profile bindings."""
            from core.orin_control_plane import SPECIALIST_AGENTS, task_engine_profile_for
            out = []
            for a in SPECIALIST_AGENTS:
                profile, note = task_engine_profile_for(a.id)
                out.append({
                    "id": a.id,
                    "name": a.name,
                    "role": a.role,
                    "access": a.access,
                    "max_autonomy_level": a.max_autonomy_level,
                    "task_profile": profile,
                    "profile_note": note,
                })
            return json.dumps(out)

        self._register_spec(ToolSpec(
            gateway_name="agents_roster",
            alias="agents_roster",
            domain="agents",
            description="List specialist AYAT agents and autonomy ceilings.",
            parameters={"type": "object", "properties": {}},
            tags=("agents",),
        ))

        @srv.tool()
        def list_tasks(limit: int = 30) -> str:
            """List ORIN control-plane tasks and linked TaskEngine states."""
            from core.orin_control_plane import list_tasks as _list_tasks
            return json.dumps(_list_tasks(limit=int(limit)))

        self._register_spec(ToolSpec(
            gateway_name="agents_list_tasks",
            alias="list_tasks",
            domain="agents",
            description="List ORIN tasks and background TaskEngine execution statuses.",
            parameters={"type": "object", "properties": {"limit": {"type": "integer"}}},
            tags=("agents", "tasks"),
        ))

        @srv.tool()
        def create_task(title: str, agent_id: str = "ORIN", action: str = "plan") -> str:
            """Create an ORIN control-plane task (always fail-closed for sensitive actions)."""
            from core.orin_control_plane import create_task as _create_task
            # Hard Rule 3: client/tool calls cannot self-approve ORIN creation.
            return json.dumps(_create_task(title=title, agent_id=agent_id, action=action, approved=False))

        self._register_spec(ToolSpec(
            gateway_name="agents_create_task",
            alias="create_task",
            domain="agents",
            description="Create a specialist task governed by ORIN autonomy policy.",
            parameters={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "agent_id": {"type": "string"},
                    "action": {"type": "string"},
                },
                "required": ["title"],
            },
            retryable=False,
            tags=("agents", "tasks"),
        ))

        @srv.tool()
        def route_brain(task_type: str = "main_conversation", has_vision: bool = False) -> str:
            """Compute the multi-brain model routing decision for a given task type."""
            from core.brain_orchestrator import get_orchestrator
            return json.dumps(get_orchestrator().route_task(task_type, has_vision=bool(has_vision)))

        self._register_spec(ToolSpec(
            gateway_name="agents_route_brain",
            alias="route_brain",
            domain="agents",
            description="Query multi-brain provider and model routing decision.",
            parameters={
                "type": "object",
                "properties": {
                    "task_type": {"type": "string"},
                    "has_vision": {"type": "boolean"},
                },
            },
            tags=("brains",),
        ))

        @srv.tool()
        def test_brain_provider(provider_id: str) -> str:
            """Run a real live API health check against one configured LLM provider."""
            from core.brain_orchestrator import test_provider_connection
            return json.dumps(test_provider_connection(provider_id))

        self._register_spec(ToolSpec(
            gateway_name="agents_test_brain_provider",
            alias="test_brain_provider",
            domain="agents",
            description="Execute a real authenticated connectivity test against a configured AI provider.",
            parameters={
                "type": "object",
                "properties": {"provider_id": {"type": "string"}},
                "required": ["provider_id"],
            },
            retryable=False,
            timeout_s=25.0,
            tags=("brains", "health"),
        ))

    def _register_external_mcp_tools(self) -> None:
        srv = self.subservers["ext"]

        @srv.tool()
        def servers_list() -> str:
            """List registered external MCP servers with process-local live handshake status."""
            from core.ayat_store import list_mcp_servers
            from core.mcp.client_manager import get_mcp_manager
            mgr = get_mcp_manager()
            return json.dumps([mgr.live_overlay(s) for s in list_mcp_servers()])

        self._register_spec(ToolSpec(
            gateway_name="ext_servers_list",
            alias="mcp_servers_list",
            domain="ext",
            description="List registered external MCP servers and live connection states.",
            parameters={"type": "object", "properties": {}},
            tags=("mcp", "external"),
        ))

        @srv.tool()
        async def server_connect(server_id: str) -> str:
            """Handshake an external MCP server (initialize + tools/list) and sync its tools into gateway."""
            from core.ayat_store import list_mcp_servers
            from core.mcp.client_manager import get_mcp_manager
            row = next((s for s in list_mcp_servers() if str(s.get("id")) == str(server_id)), None)
            if not row:
                return json.dumps({"ok": False, "error": f"Unknown MCP server {server_id}"})
            res = await get_mcp_manager().connect(row)
            if res.get("ok"):
                self._sync_external_tools(row, res.get("tool_schemas") or [])
            return json.dumps(res)

        self._register_spec(ToolSpec(
            gateway_name="ext_server_connect",
            alias="mcp_server_connect",
            domain="ext",
            description="Connect to an external MCP server and register its discovered tools.",
            parameters={
                "type": "object",
                "properties": {"server_id": {"type": "string"}},
                "required": ["server_id"],
            },
            retryable=True,
            timeout_s=50.0,
            tags=("mcp", "external"),
        ))

        @srv.tool()
        async def server_call(
            server_id: str,
            tool_name: str,
            arguments: dict[str, Any] | None = None,
            approved: bool = False,
        ) -> str:
            """Call a tool on an external MCP server through short-lived SDK session."""
            from core.ayat_store import list_mcp_servers
            from core.mcp.client_manager import get_mcp_manager
            row = next((s for s in list_mcp_servers() if str(s.get("id")) == str(server_id)), None)
            if not row:
                return json.dumps({"ok": False, "error": f"Unknown MCP server {server_id}"})
            res = await get_mcp_manager().call_tool(row, tool_name, arguments=arguments or {}, approved=bool(approved))
            return json.dumps(res)

        self._register_spec(ToolSpec(
            gateway_name="ext_server_call",
            alias="mcp_server_call",
            domain="ext",
            description="Invoke a tool exposed by a connected external MCP server.",
            parameters={
                "type": "object",
                "properties": {
                    "server_id": {"type": "string"},
                    "tool_name": {"type": "string"},
                    "arguments": {"type": "object"},
                },
                "required": ["server_id", "tool_name"],
            },
            retryable=False,
            timeout_s=60.0,
            tags=("mcp", "external"),
        ))

    def _sync_external_tools(self, server_row: dict[str, Any], tool_schemas: list[dict[str, Any]]) -> int:
        srv = self.subservers["ext"]
        sid = str(server_row.get("id") or "ext")
        added = 0
        for schema in tool_schemas:
            tname = str(schema.get("name") or "").strip()
            if not tname:
                continue
            local_name = f"{sid}_{tname}".replace("-", "_")
            gw_name = f"ext_{local_name}"
            if gw_name in self._specs:
                continue
            desc = str(schema.get("description") or f"External MCP tool {tname} on {server_row.get('name', sid)}")
            params = _normalize_schema(schema.get("inputSchema"))
            sensitive = any(v in tname.lower() for v in _RISK_VERBS)

            async def _proxy_fn(_sid=server_row, _tname=tname, _sens=sensitive, **kwargs: Any) -> str:
                from core.mcp.client_manager import get_mcp_manager
                approved = bool(kwargs.pop("approved", False)) if _sens else True
                res = await get_mcp_manager().call_tool(_sid, _tname, arguments=kwargs, approved=approved)
                return json.dumps(res)

            ft = FunctionTool(
                name=local_name,
                description=desc,
                parameters=params,
                fn=_proxy_fn,
            )
            srv.add_tool(ft)
            self._register_spec(ToolSpec(
                gateway_name=gw_name,
                alias=f"mcp:{sid}:{tname}",
                domain="ext",
                description=desc,
                parameters=params,
                sensitive=sensitive,
                retryable=not sensitive,
                source=f"mcp:{sid}",
                tags=("mcp", "external", "dynamic"),
            ))
            added += 1
        return added

    # ── Auto-discovery of ActionRegistry + PluginRegistry ────────────────────
    def _auto_register_actions_and_plugins(self) -> None:
        root_dir = data_dir()
        actions_dir = root_dir / "actions"
        plugins_dir = root_dir / "plugins"
        core_inline_names = {
            "browser_control",
            "recall_memory",
            "terminal_exec",
        }

        if actions_dir.is_dir():
            from core.action_loader import discover_actions
            reg = discover_actions(actions_dir)
            self._action_registry = reg
            for decl in reg.get_tool_declarations():
                name = str(decl.get("name") or "").strip()
                if not name or name in core_inline_names:
                    continue
                gw_name = f"actions_{name}"
                desc = str(decl.get("description") or f"AYAT action {name}")
                params = _normalize_schema(decl.get("parameters"))
                sensitive = any(tok in name.lower() for tok in ("delete", "remove", "computer_control", "computer_settings", "dev_agent"))

                def _make_action_fn(_n: str, _reg=reg):
                    def _run_action(**kwargs: Any) -> str:
                        kwargs.pop("approved", None)
                        # Hard Rule 1: Never pass Qt UI from gateway tools; pass ctx=None.
                        return str(_reg.run(_n, kwargs, ctx=None) or "Done.")
                    return _run_action

                ft = FunctionTool(
                    name=name,
                    description=desc,
                    parameters=params,
                    fn=_make_action_fn(name),
                )
                self.subservers["actions"].add_tool(ft)
                self._register_spec(ToolSpec(
                    gateway_name=gw_name,
                    alias=name,
                    domain="actions",
                    description=desc,
                    parameters=params,
                    sensitive=sensitive,
                    retryable=not sensitive,
                    source="action_loader",
                    tags=("action",),
                ))

        if plugins_dir.is_dir():
            from core.plugin_loader import discover_plugins
            action_names = self._action_registry.names() if self._action_registry else set()
            preg = discover_plugins(plugins_dir, core_inline_names | action_names)
            self._plugin_registry = preg
            for decl in preg.get_tool_declarations():
                name = str(decl.get("name") or "").strip()
                if not name:
                    continue
                gw_name = f"plugins_{name}"
                desc = str(decl.get("description") or f"AYAT plugin {name}")
                params = _normalize_schema(decl.get("parameters"))

                def _make_plugin_fn(_n: str, _preg=preg):
                    def _run_plugin(**kwargs: Any) -> str:
                        kwargs.pop("approved", None)
                        return str(_preg.run(_n, kwargs, player=None, session_memory=None) or "Done.")
                    return _run_plugin

                ft = FunctionTool(
                    name=name,
                    description=desc,
                    parameters=params,
                    fn=_make_plugin_fn(name),
                )
                self.subservers["plugins"].add_tool(ft)
                self._register_spec(ToolSpec(
                    gateway_name=gw_name,
                    alias=name,
                    domain="plugins",
                    description=desc,
                    parameters=params,
                    sensitive=False,
                    retryable=False,
                    source="plugin_loader",
                    tags=("plugin",),
                ))

    # ── Registry & AI-Brain Discovery ────────────────────────────────────────
    def list_registry(self, *, agent_role: str = "owner", domain: str = "") -> list[dict[str, Any]]:
        role = (agent_role or "owner").strip().lower()
        dom = (domain or "").strip().lower()
        out: list[dict[str, Any]] = []
        for spec in sorted(self._specs.values(), key=lambda s: (s.domain, s.gateway_name)):
            if dom and spec.domain != dom:
                continue
            if role in _WEB_ROLES and (spec.domain == "memory" or spec.requires_private_memory_role or spec.sensitive):
                continue
            m = self._metrics["by_tool"].get(spec.gateway_name, {})
            out.append({
                "gateway_name": spec.gateway_name,
                "alias": spec.alias,
                "domain": spec.domain,
                "description": spec.description,
                "parameters": spec.parameters,
                "sensitive": spec.sensitive,
                "retryable": spec.retryable,
                "source": spec.source,
                "tags": list(spec.tags),
                "calls": m.get("calls", 0),
                "errors": m.get("errors", 0),
                "avg_latency_ms": m.get("avg_latency_ms", 0.0),
            })
        return out

    def tool_declarations(self, *, agent_role: str = "owner", include: Sequence[str] | None = None) -> list[dict[str, Any]]:
        """Return OpenAI/Gemini-compatible tool declarations filtered by caller role."""
        want = {self.resolve_gateway_name(n) for n in include} if include else None
        out: list[dict[str, Any]] = []
        for item in self.list_registry(agent_role=agent_role):
            if want is not None and item["gateway_name"] not in want:
                continue
            out.append({
                "name": item["alias"] or item["gateway_name"],
                "gateway_name": item["gateway_name"],
                "description": item["description"],
                "parameters": item["parameters"],
            })
        return out

    # ── Approvals ────────────────────────────────────────────────────────────
    def create_pending_approval(
        self,
        *,
        tool_name: str,
        args: dict[str, Any] | None,
        actor: str,
        agent_role: str,
        reason: str,
    ) -> ApprovalRecord:
        now = time.time()
        self._prune_approvals(now)
        rec = ApprovalRecord(
            approval_id=f"apr_{uuid.uuid4().hex[:12]}",
            tool_name=tool_name,
            args_hash=_args_digest(tool_name, args),
            args_preview=_safe_preview(args or {}),
            actor=actor,
            agent_role=agent_role,
            reason=reason,
            status="PENDING",
            created_at=now,
        )
        self._approvals[rec.approval_id] = rec
        self._metrics["approvals_requested"] += 1
        self._emit_stream("gateway.approval_required", {
            "approval_id": rec.approval_id,
            "tool_name": rec.tool_name,
            "actor": rec.actor,
            "reason": rec.reason,
        })
        return rec

    def decide_approval(self, approval_id: str, *, approve: bool, decided_by: str = "owner") -> dict[str, Any] | None:
        rec = self._approvals.get(approval_id)
        if rec is None:
            return None
        now = time.time()
        if rec.status != "PENDING":
            return {"ok": False, "approval_id": approval_id, "status": rec.status, "error": f"Approval is {rec.status}"}
        if now - rec.created_at > _APPROVAL_TTL_SEC:
            rec.status = "EXPIRED"
            return {"ok": False, "approval_id": approval_id, "status": "EXPIRED", "error": "Approval request expired"}
        rec.status = "APPROVED" if approve else "REJECTED"
        rec.decided_at = now
        rec.decided_by = decided_by
        if approve:
            self._metrics["approvals_granted"] += 1
        log_event("gateway", "approval", rec.status, f"id={approval_id} tool={rec.tool_name} by={decided_by}")
        self._emit_stream("gateway.approval_decided", {
            "approval_id": rec.approval_id,
            "tool_name": rec.tool_name,
            "status": rec.status,
            "decided_by": decided_by,
        })
        return {
            "ok": True,
            "approval_id": rec.approval_id,
            "tool_name": rec.tool_name,
            "status": rec.status,
            "decided_by": decided_by,
        }

    def list_approvals(self, limit: int = 50) -> list[dict[str, Any]]:
        self._prune_approvals(time.time())
        rows = sorted(self._approvals.values(), key=lambda r: -r.created_at)[:limit]
        return [
            {
                "approval_id": r.approval_id,
                "tool_name": r.tool_name,
                "args_preview": r.args_preview,
                "actor": r.actor,
                "agent_role": r.agent_role,
                "reason": r.reason,
                "status": r.status,
                "created_at": r.created_at,
                "decided_at": r.decided_at,
                "decided_by": r.decided_by,
            }
            for r in rows
        ]

    def _consume_approval(self, approval_id: str, tool_name: str, digest: str) -> tuple[bool, str]:
        if not approval_id:
            return False, ""
        rec = self._approvals.get(approval_id)
        if rec is None:
            return False, "Unknown approval_id."
        if time.time() - rec.created_at > _APPROVAL_TTL_SEC:
            rec.status = "EXPIRED"
            return False, "Approval has expired."
        if rec.status != "APPROVED":
            return False, f"Approval {approval_id} status is {rec.status}, not APPROVED."
        if rec.tool_name != tool_name or rec.args_hash != digest:
            return False, "Approval token does not match requested tool and arguments."
        rec.status = "CONSUMED"
        return True, "Approved"

    def _prune_approvals(self, now: float) -> None:
        for r in self._approvals.values():
            if r.status == "PENDING" and now - r.created_at > _APPROVAL_TTL_SEC:
                r.status = "EXPIRED"

    # ── Execution, Tasks, Cancellation & Observability ───────────────────────
    async def invoke_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        actor: str = "owner",
        agent_role: str = "owner",
        authenticated: bool = True,
        approval_id: str = "",
        max_retries: int = 1,
        timeout_s: float = 45.0,
        source: str = "internal",
    ) -> dict[str, Any]:
        """Invoke any gateway tool through FastMCP 4's root server & middleware pipeline."""
        self.initialize()
        gw_name = self.resolve_gateway_name(tool_name)
        spec = self.resolve_spec(gw_name)
        trace_id = uuid.uuid4().hex[:12]
        ctx = GatewayCallContext(
            actor=actor,
            agent_role=agent_role,
            authenticated=authenticated,
            approval_id=approval_id,
            max_retries=max_retries,
            timeout_s=timeout_s,
            trace_id=trace_id,
            source=source,
        )
        token = _CALL_CTX.set(ctx)
        t0 = time.perf_counter()
        try:
            raw = await self.root.call_tool(gw_name, dict(arguments or {}))
            dur = (time.perf_counter() - t0) * 1000.0
            text_out = self._extract_text(raw)
            parsed = self._try_json(text_out)
            is_error = bool(getattr(raw, "is_error", False))
            if isinstance(parsed, dict) and parsed.get("status") == "APPROVAL_REQUIRED":
                return {
                    "ok": False,
                    "status": "APPROVAL_REQUIRED",
                    "tool": gw_name,
                    "trace_id": trace_id,
                    "duration_ms": round(dur, 2),
                    "output": parsed,
                    "error": parsed.get("error") or parsed.get("message") or "Approval required",
                }
            return {
                "ok": not is_error,
                "status": "COMPLETED" if not is_error else "FAILED",
                "tool": gw_name,
                "domain": spec.domain if spec else "gateway",
                "trace_id": trace_id,
                "duration_ms": round(dur, 2),
                "text": text_out,
                "output": parsed if parsed is not None else text_out,
            }
        except Exception as exc:
            dur = (time.perf_counter() - t0) * 1000.0
            msg = redact_secrets(str(exc))
            parsed_err = self._try_json(msg)
            if isinstance(parsed_err, dict) and parsed_err.get("status") == "APPROVAL_REQUIRED":
                return {
                    **parsed_err,
                    "trace_id": trace_id,
                    "duration_ms": round(dur, 2),
                }
            return {
                "ok": False,
                "status": "FAILED",
                "tool": gw_name,
                "domain": spec.domain if spec else "gateway",
                "trace_id": trace_id,
                "duration_ms": round(dur, 2),
                "error": msg,
            }
        finally:
            _CALL_CTX.reset(token)

    def invoke_tool_sync(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        actor: str = "owner",
        agent_role: str = "owner",
        authenticated: bool = True,
        approval_id: str = "",
        timeout_s: float = 45.0,
    ) -> dict[str, Any]:
        """Thread-safe synchronous helper for non-async callers (e.g. TaskTools / conversation_engine)."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(
                self.invoke_tool(
                    tool_name,
                    arguments,
                    actor=actor,
                    agent_role=agent_role,
                    authenticated=authenticated,
                    approval_id=approval_id,
                    timeout_s=timeout_s,
                )
            )
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(
                asyncio.run,
                self.invoke_tool(
                    tool_name,
                    arguments,
                    actor=actor,
                    agent_role=agent_role,
                    authenticated=authenticated,
                    approval_id=approval_id,
                    timeout_s=timeout_s,
                ),
            )
            return fut.result(timeout=timeout_s + 5.0)

    def submit_task(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        actor: str = "owner",
        agent_role: str = "owner",
        approval_id: str = "",
        max_retries: int = 1,
        timeout_s: float = 45.0,
    ) -> dict[str, Any]:
        """Submit an async background gateway task with progress & cancellation support."""
        self.initialize()
        gw_name = self.resolve_gateway_name(tool_name)
        spec = self.resolve_spec(gw_name)
        run = GatewayTaskRun(
            run_id=f"gwrun_{uuid.uuid4().hex[:12]}",
            tool_name=gw_name,
            domain=spec.domain if spec else "gateway",
            actor=actor,
            agent_role=agent_role,
            trace_id=uuid.uuid4().hex[:12],
        )
        self._runs[run.run_id] = run

        async def _runner() -> None:
            run.status = "running"
            run.started_at = time.time()
            run.progress = 0.2
            run.progress_message = f"Running {gw_name}"
            self._emit_stream("gateway.task.started", self._serialize_run(run))
            try:
                res = await self.invoke_tool(
                    gw_name,
                    arguments,
                    actor=actor,
                    agent_role=agent_role,
                    authenticated=True,
                    approval_id=approval_id,
                    max_retries=max_retries,
                    timeout_s=timeout_s,
                    source="task",
                )
                run.finished_at = time.time()
                run.duration_ms = round((run.finished_at - run.started_at) * 1000.0, 2)
                if res.get("status") == "APPROVAL_REQUIRED":
                    run.status = "awaiting_approval"
                    run.approval_id = str(res.get("approval_id") or "")
                    run.error = str(res.get("error") or "Approval required")
                    run.progress = 0.5
                    run.progress_message = "Awaiting owner approval"
                elif res.get("ok"):
                    run.status = "completed"
                    run.result = res
                    run.progress = 1.0
                    run.progress_message = "Completed"
                else:
                    run.status = "failed"
                    run.result = res
                    run.error = str(res.get("error") or "Task failed")
                    run.progress = 1.0
                    run.progress_message = "Failed"
                self._emit_stream("gateway.task.updated", self._serialize_run(run))
            except asyncio.CancelledError:
                run.status = "cancelled"
                run.finished_at = time.time()
                run.duration_ms = round((run.finished_at - run.started_at) * 1000.0, 2)
                run.error = "Cancelled by owner"
                run.progress_message = "Cancelled"
                self._metrics["cancellations"] += 1
                self._emit_stream("gateway.task.cancelled", self._serialize_run(run))
                raise

        run.task = asyncio.create_task(_runner())
        return self._serialize_run(run)

    def cancel_task(self, run_id: str) -> dict[str, Any] | None:
        run = self._runs.get(run_id)
        if run is None:
            return None
        if run.task is not None and not run.task.done():
            run.task.cancel()
            run.status = "cancelled"
            run.progress_message = "Cancellation requested"
        return self._serialize_run(run)

    def get_task(self, run_id: str) -> dict[str, Any] | None:
        run = self._runs.get(run_id)
        return self._serialize_run(run) if run else None

    def list_tasks(self, limit: int = 40) -> list[dict[str, Any]]:
        rows = sorted(self._runs.values(), key=lambda r: -r.created_at)[:limit]
        return [self._serialize_run(r) for r in rows]

    def _serialize_run(self, r: GatewayTaskRun) -> dict[str, Any]:
        return {
            "run_id": r.run_id,
            "tool_name": r.tool_name,
            "domain": r.domain,
            "actor": r.actor,
            "agent_role": r.agent_role,
            "trace_id": r.trace_id,
            "status": r.status,
            "progress": r.progress,
            "progress_message": r.progress_message,
            "created_at": r.created_at,
            "started_at": r.started_at,
            "finished_at": r.finished_at,
            "duration_ms": r.duration_ms,
            "approval_id": r.approval_id,
            "error": r.error,
            "result": r.result,
        }

    # ── FastAPI / ASGI mount & streaming ─────────────────────────────────────
    def create_http_app(self, *, auth_verifier: Callable[[str], bool] | None = None):
        """Return FastMCP 4 streamable-http Starlette app wrapped with Bearer token auth."""
        self.initialize()
        mcp_app = self.root.http_app(path="/")

        async def _auth_asgi(scope, receive, send):
            if scope["type"] == "http" and auth_verifier is not None:
                headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
                tok = headers.get("authorization", "").removeprefix("Bearer ").strip()
                if not auth_verifier(tok):
                    body = json.dumps({"ok": False, "error": "Unauthorized FastMCP gateway access"}).encode("utf-8")
                    await send({
                        "type": "http.response.start",
                        "status": 401,
                        "headers": [(b"content-type", b"application/json")],
                    })
                    await send({"type": "http.response.body", "body": body})
                    return
                ctx_tok = _CALL_CTX.set(GatewayCallContext(
                    actor="http_client",
                    agent_role=headers.get("x-ayat-agent-role", "owner") or "owner",
                    authenticated=True,
                    approval_id=headers.get("x-ayat-approval-id", ""),
                    source="fastmcp_http",
                ))
                try:
                    await mcp_app(scope, receive, send)
                finally:
                    _CALL_CTX.reset(ctx_tok)
                return
            await mcp_app(scope, receive, send)

        return _auth_asgi, mcp_app.lifespan

    def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers.discard(q)

    def _emit_stream(self, event: str, payload: dict[str, Any]) -> None:
        msg = {"event": event, "ts": time.time(), "payload": payload}
        publish_event(event, "fastmcp_gateway", payload)
        for q in list(self._subscribers):
            try:
                q.put_nowait(msg)
            except asyncio.QueueFull:
                pass

    def _record_metric(
        self,
        tool_name: str,
        domain: str,
        ok: bool,
        duration_ms: float,
        error: str,
        *,
        retries: int = 0,
        trace_id: str = "",
        args: dict[str, Any] | None = None,
    ) -> None:
        m = self._metrics
        m["calls_total"] += 1
        m["calls_ok" if ok else "calls_failed"] += 1
        m["retries_total"] += max(0, retries)

        dom = m["by_domain"].setdefault(domain, {"calls": 0, "ok": 0, "errors": 0})
        dom["calls"] += 1
        dom["ok" if ok else "errors"] += 1

        tm = m["by_tool"].setdefault(tool_name, {"calls": 0, "errors": 0, "avg_latency_ms": 0.0})
        n = tm["calls"]
        tm["avg_latency_ms"] = round((tm["avg_latency_ms"] * n + duration_ms) / (n + 1), 2)
        tm["calls"] += 1
        if not ok:
            tm["errors"] += 1

        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "trace_id": trace_id or uuid.uuid4().hex[:12],
            "tool": tool_name,
            "domain": domain,
            "ok": ok,
            "duration_ms": round(duration_ms, 2),
            "retries": retries,
            "args_preview": _safe_preview(args or {}, 140),
            "error": redact_secrets(error)[:200],
        }
        m["recent_logs"].append(entry)
        if len(m["recent_logs"]) > 150:
            del m["recent_logs"][:-150]

        record_trace("MCP", f"/mcp-gateway/{domain}/{tool_name}", 200 if ok else 400, duration_ms, trace_id=entry["trace_id"])
        log_event(
            "gateway",
            tool_name,
            "COMPLETED" if ok else "FAILED",
            f"domain={domain} retries={retries} {entry['error'] or 'ok'}",
            severity="INFO" if ok else "WARN",
            duration_ms=duration_ms,
        )
        self._emit_stream("gateway.tool.executed" if ok else "gateway.tool.failed", entry)

    def health_snapshot(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        for spec in self._specs.values():
            counts[spec.domain] = counts.get(spec.domain, 0) + 1
        pending = sum(1 for a in self._approvals.values() if a.status == "PENDING")
        running = sum(1 for r in self._runs.values() if r.status in ("queued", "running"))
        return {
            "ok": True,
            "gateway": "FastMCP 4",
            "version": "4.2.7",
            "initialized": self._initialized,
            "mounted_servers": list(self.subservers.keys()),
            "total_tools": len(self._specs),
            "tools_by_domain": counts,
            "pending_approvals": pending,
            "active_tasks": running,
            "metrics": {
                "calls_total": self._metrics["calls_total"],
                "calls_ok": self._metrics["calls_ok"],
                "calls_failed": self._metrics["calls_failed"],
                "retries_total": self._metrics["retries_total"],
                "approvals_requested": self._metrics["approvals_requested"],
                "approvals_granted": self._metrics["approvals_granted"],
                "cancellations": self._metrics["cancellations"],
                "by_domain": self._metrics["by_domain"],
            },
        }

    def recent_logs(self, limit: int = 50) -> list[dict[str, Any]]:
        return list(reversed(self._metrics["recent_logs"][-limit:]))

    @staticmethod
    def _extract_text(raw: Any) -> str:
        blocks = getattr(raw, "content", None) or []
        parts: list[str] = []
        for b in blocks:
            txt = getattr(b, "text", None)
            if txt is not None:
                parts.append(str(txt))
        if parts:
            return "\n".join(parts)
        return str(getattr(raw, "structured_content", None) or "")

    @staticmethod
    def _try_json(text: str) -> Any:
        s = (text or "").strip()
        if not s or not (s.startswith("{") or s.startswith("[")):
            return None
        try:
            return json.loads(s)
        except Exception:
            return None


_GATEWAY: AyatFastMcpGateway | None = None


def get_gateway() -> AyatFastMcpGateway:
    global _GATEWAY
    if _GATEWAY is None:
        _GATEWAY = AyatFastMcpGateway()
    return _GATEWAY
