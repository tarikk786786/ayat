"""core/skill_smoke.py — Real skill smoke probes for Phase D.

A skill manifest may declare:

    "smoke": {
      "module": "core.skill_smoke",
      "callable": "probe_echo",
      "kwargs": {"message": "ok"}
    }

Only allowlisted modules may be imported. Probes must be pure/read-only —
no network writes, no file mutation, no shell.
"""
from __future__ import annotations

import importlib
import inspect
from typing import Any

# Modules that skill smoke may import. Keep this tight.
_ALLOWED_MODULE_PREFIXES = (
    "core.skill_smoke",
    "core.islamic_knowledge",
    "actions.system_monitor",
)

_BUILTIN_PROBES: dict[str, dict[str, Any]] = {
    "ayat_echo_smoke": {
        "module": "core.skill_smoke",
        "callable": "probe_echo",
        "kwargs": {"message": "Assalamu Alaikum"},
    },
    "islamic_knowledge": {
        "module": "core.islamic_knowledge",
        "callable": "approx_hijri_date",
        "kwargs": {},
    },
    "live_system_telemetry": {
        "module": "core.skill_smoke",
        "callable": "probe_telemetry",
        "kwargs": {},
    },
}


def probe_echo(message: str = "ping") -> str:
    """Canonical fixture probe — proves smoke invoke actually ran."""
    text = (message or "").strip() or "ping"
    return f"AYAT skill smoke: {text[:200]}"


def probe_telemetry() -> dict[str, Any]:
    """Read-only CPU snapshot for the live_system_telemetry skill."""
    import psutil

    return {
        "cpu_percent": float(psutil.cpu_percent(interval=0.05)),
        "ok": True,
    }


def resolve_smoke_spec(slug: str, manifest: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Return a smoke spec from the manifest or built-in map."""
    data = manifest or {}
    raw = data.get("smoke")
    if isinstance(raw, dict) and raw.get("module") and raw.get("callable"):
        return {
            "module": str(raw["module"]).strip(),
            "callable": str(raw["callable"]).strip(),
            "kwargs": raw.get("kwargs") if isinstance(raw.get("kwargs"), dict) else {},
            "source": "manifest",
        }
    builtin = _BUILTIN_PROBES.get(slug) or _BUILTIN_PROBES.get(str(data.get("name") or ""))
    if builtin:
        return {**builtin, "source": "builtin"}
    return None


def _module_allowed(module: str) -> bool:
    return any(module == p or module.startswith(p + ".") for p in _ALLOWED_MODULE_PREFIXES)


def run_smoke_probe(spec: dict[str, Any]) -> dict[str, Any]:
    """Import and call one allowlisted probe. Never executes arbitrary paths."""
    module_name = str(spec.get("module") or "").strip()
    callable_name = str(spec.get("callable") or "").strip()
    kwargs = spec.get("kwargs") if isinstance(spec.get("kwargs"), dict) else {}

    if not module_name or not callable_name:
        return {"ok": False, "error": "Smoke spec missing module/callable"}
    if not _module_allowed(module_name):
        return {
            "ok": False,
            "error": f"Smoke module {module_name!r} is not allowlisted",
        }
    if not callable_name.isidentifier():
        return {"ok": False, "error": "callable name must be a Python identifier"}

    try:
        mod = importlib.import_module(module_name)
        fn = getattr(mod, callable_name, None)
        if fn is None or not callable(fn):
            return {"ok": False, "error": f"{module_name}.{callable_name} is not callable"}
        # Reject unexpected kwargs rather than silently dropping them.
        sig = inspect.signature(fn)
        accepts_var_kw = any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        )
        if not accepts_var_kw:
            unknown = set(kwargs) - set(sig.parameters)
            if unknown:
                return {"ok": False, "error": f"Unexpected smoke kwargs: {sorted(unknown)}"}
        result = fn(**kwargs)
        preview = result
        if isinstance(result, (dict, list)):
            preview = str(result)[:500]
        elif not isinstance(result, (str, int, float, bool, type(None))):
            preview = repr(result)[:500]
        else:
            preview = result if not isinstance(result, str) else result[:500]
        return {
            "ok": True,
            "module": module_name,
            "callable": callable_name,
            "source": spec.get("source", "manifest"),
            "result_preview": preview,
        }
    except Exception as exc:
        return {
            "ok": False,
            "module": module_name,
            "callable": callable_name,
            "error": f"{type(exc).__name__}: {str(exc)[:300]}",
        }
