"""Unit gates for AYAT EVOLVE Phase 1."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_capability_map_refresh():
    from core.evolve.capability_map import refresh_capability_map

    rows = refresh_capability_map()
    assert rows
    keys = {r["key"] for r in rows}
    assert "human_voice" in keys
    assert "orin_control_plane" in keys
    assert any(r["status"] == "present" for r in rows)


def test_scoring_rejects_bad_licence_and_scores_fit():
    from core.evolve.scoring import score_discovery

    bad = score_discovery({
        "name": "bodhan-ai/indic-speak",
        "source": "GitHub",
        "description": "Indic TTS for companions",
        "license": "Indic Open Model License",
        "stars": 9000,
        "url": "https://github.com/example/indic-speak",
    })
    assert bad["status"] == "rejected"
    assert bad["hard_fail"]

    good = score_discovery({
        "name": "snakers4/silero-vad",
        "source": "GitHub",
        "description": "Lightweight ONNX voice activity detection CPU",
        "license": "MIT",
        "stars": 4000,
        "type": "repository",
        "url": "https://github.com/snakers4/silero-vad",
    })
    assert good["score_total"] >= 50
    assert good["benchmarked"] is False
    assert "Phase 1" in good["why_ayat"]


def test_level1_cycle_local_only():
    from core.evolve.pipeline import decide_candidate, run_level1_cycle
    from core.evolve.store import list_candidates
    from core.migrations import run_migrations

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "evolve.db"
        run_migrations(db)
        report = run_level1_cycle(["voice", "skill"], include_remote=False, db_path=db)
        assert report["ok"] is True
        assert report["summary"]["autonomy_level"] == 1
        assert report["summary"]["discovered"] >= 1
        rows = list_candidates(limit=50, db_path=db)
        assert rows
        # Decision gate does not install anything
        decided = decide_candidate(rows[0]["id"], approve=True, note="test", db_path=db)
        assert decided["ok"] is True
        assert decided["candidate"]["status"] == "approved_for_sandbox"
        assert "does not modify production" in decided["note"].lower()


def test_source_coverage_honesty():
    from core.evolve.discovery import source_coverage

    cov = source_coverage()
    assert "X / Twitter" in cov["needs_keys_or_permission"]
    assert any("GitHub" in s for s in cov["available_without_extra_keys"])


if __name__ == "__main__":
    for fn in (
        test_capability_map_refresh,
        test_scoring_rejects_bad_licence_and_scores_fit,
        test_level1_cycle_local_only,
        test_source_coverage_honesty,
    ):
        fn()
        print(f"PASS  {fn.__name__}")
    print("\nALL AYAT EVOLVE TESTS PASSED")
