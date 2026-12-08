# AYAT Git Change Management

**Canonical repository:** `https://github.com/tarikk786786/ayat.git`  
**Default branch:** `main`  
**Active integration branch (this workstream):** `cursor/master-audit-architecture-705a`

## Rules (non-negotiable)

1. **Never force-push** (`--force`, `--force-with-lease` only if the human explicitly orders it).
2. **Never commit secrets** (`config/api_keys.json`, `.env*`, tokens, private keys, credentials).
3. **Never delete working product code** to “make tests pass.”
4. **Never push broken changes** — gate with `python tools/verify_push_ready.py` first.
5. Preserve AYAT architecture (PyQt Live + FastAPI/React OS, ORIN→TaskEngine, fail-closed approvals).
6. Prefer **merge/rebase of remote first** over overwriting; resolve safe conflicts only when intent is clear.

## Target paths

| Change type | Primary paths |
|---|---|
| Core brain / routing | `core/`, `tools/test_*.py` |
| ORIN / tasks / approvals | `core/orin_control_plane.py`, `core/tasks/`, `dashboard/server.py` |
| Dashboard API | `dashboard/server.py`, `dashboard/static/` |
| Web OS / VXE | `dashboard/web/src/`, `docs/AYAT_VISUAL_*`, `docs/AYAT_FRONTEND_*` |
| Voice / STT | `providers/stt_whisper.py`, `dashboard/web/src/components/ConversationPanel.tsx` |
| Docs / audit | `docs/AYAT_*.md`, `docs/audit-baseline/` |
| Dependencies | `requirements.txt`, `dashboard/web/package.json` (lock when present) |
| Integrations (Activepieces + providers) | `core/integrations/`, `core/integrations/providers/`, `deploy/{activepieces,open-connector,nango,composio}/`, `docs/AYAT_INTEGRATIONS_PROVIDERS.md` |

## Push workflow

```bash
# 1. Detect + organize
git fetch origin main cursor/master-audit-architecture-705a
git status -sb
git diff --stat

# 2. Validate (imports, suite, web build when UI touched)
python tools/verify_push_ready.py

# 3. Commit with a clear, scoped message
git add <paths>
git commit -m "$(cat <<'EOF'
type(ayat): short descriptive summary

Optional body: why / verification note.
EOF
)"

# 4. Sync remote safely, then push
git pull --rebase origin cursor/master-audit-architecture-705a
git push -u origin cursor/master-audit-architecture-705a

# 5. Confirm tip match
git rev-parse HEAD
git rev-parse origin/cursor/master-audit-architecture-705a
```

## Conflict policy

- If remote advanced: **rebase** onto the remote tip (or merge if rebase is unsafe).
- Prefer the newer verified behavior for intentional feature files; keep both sides of docs when complementary.
- Abort and stop if a conflict would discard someone else's verified runtime behavior without a clear absorb plan.

## Verification matrix

| Touch set | Required gates |
|---|---|
| Python-only (`core/`, `tools/`, `providers/`, `dashboard/server.py`) | `compileall` + `test_ayat_suite.py` |
| Web UI (`dashboard/web/`) | suite + `npm run build` |
| Docs-only | secret path scan + changelog note |
| Voice path | suite + `test_dashboard_voice_transcription.py` (already in suite) |

## Sync status log

Update `docs/AYAT_CHANGELOG.md` whenever a verified push lands. Record branch, tip SHA, suite result, and whether `origin` matches `HEAD`.
