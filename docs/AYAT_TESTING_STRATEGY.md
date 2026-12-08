# AYAT — Testing Strategy

## Baseline observed (2026-12-09, Asia/Calcutta)

| Suite | Result |
|---|---|
| `tools/test_ayat_suite.py` | 6/6 PASS |
| `tools/test_brain_and_factory.py` | 4/4 PASS |
| `tools/test_voice_pipeline.py` | 20/20 PASS |
| `tools/test_pronunciation.py` | PASS |
| `tools/test_audio_intelligence.py` | FAIL (no mic devices in VM) |
| Playwright E2E | Not run (browsers not installed this pass) |

Artifacts: `docs/audit-baseline/`.

## Acceptance criteria → test mapping

| # | Criterion | Planned evidence |
|---|---|---|
| 1 | Request hits central orchestrator | Unit: ORIN.submit records execution |
| 2 | Correct model selected | Routing unit + capability filters |
| 3 | Model fallback | Cooldown simulation |
| 4 | Context retrieved | Memory façade test |
| 5 | Specialist delegated | Delegation record test |
| 6 | Approved tool runs | Integration with fake tool |
| 7 | Denied tool blocked | Permission unit |
| 8 | MCP connect+invoke | SDK integration with mock server |
| 9 | Skill installed+tested | Lifecycle + smoke |
| 10 | Memory persists across session | SQLite/JSON roundtrip |
| 11 | Voice input → conversation | Web mic→transcribe→chat (PR2) |
| 12 | Voice interrupt | Desktop/web barge-in test |
| 13 | Browser permitted task | Playwright headed/headless on Windows |
| 14 | Automations execute actions | Executor integration |
| 15 | Failed tasks honest | Negative path |
| 16 | Cancel works | TaskEngine cancel |
| 17 | Events recorded | event_bus assertions |
| 18 | Secrets redacted | redaction unit |
| 19 | Dashboard reflects backend | API+UI E2E |
| 20 | Starts without optional services | Boot smoke ECO profile |

## Rules

- Do not mark AC complete without evidence in CI or `docs/audit-baseline/`.
- Prefer extending existing `tools/test_*.py` harnesses.
- Windows verification remains required for desktop Live — cloud Linux cannot claim it.
