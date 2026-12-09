# Voice Cancellation, Barge-In, and Turn Safety

## 1. Multi-Layer Cancellation Architecture
1. **Turn Generation Guard (`ConversationPanel.tsx`):** `turnGenerationRef` increments monotonically on every new message, Stop/Interrupt click, mic takeover, or component unmount. Any delayed fetch, STT, or TTS continuation checks `turnGenerationRef.current === turnGeneration` before updating UI or starting playback.
2. **Separate Request AbortControllers:** Chat (`/api/chat`), transcription (`/api/voice/transcribe`), and TTS synthesis (`/api/voice/synthesize`) each have dedicated `AbortController` instances so stopping or interrupting aborts in-flight browser requests cleanly.
3. **Backend Cooperative Cancellation (`dashboard/server.py` & `core/conversation_engine.py`):**
   - Each chat turn sends a validated `turn_id` registered in `_CHAT_TURNS`.
   - `/api/chat/cancel` sets the per-turn `threading.Event`.
   - `chat_turn()` and `_try_llm_reply()` check `cancel_event.is_set()` before analysis, before/after every provider attempt, and before assistant message persistence.
4. **Audio & Microphone Resource Cleanup:**
   - Stop / unmount / mic failure stops active `MediaRecorder`, stops all `MediaStream` tracks, closes `AudioContext`, cancels `requestAnimationFrame` meters and VAD timers, and clears playback `AudioBufferSourceNode`.

## 2. Known Honest Limitation
- Aborting an HTTP request or setting a cooperative `threading.Event` does not forcibly terminate an already-running synchronous HTTP request inside an external provider SDK; that worker thread completes or times out (`req_timeout`), after which its stale result is discarded before persistence or playback.
