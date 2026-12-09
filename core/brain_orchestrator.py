"""core/brain_orchestrator.py — AYAT Universal Multi-Brain Orchestrator.

Independent backend intelligence layer providing:
- 8 Cognitive Brain Roles & 10 Task-Specific Routing Profiles
- Multi-Provider Model Registry (Gemini, OpenAI-compatible, Anthropic, DeepSeek, Groq, OpenRouter, Local Ollama/LM Studio)
- Cooldown & Fallback Chain Management (never silently drops context)
- Safety & Permission Gate for destructive / sensitive tool calls
- Real Observability Metrics (call counts, latencies, errors; zero fabricated data)
Created by Tarik Islam.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BrainRole:
    key: str
    title: str
    purpose: str
    default_model: str
    context_limit: str
    capabilities: str


BRAIN_ROLES: tuple[BrainRole, ...] = (
    BrainRole("conversation", "Conversation Brain", "Real-time Hinglish, Urdu, Hindi & English companion", "gemini-3.1-flash-live-preview", "128K", "Native Audio, Vision, Tools"),
    BrainRole("reasoning", "Reasoning Brain", "Complex planning, analysis & multi-step decisions", "gemini-2.5-flash", "1M", "Deep Thinking, Structured Output"),
    BrainRole("coding", "Coding Brain", "Repository analysis, debugging & safe code repair", "gemini-2.5-flash / coding provider", "1M", "Code Gen, AST & Tool Execution"),
    BrainRole("research", "Research Brain", "Web search, source comparison & citation checks", "gemini-2.5-flash", "1M", "Grounded Search, Reports"),
    BrainRole("vision", "Vision Brain", "Screen understanding & camera perception", "gemini-3.1-flash-live-preview", "128K", "Multimodal Image & Screen"),
    BrainRole("memory", "Memory Brain", "Personal facts, project context & session recall", "memory_manager + fast LLM", "Local JSON", "Persistent Recall"),
    BrainRole("fast", "Fast Brain", "Intent classification, routing & quick extraction", "gemini-2.5-flash-lite", "1M", "Low-Latency Routing"),
    BrainRole("review", "Review Brain", "Verification, safety checks & quality gates", "gemini-2.5-flash", "1M", "Audit & Self-Healing"),
)

TASK_ROUTING_TABLE: dict[str, dict[str, Any]] = {
    "main_conversation": {"role": "conversation", "preferred": ["gemini-3.1-flash-live-preview", "gpt-4o", "claude-3-7-sonnet"], "requires_tools": True},
    "complex_reasoning": {"role": "reasoning", "preferred": ["gemini-2.5-flash", "deepseek-reasoner", "claude-3-7-sonnet"], "requires_tools": False},
    "coding": {"role": "coding", "preferred": ["gemini-2.5-flash", "deepseek-chat", "qwen-2.5-coder-32b"], "requires_tools": True},
    "research": {"role": "research", "preferred": ["gemini-2.5-flash", "gpt-4o-search"], "requires_tools": True},
    "quick_response": {"role": "fast", "preferred": ["gemini-2.5-flash-lite", "llama-3.3-70b-groq"], "requires_tools": False},
    "vision": {"role": "vision", "preferred": ["gemini-3.1-flash-live-preview", "gemini-2.5-flash", "gpt-4o"], "requires_tools": False},
    "multilingual_indic": {"role": "conversation", "preferred": ["gemini-3.1-flash-live-preview", "sarvam-m", "gemini-2.5-flash"], "requires_tools": False},
    "planning": {"role": "reasoning", "preferred": ["gemini-2.5-flash", "claude-3-7-sonnet"], "requires_tools": True},
    "tool_execution": {"role": "fast", "preferred": ["gemini-2.5-flash", "gpt-4o-mini"], "requires_tools": True},
    "background_task": {"role": "fast", "preferred": ["gemini-2.5-flash-lite", "ollama-local"], "requires_tools": True},
}

EXTENDED_TASK_ROUTING: dict[str, dict[str, Any]] = {
    "deep_research": {"role": "research", "preferred": ["gemini-2.5-flash", "deepseek-reasoner", "claude-3-7-sonnet"], "requires_tools": True},
    "embedding": {"role": "memory", "preferred": ["text-embedding-3-small", "nomic-embed-text"], "requires_tools": False},
    "offline": {"role": "conversation", "preferred": ["ollama-local", "lmstudio-local"], "requires_tools": False},
}

MODEL_CONTEXT_WINDOWS: dict[str, int] = {
    "gemini-3.1-flash-live-preview": 128_000,
    "gemini-2.5-flash": 1_000_000,
    "gemini-2.5-flash-lite": 1_000_000,
    "gpt-4o": 128_000,
    "gpt-4o-mini": 128_000,
    "claude-3-7-sonnet": 200_000,
    "deepseek-chat": 64_000,
    "deepseek-reasoner": 64_000,
    "qwen-2.5-coder-32b": 32_768,
    "llama3.2": 32_768,
}

PROVIDER_REGISTRY: tuple[dict[str, Any], ...] = (
    {"id": "groq", "name": "Groq Inference", "env_key": "GROQ_API_KEY", "base_url": "https://api.groq.com/openai/v1", "default_model": "llama-3.3-70b-versatile", "local": False, "multimodal": False},
    {"id": "openrouter", "name": "OpenRouter", "env_key": "OPENROUTER_API_KEY", "base_url": "https://openrouter.ai/api/v1", "default_model": "openai/gpt-4o-mini", "local": False, "multimodal": True},
    {"id": "nvidia", "name": "NVIDIA NIM", "env_key": "NVIDIA_API_KEY", "base_url": "https://integrate.api.nvidia.com/v1", "default_model": "meta/llama-3.1-70b-instruct", "local": False, "multimodal": False},
    {"id": "deepseek", "name": "DeepSeek", "env_key": "DEEPSEEK_API_KEY", "base_url": "https://api.deepseek.com/v1", "default_model": "deepseek-chat", "local": False, "multimodal": False},
    {"id": "mistral", "name": "Mistral AI", "env_key": "MISTRAL_API_KEY", "base_url": "https://api.mistral.ai/v1", "default_model": "mistral-small-latest", "local": False, "multimodal": False},
    {"id": "xai", "name": "xAI Grok", "env_key": "XAI_API_KEY", "base_url": "https://api.x.ai/v1", "default_model": "grok-2-latest", "local": False, "multimodal": True},
    {"id": "cerebras", "name": "Cerebras", "env_key": "CEREBRAS_API_KEY", "base_url": "https://api.cerebras.ai/v1", "default_model": "llama-3.3-70b", "local": False, "multimodal": False},
    {"id": "together", "name": "Together AI", "env_key": "TOGETHER_API_KEY", "base_url": "https://api.together.xyz/v1", "default_model": "meta-llama/Llama-3.3-70B-Instruct-Turbo", "local": False, "multimodal": False},
    {"id": "fireworks", "name": "Fireworks AI", "env_key": "FIREWORKS_API_KEY", "base_url": "https://api.fireworks.ai/inference/v1", "default_model": "accounts/fireworks/models/llama-v3p3-70b-instruct", "local": False, "multimodal": False},
    {"id": "sambanova", "name": "SambaNova", "env_key": "SAMBANOVA_API_KEY", "base_url": "https://api.sambanova.ai/v1", "default_model": "Meta-Llama-3.3-70B-Instruct", "local": False, "multimodal": False},
    {"id": "huggingface", "name": "Hugging Face Inference", "env_key": "HUGGINGFACE_TOKEN", "base_url": "https://router.huggingface.co/v1", "default_model": "Qwen/Qwen2.5-72B-Instruct", "local": False, "multimodal": False},
    {"id": "aimlapi", "name": "AI/ML API", "env_key": "AIMLAPI_KEY", "base_url": "https://api.aimlapi.com/v1", "default_model": "gpt-4o-mini", "local": False, "multimodal": True},
    {"id": "gemini", "name": "Google Gemini", "env_key": "GEMINI_API_KEY", "base_url": "", "default_model": "gemini-2.5-flash", "local": False, "multimodal": True},
    {"id": "openai", "name": "OpenAI / Compatible", "env_key": "OPENAI_API_KEY", "base_url": "https://api.openai.com/v1", "default_model": "gpt-4o-mini", "local": False, "multimodal": True},
    {"id": "anthropic", "name": "Anthropic Claude", "env_key": "ANTHROPIC_API_KEY", "base_url": "", "default_model": "claude-3-7-sonnet", "local": False, "multimodal": True},
    {"id": "sarvam", "name": "Sarvam AI (Indic)", "env_key": "SARVAM_API_KEY", "base_url": "", "default_model": "sarvam-m", "local": False, "multimodal": False},
    {"id": "qwen", "name": "Qwen (Alibaba DashScope)", "env_key": "QWEN_API_KEY", "base_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "default_model": "qwen-plus", "local": False, "multimodal": True},
    {"id": "ollama", "name": "Ollama / Local", "env_key": "", "base_url": "http://127.0.0.1:11434/v1", "default_model": "llama3.2", "local": True, "multimodal": False},
    {"id": "lmstudio", "name": "LM Studio", "env_key": "", "base_url": "http://127.0.0.1:1234/v1", "default_model": "local-model", "local": True, "multimodal": False},
    {"id": "llamacpp", "name": "llama.cpp Server", "env_key": "", "base_url": "http://127.0.0.1:8080/v1", "default_model": "local-model", "local": True, "multimodal": False},
    {"id": "vllm", "name": "vLLM Server", "env_key": "", "base_url": "http://127.0.0.1:8000/v1", "default_model": "local-model", "local": True, "multimodal": False},
)

_DESTRUCTIVE_TOOLS = frozenset({
    "shutdown_jarvis", "delete_file", "format_drive", "kill_process", "close_all_except",
})


class BrainOrchestrator:
    """Central task router, cooldown tracker, permission gate, and observability ledger."""

    def __init__(self) -> None:
        self._cooldowns: dict[str, float] = {}
        self._metrics: dict[str, dict[str, Any]] = {}
        self._audit_log: list[dict[str, Any]] = []
        self._usage: dict[str, dict[str, int]] = {}

    def mark_cooldown(self, model_id: str, seconds: float = 60.0) -> None:
        self._cooldowns[model_id] = time.time() + max(1.0, seconds)

    def is_in_cooldown(self, model_id: str) -> bool:
        until = self._cooldowns.get(model_id, 0.0)
        if until and time.time() < until:
            return True
        self._cooldowns.pop(model_id, None)
        return False

    def route_task(self, task_type: str, has_vision: bool = False) -> dict[str, Any]:
        spec = (
            TASK_ROUTING_TABLE.get(task_type)
            or EXTENDED_TASK_ROUTING.get(task_type)
            or TASK_ROUTING_TABLE["main_conversation"]
        )
        candidates = list(spec["preferred"])
        if has_vision and task_type != "vision":
            candidates = ["gemini-3.1-flash-live-preview", "gemini-2.5-flash"] + candidates
        selected = next((m for m in candidates if not self.is_in_cooldown(m)), candidates[-1])
        return {
            "task_type": task_type,
            "role": spec["role"],
            "selected_model": selected,
            "fallback_chain": candidates,
            "requires_tools": spec["requires_tools"],
            "context_window": MODEL_CONTEXT_WINDOWS.get(selected, 32_768),
        }

    def record_execution(
        self,
        model_id: str,
        latency_ms: float,
        ok: bool,
        error: str = "",
        *,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ) -> None:
        rec = self._metrics.setdefault(model_id, {"calls": 0, "errors": 0, "avg_latency_ms": 0.0, "last_error": ""})
        n = rec["calls"]
        rec["avg_latency_ms"] = round((rec["avg_latency_ms"] * n + latency_ms) / (n + 1), 2)
        rec["calls"] = n + 1
        if not ok:
            rec["errors"] += 1
            rec["last_error"] = error[:200]
        if prompt_tokens or completion_tokens:
            u = self._usage.setdefault(model_id, {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})
            u["prompt_tokens"] += max(0, int(prompt_tokens))
            u["completion_tokens"] += max(0, int(completion_tokens))
            u["total_tokens"] = u["prompt_tokens"] + u["completion_tokens"]

    def validate_tool_permission(self, tool_name: str, args: dict[str, Any] | None = None, approved: bool = False) -> dict[str, Any]:
        tname = (tool_name or "").strip().lower()
        requires_approval = tname in _DESTRUCTIVE_TOOLS or any(k in tname for k in ("delete", "remove", "shutdown", "wipe"))
        allowed = (not requires_approval) or approved
        entry = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "tool": tname,
            "requires_approval": requires_approval,
            "allowed": allowed,
        }
        self._audit_log.append(entry)
        if len(self._audit_log) > 100:
            self._audit_log = self._audit_log[-100:]
        return entry

    def context_budget_trim(self, messages: list[dict[str, Any]], max_chars: int = 28_000) -> list[dict[str, Any]]:
        """Trim older non-system messages when prompt size exceeds character budget."""
        if not messages:
            return []
        system_msgs = [m for m in messages if m.get("role") == "system"]
        others = [m for m in messages if m.get("role") != "system"]
        total = sum(len(str(m.get("content") or "")) for m in system_msgs)
        kept_rev: list[dict[str, Any]] = []
        for m in reversed(others):
            c_len = len(str(m.get("content") or ""))
            if total + c_len > max_chars and kept_rev:
                break
            total += c_len
            kept_rev.append(m)
        return system_msgs + list(reversed(kept_rev))

    def observability_snapshot(self) -> dict[str, Any]:
        return {
            "cooldowns": {k: round(v - time.time(), 1) for k, v in self._cooldowns.items() if v > time.time()},
            "model_metrics": dict(self._metrics),
            "usage": dict(self._usage),
            "recent_audit": list(self._audit_log[-15:]),
        }

    def build_provider_chain(
        self,
        preferred: str = "",
        *,
        local_first: bool = False,
        offline_only: bool = False,
    ) -> list[dict[str, str]]:
        """Return usable OpenAI-compatible providers, including keyless local runtimes.

        Supports local_first (sorts local runtimes before cloud) and offline_only
        (excludes remote cloud providers completely).
        """
        chain: list[dict[str, str]] = []
        for p in PROVIDER_REGISTRY:
            provider_id = str(p.get("id", "")).lower()
            env_k = p.get("env_key", "")
            base = p.get("base_url", "")
            local = bool(p.get("local"))
            if offline_only and not local:
                continue
            if not base or provider_id in ("gemini", "anthropic", "sarvam"):
                continue

            raw_val = os.getenv(env_k, "").strip() if env_k else ""
            # Keep the first token for providers that accept space-separated backups.
            api_key = raw_val.split()[0] if raw_val else ""
            if local and not api_key:
                api_key = "local-runtime"

            if (api_key or local) and not self.is_in_cooldown(provider_id):
                env_base = os.getenv(f"{provider_id.upper()}_BASE_URL", "").strip()
                if provider_id == "ollama":
                    env_base = os.getenv("OLLAMA_BASE_URL", env_base).strip()
                elif provider_id == "lmstudio":
                    env_base = os.getenv("LMSTUDIO_BASE_URL", env_base).strip()
                elif provider_id == "llamacpp":
                    env_base = os.getenv("LLAMACPP_BASE_URL", env_base).strip()
                elif provider_id == "vllm":
                    env_base = os.getenv("VLLM_BASE_URL", env_base).strip()
                chain.append({
                    "id": provider_id,
                    "name": p["name"],
                    "base_url": (env_base or base).rstrip("/"),
                    "api_key": api_key,
                    "model": os.getenv(f"{provider_id.upper()}_MODEL", p["default_model"]).strip(),
                    "local": "1" if local else "0",
                })

        if local_first:
            chain.sort(key=lambda item: 0 if item.get("local") == "1" else 1)
        if preferred:
            preferred_id = preferred.strip().lower()
            chain.sort(key=lambda item: 0 if item["id"] == preferred_id else 1)
        return chain


_ORCHESTRATOR = BrainOrchestrator()


def get_orchestrator() -> BrainOrchestrator:
    return _ORCHESTRATOR


def get_gateway_tools_for_brain(agent_role: str = "owner", domain: str = "") -> list[dict[str, Any]]:
    """Return unified FastMCP 4 tool declarations filtered by caller agent_role."""
    try:
        from core.mcp.gateway import get_gateway
        gw = get_gateway()
        gw.initialize()
        if domain:
            return gw.list_registry(agent_role=agent_role, domain=domain)
        return gw.tool_declarations(agent_role=agent_role)
    except Exception:
        return []


def execute_brain_tool(
    tool_name: str,
    arguments: dict[str, Any] | None = None,
    *,
    actor: str = "brain",
    agent_role: str = "owner",
    approval_id: str = "",
) -> dict[str, Any]:
    """Execute a tool through AYAT's FastMCP 4 central gateway for any AI brain."""
    from core.mcp.gateway import get_gateway
    return get_gateway().invoke_tool_sync(
        tool_name,
        arguments or {},
        actor=actor,
        agent_role=agent_role,
        authenticated=True,
        approval_id=approval_id,
    )


def get_brain_status() -> dict[str, Any]:
    """Return live configuration and per-role routing from memory/config_manager.py."""
    from memory.config_manager import get_thinking_enabled, is_configured, load_api_keys

    cfg = load_api_keys()
    local_only = bool(cfg.get("local_only", False))
    prov = cfg.get("providers") or {}
    active_provider = prov.get("active") or ("Local / Custom" if local_only else "Google Gemini Live")
    has_key = is_configured()
    thinking = get_thinking_enabled()
    custom_llm = prov.get("llm_model") or ""
    coding_prov = prov.get("coding_provider") or active_provider

    roles_out = []
    for r in BRAIN_ROLES:
        model = custom_llm if (local_only and custom_llm) else r.default_model
        provider = str(coding_prov) if (r.key == "coding" and coding_prov != active_provider) else str(active_provider)
        state = "READY" if (has_key or local_only) else "UNCONFIGURED"
        roles_out.append({
            "key": r.key,
            "title": r.title,
            "purpose": r.purpose,
            "model": model,
            "provider": provider,
            "context_limit": r.context_limit,
            "capabilities": r.capabilities,
            "state": state,
        })

    providers_status = []
    for p in PROVIDER_REGISTRY:
        configured = (p["id"] == "gemini" and has_key) or (bool(p["env_key"]) and bool(os.getenv(p["env_key"], "").strip())) or p["local"]
        providers_status.append({**p, "configured": configured})

    gw_summary: dict[str, Any] = {}
    try:
        from core.mcp.gateway import get_gateway
        gw = get_gateway()
        gw.initialize()
        gw_summary = gw.health_snapshot()
    except Exception as exc:
        gw_summary = {"ok": False, "error": str(exc)}

    return {
        "active_provider": str(active_provider),
        "has_key": has_key,
        "local_only": local_only,
        "thinking_enabled": thinking,
        "policy_mode": str(cfg.get("policy_mode", "balanced") or "balanced"),
        "fallback_order": [
            str(active_provider),
            "Configured OpenAI-Compatible Provider (providers/llm_openai.py)",
            "Local Offline Pipeline (providers/engine_pipeline.py)",
        ],
        "roles": roles_out,
        "providers": providers_status,
        "observability": _ORCHESTRATOR.observability_snapshot(),
        "gateway": gw_summary,
    }


def test_provider_connection(provider_id: str) -> dict[str, Any]:
    """Execute a real, lightweight authenticated API check against a configured provider."""
    import httpx
    from memory.config_manager import load_api_keys

    pid = (provider_id or "").strip().lower()
    spec = next((p for p in PROVIDER_REGISTRY if p["id"] == pid), None)
    if not spec:
        return {"ok": False, "provider": pid, "status": "FAILED", "error": f"Unknown provider: {pid}"}

    cfg = load_api_keys()
    env_key = spec.get("env_key", "")
    api_key = (os.getenv(env_key, "") or "").strip() if env_key else ""
    if pid == "gemini" and not api_key:
        api_key = str(cfg.get("gemini_api_key", "") or "").strip()
    # Guard against accidental space-separated multiple keys
    if " " in api_key:
        api_key = api_key.split()[0].strip()

    if not spec.get("local") and not api_key:
        return {
            "ok": False,
            "provider": pid,
            "name": spec["name"],
            "status": "NOT_CONFIGURED",
            "model": spec["default_model"],
            "latency_ms": 0.0,
            "error": f"Missing {env_key} in environment or config",
        }

    t0 = time.perf_counter()
    try:
        if pid == "ollama":
            r = httpx.get("http://127.0.0.1:11434/api/tags", timeout=3.0)
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            if r.status_code == 200:
                models = [m.get("name") for m in r.json().get("models", [])]
                return {"ok": True, "provider": pid, "name": spec["name"], "status": "CONNECTED", "model": models[0] if models else spec["default_model"], "latency_ms": ms, "discovered_models": models[:10]}
            return {"ok": False, "provider": pid, "name": spec["name"], "status": "FAILED", "model": spec["default_model"], "latency_ms": ms, "error": f"HTTP {r.status_code}"}

        if pid == "gemini":
            if not api_key.startswith("AIza"):
                return {"ok": False, "provider": pid, "name": spec["name"], "status": "FAILED", "model": spec["default_model"], "latency_ms": 0.0, "error": "Gemini REST key must start with AIza"}
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{spec['default_model']}:generateContent?key={api_key}"
            r = httpx.post(url, json={"contents": [{"parts": [{"text": "Reply OK"}]}], "generationConfig": {"maxOutputTokens": 4}}, timeout=10.0)
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            if r.status_code == 200:
                return {"ok": True, "provider": pid, "name": spec["name"], "status": "CONNECTED", "model": spec["default_model"], "latency_ms": ms}
            return {"ok": False, "provider": pid, "name": spec["name"], "status": "FAILED", "model": spec["default_model"], "latency_ms": ms, "error": f"HTTP {r.status_code}"}

        base_url = spec.get("base_url", "").rstrip("/")
        if not base_url:
            return {"ok": False, "provider": pid, "name": spec["name"], "status": "NOT_CONFIGURED", "model": spec["default_model"], "latency_ms": 0.0, "error": "Provider requires custom REST adapter"}

        r = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            json={"model": spec["default_model"], "messages": [{"role": "user", "content": "Reply OK"}], "max_tokens": 4},
            timeout=12.0,
        )
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        if r.status_code == 200:
            data = r.json()
            return {
                "ok": True,
                "provider": pid,
                "name": spec["name"],
                "status": "CONNECTED",
                "model": data.get("model", spec["default_model"]),
                "latency_ms": ms,
                "usage": data.get("usage"),
            }
        return {"ok": False, "provider": pid, "name": spec["name"], "status": "FAILED", "model": spec["default_model"], "latency_ms": ms, "error": f"HTTP {r.status_code}"}
    except Exception as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {"ok": False, "provider": pid, "name": spec["name"], "status": "FAILED", "model": spec["default_model"], "latency_ms": ms, "error": type(exc).__name__}


def discover_provider_models(provider_id: str) -> dict[str, Any]:
    """Query live model listing from an AI provider without inventing unavailable models."""
    import httpx
    from memory.config_manager import load_api_keys

    pid = (provider_id or "").strip().lower()
    spec = next((p for p in PROVIDER_REGISTRY if p["id"] == pid), None)
    if not spec:
        return {"ok": False, "provider": pid, "models": [], "error": f"Unknown provider: {pid}"}

    cfg = load_api_keys()
    env_key = spec.get("env_key", "")
    api_key = (os.getenv(env_key, "") or "").strip() if env_key else ""
    if pid == "gemini" and not api_key:
        api_key = str(cfg.get("gemini_api_key", "") or "").strip()
    if " " in api_key:
        api_key = api_key.split()[0].strip()

    if not spec.get("local") and not api_key:
        return {"ok": False, "provider": pid, "status": "NOT_CONFIGURED", "models": [], "error": f"Missing {env_key}"}

    try:
        if pid == "ollama":
            r = httpx.get("http://127.0.0.1:11434/api/tags", timeout=4.0, trust_env=False)
            if r.status_code == 200:
                models = [{"id": m.get("name", ""), "owned_by": "ollama"} for m in r.json().get("models", []) if m.get("name")]
                return {"ok": True, "provider": pid, "status": "DISCOVERED", "models": models[:40]}
            return {"ok": False, "provider": pid, "status": "FAILED", "models": [], "error": f"HTTP {r.status_code}"}

        if pid == "gemini":
            if not api_key.startswith("AIza"):
                return {"ok": False, "provider": pid, "status": "FAILED", "models": [], "error": "Gemini REST key must start with AIza"}
            r = httpx.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}", timeout=8.0)
            if r.status_code == 200:
                models = [
                    {"id": str(m.get("name", "")).removeprefix("models/"), "context_window": m.get("inputTokenLimit")}
                    for m in r.json().get("models", [])
                    if m.get("name")
                ]
                return {"ok": True, "provider": pid, "status": "DISCOVERED", "models": models[:50]}
            return {"ok": False, "provider": pid, "status": "FAILED", "models": [], "error": f"HTTP {r.status_code}"}

        base_url = spec.get("base_url", "").rstrip("/")
        if not base_url:
            return {"ok": False, "provider": pid, "status": "NOT_SUPPORTED", "models": [], "error": "No OpenAI-compatible /models endpoint"}

        r = httpx.get(
            f"{base_url}/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=10.0,
        )
        if r.status_code == 200:
            rows = r.json().get("data", []) or []
            models = [{"id": str(m.get("id", "")), "owned_by": m.get("owned_by", pid)} for m in rows if m.get("id")]
            return {"ok": True, "provider": pid, "status": "DISCOVERED", "models": models[:60]}
        return {"ok": False, "provider": pid, "status": "FAILED", "models": [], "error": f"HTTP {r.status_code}"}
    except Exception as exc:
        return {"ok": False, "provider": pid, "status": "FAILED", "models": [], "error": type(exc).__name__}


MODEL_CAPABILITY_PROFILES: dict[str, dict[str, Any]] = {
    "gemini": {"tools": True, "streaming": True, "vision": True, "local": False, "cost_tier": "freemium_api"},
    "openai": {"tools": True, "streaming": True, "vision": True, "local": False, "cost_tier": "paid_api"},
    "anthropic": {"tools": True, "streaming": True, "vision": True, "local": False, "cost_tier": "paid_api"},
    "openrouter": {"tools": True, "streaming": True, "vision": True, "local": False, "cost_tier": "mixed_api"},
    "deepseek": {"tools": True, "streaming": True, "vision": False, "local": False, "cost_tier": "low_paid_api"},
    "groq": {"tools": True, "streaming": True, "vision": False, "local": False, "cost_tier": "free_tier_api"},
    "qwen": {"tools": True, "streaming": True, "vision": True, "local": False, "cost_tier": "api"},
    "mistral": {"tools": True, "streaming": True, "vision": False, "local": False, "cost_tier": "api"},
    "ollama": {"tools": True, "streaming": True, "vision": False, "local": True, "cost_tier": "free_local"},
    "lmstudio": {"tools": True, "streaming": True, "vision": False, "local": True, "cost_tier": "free_local"},
    "llamacpp": {"tools": True, "streaming": True, "vision": False, "local": True, "cost_tier": "free_local"},
    "vllm": {"tools": True, "streaming": True, "vision": False, "local": True, "cost_tier": "free_local"},
}


def select_resilient_provider(
    task_type: str = "chat",
    *,
    preferred: str = "",
    local_first: bool = False,
    offline_only: bool = False,
    probe_fn: Any = None,
) -> dict[str, Any]:
    """Select first healthy eligible provider for a task, failing over & logging cooldowns."""
    orch = get_orchestrator()
    chain = orch.build_provider_chain(preferred=preferred, local_first=local_first, offline_only=offline_only)
    failed_attempts: list[dict[str, str]] = []

    for candidate in chain:
        pid = candidate["id"]
        if probe_fn is not None:
            res = probe_fn(candidate)
            ok = bool(isinstance(res, dict) and res.get("ok"))
            err = str((res or {}).get("error") or (res or {}).get("status") or "probe_failed") if isinstance(res, dict) else "probe_failed"
        else:
            ok = True
            err = ""
        if ok:
            orch.record_execution(pid, 0.0, True)
            try:
                from core import event_bus
                event_bus.publish(
                    "brain.provider_selected",
                    "brain_orchestrator",
                    {"task_type": task_type, "provider": pid, "fallbacks": len(failed_attempts)},
                    provider=pid,
                    action="select_resilient_provider",
                    status="COMPLETED",
                    summary=f"Selected provider {pid} for {task_type} ({len(failed_attempts)} fallback(s))",
                )
            except Exception:
                pass
            return {
                "ok": True,
                "provider": candidate,
                "capabilities": MODEL_CAPABILITY_PROFILES.get(pid, {"local": candidate.get("local") == "1"}),
                "failed_attempts": failed_attempts,
            }
        orch.mark_cooldown(pid, 60.0)
        orch.record_execution(pid, 0.0, False, error=err)
        failed_attempts.append({"provider": pid, "error": err})

    return {"ok": False, "status": "NO_ELIGIBLE_PROVIDER", "provider": None, "failed_attempts": failed_attempts}
