"""core/mcp/client_manager.py — Phase D MCP stdio client manager.

Uses the official Model Context Protocol Python SDK when installed.
CONNECTED is only claimed after a successful initialize + tools/list
handshake. Sessions are short-lived per operation so a crashed server
cannot leave a fake live connection.

Internal catalogue rows (transport=internal) are not MCP protocol
targets — they stay INTERNAL.
"""
from __future__ import annotations

import asyncio
import json
import shlex
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def mcp_sdk_available() -> bool:
    try:
        import mcp  # noqa: F401
        from mcp import ClientSession  # noqa: F401
        from mcp.client.stdio import StdioServerParameters, stdio_client  # noqa: F401
        return True
    except Exception:
        return False


@dataclass
class LiveMcpState:
    server_id: str
    status: str = "REGISTERED"
    tools: list[dict[str, Any]] = field(default_factory=list)
    last_error: str = ""
    last_health_at: float = 0.0
    server_name: str = ""
    protocol_version: str = ""


class McpClientManager:
    """Process-local MCP client manager. Not a second agent runtime."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._live: dict[str, LiveMcpState] = {}

    def live_overlay(self, server: dict[str, Any]) -> dict[str, Any]:
        """Merge catalogue row with process-local health state."""
        out = dict(server)
        live = self._live.get(str(server.get("id") or ""))
        if not live:
            return out
        out["status"] = live.status
        if live.tools:
            out["tools"] = [t.get("name") for t in live.tools if t.get("name")]
            out["tool_schemas"] = live.tools
        if live.last_error:
            out["last_error"] = live.last_error
        if live.last_health_at:
            out["last_health_at"] = live.last_health_at
        if live.server_name:
            out["mcp_server_name"] = live.server_name
        if live.protocol_version:
            out["protocol_version"] = live.protocol_version
        return out

    def _parse_command(self, command: str, endpoint: str = "") -> tuple[str, list[str], str | None]:
        parts = shlex.split(command.strip())
        if not parts:
            raise ValueError("MCP command is empty")
        # Convenience: tools/mcp_echo_server.py → absolute path under repo root.
        if parts[0].endswith(".py") and not Path(parts[0]).is_absolute():
            candidate = (ROOT / parts[0]).resolve()
            if candidate.exists():
                return sys.executable, [str(candidate), *parts[1:]], None
            # Also accept "tools/mcp_echo_server.py" style when cwd differs.
            alt = Path(parts[0]).resolve()
            if alt.exists():
                return sys.executable, [str(alt), *parts[1:]], None
        # npx filesystem server often needs a root path as trailing arg.
        args = parts[1:]
        if endpoint and parts[0] in {"npx", "node"} and endpoint not in args:
            args = [*args, endpoint]
        return parts[0], args, None

    def _normalize_transport(self, transport: str) -> str:
        t = (transport or "").strip().lower().replace("_", "-")
        if t in {"http", "https", "streamable-http", "streamablehttp"}:
            return "streamable-http"
        if t in {"sse", "http+sse"}:
            return "sse"
        if t == "stdio":
            return "stdio"
        if t == "internal":
            return "internal"
        return t or "unknown"

    async def _with_session(self, server: dict[str, Any], work):
        if not mcp_sdk_available():
            raise RuntimeError(
                "MCP Python SDK is not installed. Install with: pip install 'mcp>=1.9,<2'"
            )
        from mcp import ClientSession

        transport = self._normalize_transport(str(server.get("transport") or ""))
        command = str(server.get("command") or "")
        endpoint = str(server.get("endpoint") or "").strip()

        if transport == "stdio":
            from mcp.client.stdio import StdioServerParameters, stdio_client

            exe, args, _cwd = self._parse_command(command, endpoint)
            params = StdioServerParameters(command=exe, args=args, env=None)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    init = await session.initialize()
                    return await work(session, init)

        if transport in {"streamable-http", "sse"}:
            if not endpoint.startswith(("http://", "https://")):
                raise ValueError("HTTP/SSE MCP servers require an http(s) endpoint URL")
            from urllib.parse import urlparse
            host = (urlparse(endpoint).hostname or "").lower()
            is_loopback = host in {"127.0.0.1", "localhost", "::1"}
            if transport == "sse":
                from mcp.client.sse import sse_client

                extra_kw: dict[str, Any] = {}
                if is_loopback:
                    import httpx
                    extra_kw["httpx_client_factory"] = (
                        lambda headers=None, timeout=None, auth=None: httpx.AsyncClient(
                            headers=headers,
                            timeout=timeout,
                            auth=auth,
                            trust_env=False,
                            follow_redirects=True,
                        )
                    )
                async with sse_client(endpoint, **extra_kw) as (read, write):
                    async with ClientSession(read, write) as session:
                        init = await session.initialize()
                        return await work(session, init)

            import inspect
            from mcp.client import streamable_http as sh_mod

            sh_client = getattr(sh_mod, "streamable_http_client", None) or getattr(
                sh_mod, "streamablehttp_client"
            )
            sig = inspect.signature(sh_client)
            extra_kw = {}
            if is_loopback:
                import httpx
                if "http_client" in sig.parameters:
                    async with httpx.AsyncClient(
                        trust_env=False,
                        follow_redirects=True,
                        timeout=30.0,
                    ) as http_client:
                        async with sh_client(endpoint, http_client=http_client) as streams:
                            read, write = streams[0], streams[1]
                            async with ClientSession(read, write) as session:
                                init = await session.initialize()
                                return await work(session, init)
                if "httpx_client_factory" in sig.parameters:
                    extra_kw["httpx_client_factory"] = (
                        lambda headers=None, timeout=None, auth=None: httpx.AsyncClient(
                            headers=headers,
                            timeout=timeout,
                            auth=auth,
                            trust_env=False,
                            follow_redirects=True,
                        )
                    )
            async with sh_client(endpoint, **extra_kw) as streams:
                read, write = streams[0], streams[1]
                async with ClientSession(read, write) as session:
                    init = await session.initialize()
                    return await work(session, init)

        raise ValueError(f"Unsupported MCP transport: {transport}")

    async def connect(self, server: dict[str, Any]) -> dict[str, Any]:
        """Handshake one registered MCP server and mark CONNECTED on success."""
        sid = str(server.get("id") or "")
        transport = self._normalize_transport(str(server.get("transport") or ""))
        if not sid:
            return {"ok": False, "status": "ERROR", "error": "Missing server id"}
        if transport == "internal":
            return {
                "ok": False,
                "id": sid,
                "status": "INTERNAL",
                "error": "Internal AYAT action bridges are not MCP protocol servers",
            }
        if transport not in {"stdio", "streamable-http", "sse"}:
            return {
                "ok": False,
                "id": sid,
                "status": "REGISTERED",
                "error": f"Unsupported MCP transport {transport or 'unknown'}",
            }
        if not bool(server.get("enabled", True)):
            return {"ok": False, "id": sid, "status": "DISABLED", "error": "Server is disabled"}

        async with self._lock:
            self._live[sid] = LiveMcpState(server_id=sid, status="CONNECTING")

        try:
            async def _work(session, init):
                listed = await session.list_tools()
                tools = []
                for tool in getattr(listed, "tools", []) or []:
                    tools.append(
                        {
                            "name": getattr(tool, "name", ""),
                            "description": getattr(tool, "description", "") or "",
                            "inputSchema": getattr(tool, "input_schema", None)
                            or getattr(tool, "inputSchema", None)
                            or {},
                        }
                    )
                return init, tools

            init, tools = await asyncio.wait_for(
                self._with_session(server, _work),
                timeout=45.0,
            )
            server_info = getattr(init, "server_info", None) or getattr(init, "serverInfo", None)
            live = LiveMcpState(
                server_id=sid,
                status="CONNECTED",
                tools=tools,
                last_error="",
                last_health_at=time.time(),
                server_name=getattr(server_info, "name", "") if server_info else "",
                protocol_version=str(getattr(init, "protocol_version", "") or getattr(init, "protocolVersion", "") or ""),
            )
            async with self._lock:
                self._live[sid] = live
            # Persist discovered tool names only. CONNECTED is process-local
            # (DB still says REGISTERED so a restart cannot claim a live link).
            self._persist_tools(sid, [t["name"] for t in tools if t.get("name")])
            return {
                "ok": True,
                "id": sid,
                "status": "CONNECTED",
                "tools": [t["name"] for t in tools if t.get("name")],
                "tool_schemas": tools,
                "mcp_server_name": live.server_name,
                "protocol_version": live.protocol_version,
                "last_health_at": live.last_health_at,
                "note": "CONNECTED means the last initialize + tools/list handshake succeeded. Phase D sessions are short-lived per call (no resident process pool).",
                "transport": transport,
            }
        except Exception as exc:
            err = f"{type(exc).__name__}: {str(exc)[:300]}"
            async with self._lock:
                self._live[sid] = LiveMcpState(
                    server_id=sid,
                    status="ERROR",
                    last_error=err,
                    last_health_at=time.time(),
                )
            self._persist_status(sid, "ERROR")
            return {"ok": False, "id": sid, "status": "ERROR", "error": err}

    async def disconnect(self, server_id: str) -> dict[str, Any]:
        async with self._lock:
            self._live.pop(server_id, None)
        self._persist_status(server_id, "REGISTERED")
        return {"ok": True, "id": server_id, "status": "REGISTERED"}

    async def list_tools(self, server: dict[str, Any]) -> dict[str, Any]:
        result = await self.connect(server)
        if not result.get("ok"):
            return result
        return {
            "ok": True,
            "id": server.get("id"),
            "status": "CONNECTED",
            "tools": result.get("tools") or [],
            "tool_schemas": result.get("tool_schemas") or [],
        }

    async def call_tool(
        self,
        server: dict[str, Any],
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        approved: bool = False,
    ) -> dict[str, Any]:
        """Invoke one tool. Destructive-looking names require approved=True."""
        sid = str(server.get("id") or "")
        name = (tool_name or "").strip()
        if not name:
            return {"ok": False, "error": "tool_name is required"}
        transport = self._normalize_transport(str(server.get("transport") or ""))
        if transport not in {"stdio", "streamable-http", "sse"}:
            return {"ok": False, "error": f"Unsupported MCP transport for tools/call: {transport}"}

        risk_tokens = ("delete", "remove", "write", "put", "create", "move", "rm", "exec", "shell")
        lowered = name.lower()
        if any(tok in lowered for tok in risk_tokens) and not approved:
            return {
                "ok": False,
                "status": "APPROVAL_REQUIRED",
                "error": f"Tool {name!r} requires explicit approved=true before invocation",
            }

        args = arguments or {}
        if not isinstance(args, dict):
            return {"ok": False, "error": "arguments must be an object"}

        try:
            async def _work(session, _init):
                return await session.call_tool(name, arguments=args)

            raw = await asyncio.wait_for(
                self._with_session(server, _work),
                timeout=60.0,
            )
            # Normalize SDK CallToolResult without dumping secrets.
            content = []
            for block in getattr(raw, "content", []) or []:
                btype = getattr(block, "type", "") or block.__class__.__name__
                text = getattr(block, "text", None)
                if text is not None:
                    content.append({"type": btype, "text": str(text)[:4000]})
                else:
                    content.append({"type": btype, "repr": repr(block)[:500]})
            is_error = bool(getattr(raw, "is_error")) if hasattr(raw, "is_error") else bool(getattr(raw, "isError", False))
            self._audit(sid, name, ok=not is_error, detail=f"blocks={len(content)}")
            return {
                "ok": not is_error,
                "id": sid,
                "tool": name,
                "content": content,
                "is_error": is_error,
            }
        except Exception as exc:
            err = f"{type(exc).__name__}: {str(exc)[:300]}"
            self._audit(sid, name, ok=False, detail=err)
            return {"ok": False, "id": sid, "tool": name, "error": err}

    def _persist_tools(self, server_id: str, tools: list[str]) -> None:
        try:
            from core.ayat_store import get_conn

            conn = get_conn()
            try:
                conn.execute(
                    "UPDATE mcp_servers SET tools_json = ? WHERE id = ?",
                    (json.dumps(tools), server_id),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass

    def _persist_status(self, server_id: str, status: str) -> None:
        try:
            from core.ayat_store import get_conn

            conn = get_conn()
            try:
                conn.execute(
                    "UPDATE mcp_servers SET status = ? WHERE id = ?",
                    (status, server_id),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            # Persistence failure must not hide a successful handshake result.
            pass

    def _audit(self, server_id: str, tool_name: str, ok: bool, detail: str) -> None:
        try:
            from core.event_bus import publish as publish_event

            publish_event(
                "mcp.tool_invoked" if ok else "mcp.tool_failed",
                {
                    "server_id": server_id,
                    "tool": tool_name,
                    "ok": ok,
                    "detail": detail[:400],
                },
            )
        except Exception:
            pass


_MANAGER: McpClientManager | None = None


def get_mcp_manager() -> McpClientManager:
    global _MANAGER
    if _MANAGER is None:
        _MANAGER = McpClientManager()
    return _MANAGER
