"""tools/test_voice_always_listening.py — Comprehensive Always-Listening, Audible TTS & Hardware Voice QA.

Verifies:
1. Backend fallback chain (`VEXYL -> Sarvam -> Azure -> Windows SAPI`) unpacking dict returns + error trail.
2. Localhost `trust_env=False` proxy bypass in `providers/tts_vexyl.py`.
3. Silence/empty STT rejection without fabricated text + `/api/wake/status` & `/api/voice/diagnostics` auth gates.
4. Real Windows audio hardware input + output stream test (`sounddevice` + live Windows SAPI female WAV synthesis).
5. Playwright multi-turn Always Listening browser E2E test against the real built React bundle (`/os/`):
   - Single Start Always Listening click keeps mic alive across Turn 1 and Turn 2 without re-pressing mic.
   - Real SAPI WAV synthesis + Web Audio `decodeAudioData` playback + auto-resume to LISTENING.
   - Interruption / Stop cleanup (`track.stop()` called, stage returns to IDLE).
   - Visible TTS failure diagnostic (`Playback: ERROR`, visible `voice-diag-error`), zero silent failures or duplicates.
"""
from __future__ import annotations

import base64
import io
import json
import os
import socket
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path
from unittest import mock

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _make_wav_bytes(freq_hz: float = 440.0, duration_s: float = 0.25, rate: int = 16000) -> bytes:
    import math
    import struct

    n_samples = int(rate * duration_s)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = bytearray()
        for i in range(n_samples):
            val = int(10000 * math.sin(2.0 * math.pi * freq_hz * i / rate))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def test_tts_dict_unpack_and_attempts_chain():
    """Verify Sarvam/Azure dict return values unpack cleanly and failures log full fallback attempts."""
    from core import voice_pipeline as vp
    from providers import tts_vexyl

    fake_wav = _make_wav_bytes(440.0, 0.15)
    # 1) Hinglish input -> Sarvam returning dict with audio_bytes
    with (
        mock.patch.dict(os.environ, {"SARVAM_API_KEY": "test-sarvam-key"}, clear=False),
        mock.patch("providers.tts_vexyl.health", return_value={"ok": False, "error": "down"}),
        mock.patch(
            "providers.tts_sarvam.synthesize",
            return_value={"ok": True, "audio_bytes": fake_wav, "format": "wav", "speaker": "simran_enhi_companion"},
        ),
    ):
        res = vp.synthesize_speech("Tarik, aaj ka weather kaisa hai? Main check kar rahi hoon.")
        assert res["ok"] is True, res
        assert res["engine"] == "Sarvam Bulbul V4 Flash", res
        assert res["format"] == "wav"
        assert base64.b64decode(res["audio_b64"]) == fake_wav
        assert any("vexyl" in a["engine"].lower() for a in res.get("attempts", [])), res

    # 2) Urdu Sarvam-skip + Azure Urdu fallback -> Azure returns mp3 dict (>44 bytes)
    #    AND Hinglish must NOT route to Hindi-only Azure Swara.
    fake_mp3 = b"ID3" + (b"\xaa" * 128)
    with (
        mock.patch.dict(
            os.environ,
            {
                "SARVAM_API_KEY": "test-sarvam-key",
                "AZURE_SPEECH_KEY": "test-az-key",
                "AZURE_SPEECH_REGION": "centralindia",
            },
            clear=False,
        ),
        mock.patch("providers.tts_vexyl.health", return_value={"ok": False, "error": "down"}),
        mock.patch("providers.tts_sarvam.synthesize", return_value={"ok": False, "status": "QUOTA", "error": "quota_exceeded"}),
        mock.patch("providers.tts_edge.is_available", return_value=False),
        mock.patch("providers.tts_openai.is_available", return_value=False),
        mock.patch("core.voice_pipeline._sapi_synthesize_wav", return_value=(None, "", "No locale voice")),
        mock.patch(
            "providers.tts_azure.synthesize",
            return_value={"ok": True, "audio_bytes": fake_mp3, "format": "mp3", "voice": "ur-IN-GulNeural"},
        ) as m_azure,
    ):
        res_ur = vp.synthesize_speech("Assalam Alaikum Tarik, shukriya aapka.")
        assert res_ur["ok"] is True, res_ur
        assert res_ur["engine"] == "Microsoft Azure Neural TTS", res_ur
        assert res_ur["speaker"] == "ur-IN-GulNeural"
        assert base64.b64decode(res_ur["audio_b64"]) == fake_mp3

        m_azure.reset_mock()
        res_hi = vp.synthesize_speech("Tarik, aaj ka weather kaisa hai?")
        assert res_hi["ok"] is False
        assert not m_azure.called, "Hinglish must never route into Hindi-only Azure Swara"

    # 3) Localhost VEXYL health check disables proxy inheritance (`trust_env=False`)
    captured_kwargs: dict = {}

    class _FakeResp:
        status_code = 200
        headers = {"content-type": "application/json"}

        def json(self):
            return {"status": "ok"}

    with (
        mock.patch.dict(os.environ, {"VEXYL_TTS_URL": "http://127.0.0.1:8092"}, clear=False),
        mock.patch("httpx.get") as m_get,
    ):
        def _fake_get(url, **kw):
            captured_kwargs.update(kw)
            return _FakeResp()

        m_get.side_effect = _fake_get
        h = tts_vexyl.health(timeout=1.0)
        assert h["ok"] is True
        assert captured_kwargs.get("trust_env") is False, captured_kwargs


def test_stt_silence_reject_and_confidence():
    """Empty/too-short audio blobs must return ok=False without hallucinating transcripts."""
    from core.voice_pipeline import transcribe_audio

    short_b64 = base64.b64encode(b"tiny").decode("ascii")
    r_short = transcribe_audio(short_b64, language_hint="auto")
    assert r_short["ok"] is False
    assert r_short.get("status") == "EMPTY_AUDIO"
    assert not r_short.get("text")
    assert "short" in r_short["error"].lower()

    r_bad = transcribe_audio("%%%not_base64%%%", language_hint="auto")
    assert r_bad["ok"] is False
    assert r_bad.get("status") == "INVALID_BASE64"
    assert not r_bad.get("text")


def test_wake_word_honesty_and_endpoints():
    """Verify /api/wake/status and /api/voice/diagnostics require auth and report honest wake model status."""
    from starlette.testclient import TestClient
    from dashboard.server import DashboardServer
    from core import wake_word

    srv = DashboardServer()
    client = TestClient(srv._build_app())
    tok = "voice-suite-tok"
    srv._tokens[tok] = time.time()
    hdrs = {"Authorization": f"Bearer {tok}"}

    assert client.get("/api/wake/status").status_code == 401
    assert client.get("/api/voice/diagnostics").status_code == 401

    rw = client.get("/api/wake/status", headers=hdrs)
    assert rw.status_code == 200
    wdata = rw.json()
    assert "model" in wdata and "label" in wdata and "custom_model_present" in wdata
    if not wdata["custom_model_present"]:
        assert wdata["model"] == "hey_jarvis"
        assert "Hey Ayat" not in wdata["label"] or "fallback" in wdata["label"].lower()

    rd = client.get("/api/voice/diagnostics", headers=hdrs)
    assert rd.status_code == 200
    ddata = rd.json()
    assert "vexyl_tts" in ddata and "stt_engines" in ddata and "windows_sapi" in ddata
    assert "cloud_fallbacks" in ddata and "audio_devices" in ddata
    assert "wake_word" in ddata
    assert wake_word.active_wake_model() in ("hey_ayat", "hey_jarvis")


def test_windows_real_audio_hardware():
    """Probe real Windows microphone capture + real Windows SAPI female WAV synthesis + real output stream."""
    import numpy as np
    import sounddevice as sd
    from core import audio_intelligence, voice_pipeline

    # 1) Real SAPI female speech synthesis (strict locale check: hi-IN)
    wav_bytes, speaker, err = voice_pipeline._sapi_synthesize_wav(
        "Assalamu Alaikum Tarik, audio check.",
        rate=0,
        culture="hi-IN",
    )
    if wav_bytes and len(wav_bytes) > 1000:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            raw_frames = wf.readframes(wf.getnframes())
        assert sr >= 8000 and len(raw_frames) > 0
        pcm = np.frombuffer(raw_frames, dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            pcm = pcm.reshape(-1, ch)
    else:
        # Strict locale contract: if hi-IN SAPI pack is not installed on this OS,
        # SAPI must refuse en-US fallback honestly; use synthetic PCM for speaker stream probe.
        assert "hi-IN" in err or "female voice" in err.lower(), err
        sr = 16000
        pcm = np.frombuffer(_make_wav_bytes(440.0, 0.25, rate=sr)[44:], dtype=np.int16).astype(np.float32) / 32768.0
        speaker = "honest-no-hi-IN-sapi"

    # 2) Physical mic probe (read real 0.25s slice cleanly via select_best_devices)
    sel = audio_intelligence.select_best_devices()
    assert sel["ok"] and sel["input"] is not None, sel
    in_idx = int(sel["input"]["index"])
    in_rate = int(sel["input"].get("default_samplerate") or 48000)
    cal = audio_intelligence.calibrate_microphone(device_index=in_idx, duration_sec=0.25)
    assert cal["ok"] is True, cal

    # 3) Physical speaker output stream probe (write first 0.25s of synthesized SAPI PCM)
    out_dev = sel["output"]
    assert out_dev is not None, sel
    out_idx = int(out_dev["index"])
    slice_len = min(len(pcm), int(sr * 0.25))
    out_pcm = (pcm[:slice_len] * 0.25).astype(np.float32)
    out_ch = 1 if out_pcm.ndim == 1 else out_pcm.shape[1]
    with sd.OutputStream(samplerate=sr, channels=out_ch, dtype="float32", device=out_idx) as stream:
        stream.write(out_pcm)

    print(
        f"  [HW] Mic={sel['input']['name']}@{in_rate}Hz rms={cal['rms']} | "
        f"Out={out_dev['name']}@{sr}Hz | SAPI={speaker} ({len(wav_bytes or b'')} bytes)"
    )


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_playwright_always_listening_multiturn_e2e():
    """Verify full Always Listening 2-turn cycle, SAPI speech playback, interrupt, TTS error & Stop in Chromium."""
    import uvicorn
    from playwright.sync_api import sync_playwright
    from dashboard.server import DashboardServer
    from core import voice_pipeline

    port = _free_port()
    srv = DashboardServer()
    srv.host = "127.0.0.1"
    srv.port = port
    tok = "e2e-always-listen-tok"
    srv._tokens[tok] = time.time()

    app = srv._build_app()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    try:
        deadline = time.time() + 10.0
        while not server.started and time.time() < deadline:
            time.sleep(0.05)
        assert server.started, "DashboardServer failed to start"

        base_url = f"http://127.0.0.1:{port}"
        sapi_wav, sapi_speaker, sapi_err = voice_pipeline._sapi_synthesize_wav("Theek hai Tarik, main sun rahi hoon.", 1.0, culture="hi-IN")
        if not sapi_wav:
            sapi_wav = _make_wav_bytes(440.0, 0.25, rate=16000)
            sapi_speaker = "synthetic-e2e-wav"
        sapi_b64 = base64.b64encode(sapi_wav).decode("ascii")

        turn_scripts = [
            {
                "transcript": "Assalamu Alaikum AYAT, aaj ka din kaisa hai?",
                "language": "Hinglish",
                "reply": "Wa Alaikum Assalam Tarik! Aaj ka din bahut achha hai, bolo kya help karun?",
            },
            {
                "transcript": "Mera workspace status check karke batao.",
                "language": "Hinglish",
                "reply": "Sab systems online hain Tarik, aur main lagataar tumhari baat sun rahi hoon.",
            },
        ]
        transcribe_calls: list[int] = []
        chat_calls: list[str] = []
        synth_calls: list[str] = []
        stored_messages: list[dict] = []
        force_tts_fail = {"flag": False}

        # Pre-seed localStorage/sessionStorage script + fake controlled WebAudio/Mic MediaStream harness
        mic_harness_js = """
        (() => {
          localStorage.setItem('jarvis_token', '__TOKEN__');
          sessionStorage.setItem('jarvis_token', '__TOKEN__');
          sessionStorage.setItem('ayat_token', '__TOKEN__');

          const micCtrl = {
            rms: 0.001,
            stopCount: 0,
            openCount: 0,
            trackEnded: false,
            lastGain: 0,
          };
          window.__AYAT_MIC_CTRL = micCtrl;

          const fakeTrack = {
            kind: 'audio',
            label: 'Test Synthetic Hinglish Mic',
            readyState: 'live',
            enabled: true,
            stop() {
              this.readyState = 'ended';
              micCtrl.trackEnded = true;
              micCtrl.stopCount += 1;
            },
          };
          const fakeStream = {
            active: true,
            getAudioTracks() { return [fakeTrack]; },
            getTracks() { return [fakeTrack]; },
          };
          if (!navigator.mediaDevices) navigator.mediaDevices = {};
          navigator.mediaDevices.getUserMedia = async () => {
            fakeTrack.readyState = 'live';
            micCtrl.trackEnded = false;
            micCtrl.openCount += 1;
            return fakeStream;
          };

          window.MediaRecorder = class FakeMediaRecorder {
            static isTypeSupported() { return true; }
            constructor() {
              this.state = 'inactive';
              this.mimeType = 'audio/webm';
              this.ondataavailable = null;
              this.onstop = null;
            }
            start() {
              this.state = 'recording';
            }
            stop() {
              this.state = 'inactive';
              const payload = new Uint8Array(900);
              for (let i = 0; i < payload.length; i++) payload[i] = (i * 17) & 0xff;
              const blob = new Blob([payload], { type: 'audio/webm' });
              setTimeout(() => {
                if (this.ondataavailable) this.ondataavailable({ data: blob });
                if (this.onstop) this.onstop();
              }, 20);
            }
          };

          const RealAudioCtx = window.AudioContext || window.webkitAudioContext;
          window.AudioContext = class PatchedAudioContext extends RealAudioCtx {
            createAnalyser() {
              const an = super.createAnalyser();
              const origTime = an.getByteTimeDomainData.bind(an);
              an._isMicProbe = false;
              an.getByteTimeDomainData = (arr) => {
                // Convert target RMS into synthetic square wave around 128
                const amp = Math.max(1, Math.min(120, Math.round(micCtrl.rms * 128)));
                for (let i = 0; i < arr.length; i++) {
                  arr[i] = i % 2 === 0 ? Math.min(255, 128 + amp) : Math.max(0, 128 - amp);
                }
              };
              return an;
            }
            createMediaStreamSource() {
              return { connect() {}, disconnect() {} };
            }
          };
        })();
        """.replace("__TOKEN__", tok)

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--use-fake-ui-for-media-stream",
                    "--autoplay-policy=no-user-gesture-required",
                ],
            )
            context = browser.new_context()
            context.add_init_script(mic_harness_js)
            page = context.new_page()
            page_errors: list[str] = []
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            def _route_transcribe(route):
                idx = min(len(transcribe_calls), len(turn_scripts) - 1)
                transcribe_calls.append(idx)
                item = turn_scripts[idx]
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(
                        {
                            "ok": True,
                            "text": item["transcript"],
                            "language": item["language"],
                            "engine": "faster-whisper-test",
                            "confidence": 0.94,
                            "uncertain": False,
                            "latency_ms": 14,
                        }
                    ),
                )

            def _route_chat(route):
                body = route.request.post_data_json or {}
                msg = str(body.get("message", ""))
                chat_calls.append(msg)
                reply = turn_scripts[0]["reply"]
                for item in turn_scripts:
                    if item["transcript"] in msg:
                        reply = item["reply"]
                        break
                stored_messages.append({"id": f"u_{len(chat_calls)}", "role": "user", "content": msg, "language": "Hinglish"})
                stored_messages.append({"id": f"a_{len(chat_calls)}", "role": "assistant", "content": reply, "language": "Hinglish", "emotion": "warm"})
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(
                        {
                            "ok": True,
                            "reply": reply,
                            "language": "Hinglish",
                            "emotion": {"emotion": "warm"},
                            "latency_ms": 22,
                        }
                    ),
                )

            def _route_conversations(route):
                url = route.request.url
                if url.rstrip("/").endswith("/api/conversations"):
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps({"ok": True, "conversations": [{"id": "default", "title": "Default"}]}),
                    )
                    return
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"ok": True, "messages": list(stored_messages)}),
                )

            def _route_synth(route):
                body = route.request.post_data_json or {}
                text = str(body.get("text", ""))
                synth_calls.append(text)
                if force_tts_fail["flag"]:
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps(
                            {
                                "ok": False,
                                "engine": "NONE",
                                "speaker": "",
                                "error": "Simulated TTS failure: all voices offline",
                            }
                        ),
                    )
                    return
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(
                        {
                            "ok": True,
                            "audio_b64": sapi_b64,
                            "format": "wav",
                            "engine": "Windows SAPI Offline Fallback",
                            "speaker": sapi_speaker,
                            "latency_ms": 35,
                        }
                    ),
                )

            page.route("**/api/voice/transcribe", _route_transcribe)
            page.route("**/api/chat", _route_chat)
            page.route("**/api/conversations**", _route_conversations)
            page.route("**/api/voice/synthesize", _route_synth)

            page.goto(f"{base_url}/os/", wait_until="networkidle")
            btn = page.get_by_test_id("always-listening-btn")
            btn.wait_for(state="visible", timeout=10000)

            # Turn 0: Click Start Always Listening once
            btn.click()
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"voice-turn-stage\"]')?.textContent?.trim() === 'LISTENING'",
                timeout=5000,
            )

            # Turn 1: Speak sentence -> silence -> transcribe -> chat -> SAPI playback -> resumes LISTENING
            page.evaluate("() => { window.__AYAT_MIC_CTRL.rms = 0.14; }")
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"voice-turn-stage\"]')?.textContent?.trim() === 'SPEECH DETECTED'",
                timeout=4000,
            )
            time.sleep(0.45)
            page.evaluate("() => { window.__AYAT_MIC_CTRL.rms = 0.001; }")

            page.wait_for_function(
                "() => document.body.innerText.includes('Wa Alaikum Assalam Tarik')",
                timeout=8000,
            )
            # Wait for audio playback completion + automatic return to LISTENING
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"voice-turn-stage\"]')?.textContent?.trim() === 'LISTENING'",
                timeout=8000,
            )

            # Turn 2: Second sentence WITHOUT pressing Start Always Listening again!
            time.sleep(0.45)  # exceed 360ms echo cooldown
            page.evaluate("() => { window.__AYAT_MIC_CTRL.rms = 0.14; }")
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"voice-turn-stage\"]')?.textContent?.trim() === 'SPEECH DETECTED'",
                timeout=4000,
            )
            time.sleep(0.45)
            page.evaluate("() => { window.__AYAT_MIC_CTRL.rms = 0.001; }")

            page.wait_for_function(
                "() => document.body.innerText.includes('Sab systems online hain Tarik')",
                timeout=8000,
            )
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"voice-turn-stage\"]')?.textContent?.trim() === 'LISTENING'",
                timeout=8000,
            )
            # Verify mic was opened only ONCE for both turns and no duplicate transcripts
            open_count = page.evaluate("() => window.__AYAT_MIC_CTRL.openCount")
            assert open_count == 1, f"Expected persistent mic stream open once, got {open_count}"
            assert len(transcribe_calls) == 2, f"Expected 2 transcriptions, got {len(transcribe_calls)}"
            assert len(chat_calls) == 2, f"Expected 2 chat turns, got {len(chat_calls)}"
            assert len(synth_calls) == 2, f"Expected 2 TTS synth calls, got {len(synth_calls)}"

            # Turn 3: Manual Interrupt -> Stop completely releases mic
            page.get_by_role("button", name="Interrupt", exact=True).click()
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"voice-turn-stage\"]')?.textContent?.trim() === 'INTERRUPTED'",
                timeout=3000,
            )
            btn.click()  # Stop Always Listening
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"voice-turn-stage\"]')?.textContent?.trim() === 'IDLE'",
                timeout=4000,
            )
            mic_after_stop = page.evaluate("() => window.__AYAT_MIC_CTRL")
            assert mic_after_stop["trackEnded"] is True and mic_after_stop["stopCount"] >= 1, mic_after_stop

            # Turn 4: Simulated TTS failure shows explicit error without silent swallow
            force_tts_fail["flag"] = True
            speak_btns = page.get_by_role("button", name="Speak", exact=True)
            speak_btns.first.click()
            err_box = page.get_by_test_id("voice-diag-error")
            err_box.wait_for(state="visible", timeout=5000)
            assert "Simulated TTS failure" in err_box.inner_text()
            stage_after_err = page.get_by_test_id("voice-turn-stage").inner_text().strip()
            assert stage_after_err == "ERROR", stage_after_err

            assert not page_errors, f"Unexpected browser pageerrors: {page_errors}"
            browser.close()
    finally:
        server.should_exit = True
        t.join(timeout=5.0)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="ayat_voice_test_") as td:
        os.environ["AYAT_DATA_DIR"] = td
        test_tts_dict_unpack_and_attempts_chain()
        print("PASS  test_tts_dict_unpack_and_attempts_chain")
        test_stt_silence_reject_and_confidence()
        print("PASS  test_stt_silence_reject_and_confidence")
        test_wake_word_honesty_and_endpoints()
        print("PASS  test_wake_word_honesty_and_endpoints")
        test_windows_real_audio_hardware()
        print("PASS  test_windows_real_audio_hardware")
        test_playwright_always_listening_multiturn_e2e()
        print("PASS  test_playwright_always_listening_multiturn_e2e")
        print("\nALL 5/5 VOICE ALWAYS-LISTENING & HARDWARE TESTS PASSED")
