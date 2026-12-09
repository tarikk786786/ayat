# Brain and Provider Routing (`core/brain_orchestrator.py` & `core/conversation_engine.py`)

## 1. Unified 8-Brain Cognitive Architecture
- **Roles:** `conversation`, `reasoning`, `coding`, `research`, `vision`, `memory`, `fast`, `review`.
- **Task Routing:** 10 core routes (`main_conversation`, `complex_reasoning`, `coding`, `research`, `quick_response`, `vision`, `multilingual_indic`, `planning`, `tool_execution`, `background_task`) plus extended profiles (`deep_research`, `embedding`, `offline`).
- **Context Budget:** `MODEL_CONTEXT_WINDOWS` and `context_budget_trim()` preserve system instructions and recent turns within bounded prompt budgets.

## 2. Pluggable Providers & Modes
- **Supported Runtimes:** Gemini (Live + REST ladder via `core/gemini.py`), OpenAI-compatible, Anthropic Claude, DeepSeek, Qwen, Mistral, Groq, xAI Grok, OpenRouter, Together AI, Fireworks, Cerebras, SambaNova, NVIDIA NIM, Hugging Face Inference, AI/ML API, Sarvam AI, plus local keyless runtimes (**Ollama**, **LM Studio**, **llama.cpp**, **vLLM**).
- **Routing Modes:**
  - `local_first` / `local_only`: prioritizes local OpenAI-compatible runtimes and honors `providers.llm_model`.
  - `offline_only` (`AYAT_OFFLINE_MODE=1`): excludes cloud endpoints and falls back cleanly to local runtimes or `_local_companion_reply()`.
- **Telemetry & Cooldowns:** `BrainOrchestrator.record_execution()` tracks call counts, average latency, errors, and token usage (`prompt_tokens`, `completion_tokens`) across both `conversation_engine` and `core/tasks/brain.py`.
