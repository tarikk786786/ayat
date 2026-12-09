# AYAT Voice Barge-in — Implementation Note

## Scope

This note records the browser conversation-panel cancellation boundary. It does not claim server-side inference cancellation or full-duplex streaming.

## Previous behavior

The Stop action paused and detached the current HTML audio element. Activating the microphone also stopped current playback, but pending `/api/chat` and `/api/voice/synthesize` requests were not cancelled. A delayed response could therefore arrive after the user interrupted AYAT and begin speaking unexpectedly.

## Current behavior

- The conversation panel owns separate AbortControllers for chat and speech synthesis requests.
- Stop cancels both pending requests and current audio playback.
- Activating the microphone performs the same cancellation before opening the input stream.
- Aborted requests do not surface as user-facing errors.
- Component unmount aborts pending requests and releases the microphone/audio resources.
- The microphone UI copy now describes the supported spoken interaction modes as Hinglish and Urdu.

## Boundaries and remaining work

- Browser fetch cancellation prevents the client from consuming a stale response; it does not prove that the Python server, remote LLM provider, or TTS provider stopped its already-started computation. Chat and TTS endpoints now run their synchronous provider/model work in worker threads so the ASGI event loop remains responsive, but cancelling the HTTP request still does not forcibly stop that worker or remote provider.
- The current capture path is utterance-based MediaRecorder plus server-side ASR, not continuous full-duplex audio.
- The current audio analyser provides amplitude-driven avatar activity, not phoneme/viseme lip synchronization.
- Validate rapid interrupt/restart races, browser permissions, and Windows microphone/speaker behavior on a real device before treating barge-in as production verified.

## Verification

The frontend TypeScript/build workflow is triggered by the branch update. Its result must be checked on the commit containing this note before claiming success. Hardware and provider cancellation tests remain manual.
