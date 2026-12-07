# Smart Home Security & Safety Policy

- **Authentication:** Every `/api/smarthome/*` endpoint requires a valid Bearer token.
- **Explicit Approval Gates (`403 APPROVAL_REQUIRED`):**
  - Unlocking smart locks (`lock.unlock`)
  - Opening garage doors / covers (`cover.open_cover`)
  - Disarming alarms (`alarm_control_panel.alarm_disarm`)
  - Activating new physical-device automations (`POST /api/smarthome/automation`)
- **Emergency Stop:** `POST /api/smarthome/emergency-stop` immediately pauses all automations in SQLite and logs an audit entry.
- **Safety Rule:** Never expose Home Assistant or private IoT brokers directly to the public internet without VPN/TLS; never make life-critical safety functions depend solely on AI.
