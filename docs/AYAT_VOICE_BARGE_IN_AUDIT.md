# AYAT Voice Barge-in — Implementation Note

## Scope

This note records the browser conversation-panel cancellation boundary. It does not claim server-side inference cancellation or full-duplex streaming.

## Previous behavior

The Stop action paused and detached the current HTML audio element. Activating the microphone also stopped current playback, but pending `/api/chat` and `/api/voice/synthesize` requests were not cancelled. A delayed response could therefore arrive after the user interrupted AYAT and begin speaking unexpectedly.

## Current behavior

- The conversation panel owns separate AbortControllers for chat, speech synthesis, and speech transcription requests.
- A monotonic turn-generation token invalidates every continuation belonging to an interrupted or superseded turn.
- Stop cancels pending browser chat, TTS, and transcription fetches, stops local playback, and stops an active recording.
- Activating the microphone cancels the previous turn before capture; a late getUserMedia permission result is immediately released if that mic session is already stale.
- Chat, transcription, and audio callbacks check the active generation before updating UI state or starting playback; delayed idle timers cannot overwrite a newer turn.
- Starting a new typed turn aborts any still-pending transcription request.
- Aborted/stale requests do not surface as user-facing errors.
- Component unmount invalidates the active generation, aborts pending requests, and releases microphone/audio resources.
- The microphone UI copy now describes the supported spoken interaction modes as Hinglish and Urdu.

## Boundaries and remaining work

- Browser fetch cancellation prevents the client from consuming a stale response; it does not prove that the Python server, remote LLM provider, or TTS provider stopped its already-started computation. Chat and TTS endpoints now run their synchronous provider/model work in worker threads so the ASGI event loop remains responsive, but cancelling the HTTP request still does not forcibly stop that worker or remote provider.
- The current capture path is utterance-based MediaRecorder plus server-side ASR, not continuous full-duplex audio.
- The current audio analyser provides amplitude-driven avatar activity, not phoneme/viseme lip synchronization.
- Frontend generation guards reduce stale-response races, but browser/device E2E is still required to validate rapid interrupt/restart, permission prompts, audio playback, and Windows microphone/speaker behavior.

## Verification

The frontend TypeScript/build workflow is triggered by the branch update. Check the run on the final commit before claiming success. Hardware, browser race E2E, and provider cancellation tests remain manual/not yet verified.


## Cooperative backend cancellation (2026-12-09)

- Each browser chat turn now carries a unique turn_id.
- The authenticated POST /api/chat/cancel endpoint sets a per-turn threading.Event registered by the chat endpoint.
- chat_turn and the provider-routing layer check the cancellation event before work, between provider fallbacks, after synchronous provider calls return, and before assistant-message persistence.
- The browser sends a cancellation signal on Stop, mic takeover, and component unmount, independently of aborting its own fetch.
- This is cooperative cancellation, not guaranteed interruption of an in-flight blocking network call: a provider call already executing may continue until its configured timeout/response. Gemini's current synchronous helper has the same limitation. No claim of immediate provider termination is made.
- A pre-cancelled turn exits before emotion analysis, provider routing, or message persistence. A dedicated regression test covers this boundary.
- True streaming ASR, streamed TTS, browser E2E interruption races, and Windows device validation remain separate follow-up work.
