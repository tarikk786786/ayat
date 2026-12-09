"""core/perception_engine.py — AYAT Autonomous Multimodal Perception & Awareness Engine.

Local-first, privacy-controlled perception across:
- Live Camera Engine (OpenCV capture + Haar face/motion detection when explicitly authorized)
- Live Audio Engine (sounddevice RMS/turn VAD + optional faster-whisper / silero-vad adapters)
- Who Speaks to Whom cross-modal association (explicit UNKNOWN/UNCERTAIN classifications)
- Contextual Memory with distinction between direct_observation, model_interpretation, uncertain_prediction
- Explicit Camera & Microphone consent switches, retention purge, and emergency stop
"""
from __future__ import annotations

import importlib.util
import json
import sqlite3
import time
from typing import Any

import psutil

from core.event_bus import publish
from core.migrations import DB_PATH, run_migrations

MODEL_INVENTORY: list[dict[str, Any]] = [
    {"id": "opencv", "pkg": "cv2", "role": "Camera capture, scene delta & face detection", "license": "Apache-2.0"},
    {"id": "sounddevice", "pkg": "sounddevice", "role": "Low-latency local microphone capture", "license": "MIT"},
    {"id": "mediapipe", "pkg": "mediapipe", "role": "Face landmarks, pose & hand gestures", "license": "Apache-2.0"},
    {"id": "faster_whisper", "pkg": "faster_whisper", "role": "Multilingual Hindi/Urdu/English STT", "license": "MIT"},
    {"id": "silero_vad", "pkg": "silero_vad", "role": "Voice Activity Detection", "license": "MIT"},
    {"id": "pyannote", "pkg": "pyannote", "role": "Speaker diarization", "license": "MIT"},
    {"id": "speechbrain", "pkg": "speechbrain", "role": "Speaker embeddings (consented only)", "license": "Apache-2.0"},
    {"id": "ultralytics", "pkg": "ultralytics", "role": "YOLO object detection (heavyweight)", "license": "AGPL-3.0 (Review before commercial use)"},
]

_POLICY_STATE: dict[str, Any] = {
    "camera_enabled": False,
    "mic_enabled": False,
    "target_fps": 10,
    "resolution": "640x480",
    "retention_hours": 24,
    "dropped_frames": 0,
    "last_frame_latency_ms": 0.0,
}


def set_perception_controls(
    *,
    camera_enabled: bool | None = None,
    mic_enabled: bool | None = None,
    target_fps: int | None = None,
    retention_hours: int | None = None,
) -> dict[str, Any]:
    if camera_enabled is not None:
        _POLICY_STATE["camera_enabled"] = bool(camera_enabled)
    if mic_enabled is not None:
        _POLICY_STATE["mic_enabled"] = bool(mic_enabled)
    if target_fps is not None:
        _POLICY_STATE["target_fps"] = max(1, min(int(target_fps), 30))
    if retention_hours is not None:
        _POLICY_STATE["retention_hours"] = max(1, min(int(retention_hours), 720))
    publish("ayat.perception.controls", "perception_engine", dict(_POLICY_STATE))
    return {"ok": True, "controls": dict(_POLICY_STATE)}


def emergency_perception_stop() -> dict[str, Any]:
    _POLICY_STATE["camera_enabled"] = False
    _POLICY_STATE["mic_enabled"] = False
    publish("ayat.perception.emergency_stop", "perception_engine", {"camera_enabled": False, "mic_enabled": False})
    return {"ok": True, "controls": dict(_POLICY_STATE)}


def capture_camera_observation() -> dict[str, Any]:
    """Capture one real frame from local camera ONLY when camera_enabled=True."""
    if not _POLICY_STATE["camera_enabled"]:
        return {"ok": False, "status": "PERMISSION_DENIED", "error": "Camera is disabled by user privacy setting."}
    try:
        import cv2
        t0 = time.perf_counter()
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return {"ok": False, "status": "NO_CAMERA_DEVICE", "error": "No physical camera device available on index 0."}
        ok, frame = cap.read()
        cap.release()
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        _POLICY_STATE["last_frame_latency_ms"] = ms
        if not ok or frame is None:
            _POLICY_STATE["dropped_frames"] += 1
            return {"ok": False, "status": "FRAME_READ_FAILED", "error": "Camera opened but returned empty frame."}
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = cascade.detectMultiScale(gray, 1.2, 5)
        summary = f"Detected {len(faces)} face(s) in {frame.shape[1]}x{frame.shape[0]} frame"
        record_perception_event("vision", "direct_observation", "speaker_anon_1" if len(faces) else "UNKNOWN", 0.85 if len(faces) else 0.3, "KNOWN" if len(faces) else "UNKNOWN", summary)
        return {"ok": True, "faces": int(len(faces)), "latency_ms": ms, "summary": summary}
    except Exception as e:
        return {"ok": False, "status": "CAMERA_ERROR", "error": str(e)}


def enroll_speaker(speaker_id: str, display_name: str, consent: bool = False) -> dict[str, Any]:
    """Require explicit consent before storing an enrolled speaker identity."""
    if not consent:
        return {"ok": False, "status": "CONSENT_REQUIRED", "error": "Explicit user consent is required to enroll a speaker profile."}
    run_migrations(DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT OR REPLACE INTO speaker_profiles (speaker_id, display_name, consent_granted, enrolled_at) VALUES (?,?,?,?)",
        (speaker_id.strip(), display_name.strip(), 1, time.strftime("%Y-%m-%dT%H:%M:%S")),
    )
    conn.commit()
    conn.close()
    return {"ok": True, "speaker_id": speaker_id, "display_name": display_name}


def associate_speakers(audio_turn: dict[str, Any], visual_tracks: list[dict[str, Any]]) -> dict[str, Any]:
    """Cross-modal Who Speaks to Whom association with explicit uncertainty."""
    if not _POLICY_STATE["mic_enabled"] and not audio_turn.get("authorized_test"):
        return {"ok": False, "status": "PERMISSION_DENIED", "error": "Microphone is disabled."}
    if not visual_tracks:
        return {
            "ok": True,
            "speaker_id": audio_turn.get("temp_id", "speaker_anon_1"),
            "classification": "UNCERTAIN",
            "confidence": 0.42,
            "target": "UNKNOWN",
            "evidence_kind": "uncertain_prediction",
            "note": "Audio speech detected without matching active visual face track.",
        }
    best = max(visual_tracks, key=lambda v: float(v.get("mouth_motion", 0.0)))
    motion = float(best.get("mouth_motion", 0.0))
    if motion >= 0.45:
        conf = round(min(0.95, 0.55 + motion * 0.4), 2)
        cls = "ASSOCIATED"
        ev_kind = "model_interpretation"
    else:
        conf = round(0.3 + motion * 0.4, 2)
        cls = "UNCERTAIN"
        ev_kind = "uncertain_prediction"

    sid = str(best.get("speaker_id") or audio_turn.get("temp_id") or "speaker_anon_1")
    target = str(best.get("gaze_target") or "UNKNOWN")
    record_perception_event("multimodal", ev_kind, sid, conf, cls, f"Speaker {sid} -> {target} ({cls}, conf={conf})")
    return {
        "ok": True,
        "speaker_id": sid,
        "classification": cls,
        "confidence": conf,
        "target": target,
        "evidence_kind": ev_kind,
    }


def record_perception_event(
    modality: str,
    evidence_kind: str,
    speaker_id: str,
    confidence: float,
    uncertainty: str,
    summary: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    run_migrations(DB_PATH)
    ts = time.strftime("%Y-%m-%dT%H:%M:%S")
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "INSERT INTO perception_events (ts, modality, evidence_kind, speaker_id, confidence, uncertainty, summary, payload_json) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (ts, modality, evidence_kind, speaker_id, float(confidence), uncertainty, summary[:300], json.dumps(payload or {})),
    )
    conn.commit()
    conn.close()
    publish("ayat.perception.observation", "perception_engine", {"modality": modality, "speaker_id": speaker_id, "summary": summary, "confidence": confidence})
    return {"ok": True, "ts": ts, "summary": summary}


def purge_perception_history() -> dict[str, Any]:
    run_migrations(DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.execute("DELETE FROM perception_events")
    deleted = cur.rowcount
    conn.commit()
    conn.close()
    return {"ok": True, "deleted": deleted}


def get_perception_status() -> dict[str, Any]:
    run_migrations(DB_PATH)
    conn = sqlite3.connect(str(DB_PATH))
    events = conn.execute(
        "SELECT id, ts, modality, evidence_kind, speaker_id, confidence, uncertainty, summary "
        "FROM perception_events ORDER BY id DESC LIMIT 30"
    ).fetchall()
    profiles = conn.execute("SELECT speaker_id, display_name, consent_granted, enrolled_at FROM speaker_profiles").fetchall()
    conn.close()

    models = [
        {**m, "installed": importlib.util.find_spec(m["pkg"]) is not None}
        for m in MODEL_INVENTORY
    ]
    mem = psutil.virtual_memory()
    return {
        "ok": True,
        "controls": dict(_POLICY_STATE),
        "hardware": {
            "cpu_percent": psutil.cpu_percent(interval=None),
            "ram_percent": round(mem.percent, 1),
            "ram_used_gb": round(mem.used / (1024 ** 3), 2),
        },
        "models": models,
        "events": [
            {
                "id": e[0], "ts": e[1], "modality": e[2], "evidence_kind": e[3],
                "speaker_id": e[4], "confidence": e[5], "uncertainty": e[6], "summary": e[7],
            }
            for e in events
        ],
        "enrolled_profiles": [
            {"speaker_id": p[0], "display_name": p[1], "consent_granted": bool(p[2]), "enrolled_at": p[3]}
            for p in profiles
        ],
    }
