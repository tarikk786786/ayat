"""tools/test_vexyl_integration.py — VEXYL-TTS Integration & Normalization Test Suite."""
from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import sys
import threading
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.text_normalizer import normalize_for_vexyl, normalize_hinglish_to_devanagari
from core.voice_router import detect_language, route_voice
from providers.tts_vexyl import STYLE_DESCRIPTIONS, build_request, synthesize


def test_roman_hindi_normalization_preserves_tech_terms():
    s = "Haan Tarik, aaj Python API aur WebSocket CPU ke saath theek kaam kar raha hai."
    norm = normalize_hinglish_to_devanagari(s)
    assert "हाँ" in norm and "आज" in norm and "ठीक" in norm
    assert "Python" in norm and "API" in norm and "WebSocket" in norm and "CPU" in norm


def test_urdu_script_preserved():
    u = "السلام علیکم طارق، آج آپ کیسے ہیں؟"
    assert normalize_for_vexyl(u, "ur-IN") == u


def test_styles_and_emotions():
    for emo in ("calm", "affectionate", "playful", "reassuring", "happy", "sad", "apologetic", "professional"):
        assert emo in STYLE_DESCRIPTIONS
        for st in ("warm", "default"):
            r_divya = build_request("नमस्ते", lang_code="hi-IN", style=st, emotion=emo)
            r_zainab = build_request("السلام علیکم", lang_code="ur-IN", style=st, emotion=emo)
            assert r_divya["speaker"] == "Divya" and r_divya["style"] == st
            assert r_zainab["speaker"] == "Zainab" and r_zainab["style"] == st


def test_20_utterances_vexyl_routing():
    utterances = [
        ("Haan Tarik, aaj kaam kaisa chal raha hai?", "Divya"),
        ("नमस्ते तारिक, आज आप कैसे हैं?", "Divya"),
        ("السلام علیکم طارق، آج آپ کیسے ہیں؟", "Zainab"),
        ("Assalamu Alaikum Tarik, kaise ho aap?", "Zainab"),
        ("Python API aur Docker Coolify mein ready hai.", "Divya"),
        ("Mera dil chahta hai tum thoda aaram kar lo.", "Divya"),
        ("Accha ji, phir se try karte hain.", "Divya"),
        ("Fikar mat karo, sab theek ho jayega.", "Divya"),
        ("InshaAllah sab kuch behtar hoga.", "Zainab"),
        ("Alhamdulillah, bohot khushi hui.", "Divya"),
        ("Wa Alaikum Assalam, main saath hoon.", "Zainab"),
        ("Ramadan mubarak Tarik.", "Zainab"),
        ("Good morning Tarik, systems are healthy.", "Divya"),
        ("Shukriya aapka, Allah hafiz.", "Zainab"),
        ("CPU 25 percent aur RAM 60 percent hai.", "Divya"),
        ("Thodi der paani pee lijiye.", "Divya"),
        ("Mujhe batao yeh bug kaise fix karna hai.", "Divya"),
        ("SubhanAllah, kitna khoobsurat design hai.", "Zainab"),
        ("AYAT aapki madad ke liye hamesha ready hai.", "Divya"),
        ("Khuda hafiz Tarik, apna khayal rakhna.", "Zainab"),
    ]
    assert len(utterances) == 20
    for txt, expected_spk in utterances:
        lang = detect_language(txt)
        pid = "vexyl_zainab" if lang == "Indian Urdu" else "vexyl_divya"
        r = route_voice(txt, preferred_id=pid)
        assert r["voice_id"] == expected_spk, f"{txt}: expected {expected_spk}, got {r['voice_id']}"


def test_websocket_wav_roundtrip():
    import websockets

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(b"\x00\x00" * 2400)
    b64_wav = base64.b64encode(buf.getvalue()).decode()

    port_holder = []
    ready = threading.Event()

    async def _serve():
        async def handler(ws):
            raw = await ws.recv()
            req = json.loads(raw)
            assert req["type"] == "synthesize"
            await ws.send(json.dumps({
                "type": "audio",
                "request_id": req["request_id"],
                "audio_b64": b64_wav,
                "sample_rate": 24000,
                "latency_ms": 12,
            }))

        async with websockets.serve(handler, "127.0.0.1", 0) as srv:
            port_holder.append(srv.sockets[0].getsockname()[1])
            ready.set()
            await asyncio.sleep(2.0)

    t = threading.Thread(target=lambda: asyncio.run(_serve()), daemon=True)
    t.start()
    ready.wait(timeout=3.0)
    os.environ["VEXYL_TTS_URL"] = f"http://127.0.0.1:{port_holder[0]}"
    try:
        res = synthesize("Haan Tarik, sab theek hai.", lang_code="hi-IN", style="warm", emotion="affectionate", timeout=3.0)
        assert res.get("ok"), f"Roundtrip failed: {res}"
        assert res["speaker"] == "Divya" and len(res["audio_bytes"]) > 100
    finally:
        os.environ.pop("VEXYL_TTS_URL", None)


if __name__ == "__main__":
    for fn in (
        test_roman_hindi_normalization_preserves_tech_terms,
        test_urdu_script_preserved,
        test_styles_and_emotions,
        test_20_utterances_vexyl_routing,
        test_websocket_wav_roundtrip,
    ):
        fn()
        print(f"PASS  {fn.__name__}")
    print("\nALL 5/5 VEXYL INTEGRATION TESTS PASSED")
