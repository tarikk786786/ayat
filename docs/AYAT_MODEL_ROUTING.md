# AYAT — Model Routing

## Current

- `TASK_ROUTING_TABLE` maps task types → preferred model name strings.
- `build_provider_chain()` builds OpenAI-compatible HTTP targets from env keys.
- **Bug:** local Ollama (`env_key=""`) never enters the chain on `main`.
- `route_task()` does not verify the selected model is actually available.
- Desktop Live uses Gemini Live separately from this table.
- Web chat tries chain → Gemini text → local companion script.

## Decisions

1. **Do not require LiteLLM** to ship Phase C. Evaluate LiteLLM in Phase Two as an optional gateway if multi-provider ops (retries, cost, streaming normalization) become painful.
2. Keep provider adapters under `providers/` and registry in `brain_orchestrator.py`.
3. Extend registry entries with capability flags: `tools`, `vision`, `audio`, `structured`, `local`, `context_window`, `cost_class`, `latency_class`.
4. Selection algorithm: filter by required capabilities → prefer user routing rules → prefer local-only mode → exclude cooldowns/unhealthy → pick lowest sufficient tier → record choice on ExecutionRecord.
5. Never choose “largest parameters” as a heuristic.
6. Support `OLLAMA_BASE_URL` / `OLLAMA_MODEL` and keyless local placeholder auth (PR #1 pattern).
7. Resource profiles constrain max model size.

## Fallback

Ordered tries with cooldown (already present). Exhaustion → honest local companion or explicit error — never silent empty success.

## Tests

- Local provider appears without cloud key
- Preferred provider sorted first
- Cooldown skips unhealthy provider
- Vision task prefers multimodal-capable entry
- Fallback chain records failures
