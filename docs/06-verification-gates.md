# 06 — Verification and evidence gates

## Gate 1 — Baseline

- Repository and environment identified.
- Existing tests/build/typecheck results recorded.
- Existing bugs and dirty files recorded.
- Secret files excluded from content inspection.

## Gate 2 — Requirement coverage

- Each requirement has status, action, owner/module and acceptance test.
- Deferred or not-applicable items have reasons.
- No UI label is mistaken for an implementation.

## Gate 3 — Integration readiness

- Licence and compatibility reviewed.
- Dependencies pinned and lockfile updated.
- Permissions and network/data egress reviewed.
- Adapter contract and error handling defined.
- Rollback/uninstall path documented.

## Gate 4 — Backend correctness

- Schema migrations tested on a copy/empty database.
- API contract tests pass.
- Auth and permission tests pass.
- Retry, timeout, cancellation and idempotency verified where relevant.
- Persistence tested across process restart.

## Gate 5 — Frontend correctness

- No dead buttons or inert controls.
- Real loading/empty/error/success states.
- Real backend data; no hidden mock fallback.
- Responsive layouts and keyboard/focus checks.
- Accessibility checks appropriate to the product.

## Gate 6 — Agent/tool correctness

- Tool input schema validation.
- Least-privilege tests.
- Prompt-injection/untrusted-result tests.
- Output validation and result verification.
- Audit events and task correlation.
- Cancellation and worker crash recovery.

## Gate 7 — Provider and voice correctness (if applicable)

- Each configured provider tested independently.
- Fallback is deterministic and visible.
- Rate-limit, auth failure, timeout and unavailable provider paths tested.
- STT and TTS are separately tested.
- Assistant voice profile stays bound to the chosen language/role.
- No unexpected speaker/gender/voice fallback.
- Microphone/speaker selection, interruption and permissions work.

## Gate 8 — Release readiness

- Clean install and startup tested.
- Upgrade and rollback documented/tested.
- Backups verified.
- Build/release artefacts produced.
- Security/dependency/license report included.
- Remaining issues reported accurately.

## Evidence standard

For every “complete” item, record at least one of:

- Test name and result.
- Command executed and exit code.
- API request/response contract test.
- Screenshot/video plus trace/log for UI flow.
- Reproducible manual acceptance procedure.
- Build artifact path and checksum.

Do not fabricate test output or claim live provider/API functionality if credentials, network, hardware or external services were unavailable. Clearly distinguish tested adapter contracts from verified live integration.
