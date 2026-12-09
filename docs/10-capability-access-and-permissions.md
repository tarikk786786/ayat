# Capability Access, Device Permissions and Universal Integration

## Intent
A reusable project must be able to discover and connect all **relevant capabilities actually supported by its host and target platforms**. This includes agent tools and skills, MCP servers, connectors, APIs, location, camera, microphone, screen capture, files, browser, local network, hardware and OS automation.

This is not a request for silent or unrestricted access. No IDE, skill pack, plugin or application can legitimately grant itself every OS permission or account scope. The correct solution is a capability inventory plus a central, transparent permission broker.

## Capability inventory

| Family | Discover | Typical integration | Required controls |
|---|---|---|---|
| Agent tools and skills | Host tools, installed skills, MCP configs, connectors | Agent Skill format, MCP SDK, official connector APIs | Schema review, provenance, per-tool allowlist, disable and rollback |
| Location | GPS/device location, OS service, browser geolocation, saved places | Native location plugin or browser Geolocation API | User grant, precision choice where available, foreground/background distinction, visible watch/stop, retention |
| Microphone/audio | Input/output devices, VAD/STT/TTS availability | OS media APIs, WebRTC, model/engine adapters | Explicit permission, device selection, visible listening state, stop, recording policy |
| Camera/video | Camera devices and video APIs | Native camera API, MediaDevices, OpenCV | Explicit permission, visible camera indicator, stop, no default recording |
| Screen | Display/window capture | OS screen-capture picker or approved desktop API | User-initiated capture, visible session, stop |
| Files | Project root, granted folders, picker support | Native file dialogs, scoped filesystem service | Path allowlist, read/write distinction, exclude secrets by default |
| Browser | Browser automation and selected tabs | Playwright or supported browser connector | Dedicated context, explicit target, no credential-store extraction or security bypass |
| Clipboard/notifications | Supported APIs and OS permission state | OS/browser APIs | User-visible enablement, limit clipboard reads, notification preferences |
| Hardware | Bluetooth, USB, serial, NFC and sensors | Platform-specific APIs/plugins | Device pairing, explicit selection, permissions, resource and safety checks |
| Local network/IoT | LAN access, local services, smart devices | Authenticated APIs, mDNS/SSDP where permitted, MQTT/HTTP adapters | Explicit opt-in, allowlisted hosts, authentication, no open relay |
| Accounts | Email, calendar, storage, GitHub, messaging and other connected apps | Official OAuth/API connectors | Least OAuth scopes, secure token storage, disconnect/revoke, audit |
| Computer control | Windows/macOS/Linux apps, processes, keyboard/mouse, terminal | Native automation APIs, Playwright, sandbox workers | Separate read/write/execute/admin scopes, approval for sensitive actions |
| Project infrastructure | Runtimes, packages, databases, containers, deploy targets | CLI/SDK adapters | Inspect before install, pin versions, isolated tests, approval before external deployment |

## Permission state model

Use explicit states, not a single boolean:

- `unsupported`: no compatible API or hardware for this target.
- `not_detected`: inventory could not confirm availability.
- `not_configured`: integration exists but has not been set up.
- `prompt`: platform/provider can request permission.
- `granted`: permission is currently granted for the recorded scope.
- `denied`: user or platform denied it.
- `revoked`: previously granted but no longer available.
- `expired`: token or time-limited grant expired.
- `degraded`: integration exists but is unhealthy.
- `connected`: authenticated and available.

Store provenance, resource scope, purpose, requester, grant time, expiry/lifetime, last use, audit ID and revocation action.

## Location is a first-class capability

Implement a provider-neutral `LocationProvider` with permission check, one-time location, watch, stop, accuracy, timestamp, source and error handling. A location feature should request access only when invoked or explicitly enabled. If a user opts into continuous tracking, show a persistent active indicator and offer immediate pause/stop. Background tracking requires separate support and permission on the specific platform.

Distinguish:

1. Precise device/GPS location (when available and granted).
2. Approximate device location (where exposed by the platform).
3. User-entered or saved place.
4. Coarse network/IP region estimate (not GPS and not suitable as an exact address).

If denied or unavailable, gracefully fall back to a place picker/manual input. Do not infer or invent an exact street address.

## Permission broker rules

All capability use must flow through one backend policy/permission broker. A module must not bypass it. The broker should check user, agent, tool, resource scope, operation type and current platform permission before every access. Denied permissions must be respected. Provide a permissions centre where the user can inspect, narrow, disable and revoke grants.

A broad onboarding screen may let the user review many capabilities, but it must not silently grant them. Keep these operations separate:

- discover capability;
- install dependency;
- configure provider;
- request user/OS permission;
- authenticate account;
- enable runtime use.

## User-selected broad access profile

Offer an optional profile such as `Maximum Available Capabilities`. This means:

- discover all supported capabilities;
- show a clear, grouped consent checklist;
- request each needed permission through the correct OS/browser/provider flow;
- use narrow scopes and only features the user enabled;
- report unavailable capabilities and manual setup steps;
- preserve a global pause/revoke control.

It does **not** mean administrator escalation, hidden surveillance, arbitrary disk access, silent background camera/microphone/location, credential harvesting, bypassing MFA/CAPTCHA or circumventing platform security.

## Capability manifest example

```yaml
id: device.location
name: Device location
provider: platform-geolocation
platforms: [web, windows, macos, android, ios]
operations:
  - id: location.read_once
    access: read
    scope: current-device
    risk: sensitive
    user_consent: required
  - id: location.watch
    access: stream
    scope: current-device
    risk: highly-sensitive
    user_consent: explicit-opt-in
    background_access: false
    visible_indicator: true
    stop_control: required
fallbacks:
  - user-selected-place
  - saved-place
  - coarse-network-region
retention:
  default: none
  configurable: true
```

The platform list above is illustrative only. At implementation time, validate actual plugin/API support for the exact OS and app shell; never assume every provider supports every platform.

## Build sequence

1. Discover host tools, skills, connectors and available APIs.
2. Inventory device/OS/browser capabilities and exact target platforms.
3. Create the capability registry and permission data model.
4. Implement the central broker and audit events.
5. Build real adapters by family (location, media, files, browser, OS, network, accounts, hardware).
6. Add the Capability Centre UI.
7. Add permission-denied, revoked, unavailable and offline fallbacks.
8. Test each adapter on each supported platform; mark unsupported rather than faking it.

## Official technical references

- MDN Geolocation API: https://developer.mozilla.org/en-US/docs/Web/API/Geolocation_API
- MDN `getUserMedia()`: https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia
- Tauri v2 permissions: https://v2.tauri.app/security/permissions/
- Tauri v2 capabilities: https://v2.tauri.app/security/capabilities/
- Tauri geolocation plugin: https://v2.tauri.app/plugin/geolocation/
- MCP authorization: https://modelcontextprotocol.io/specification/2025-03-26/basic/authorization

## Definition of done
A feature is not complete because a permission dialog appeared. It is complete only when the real device/provider connection is established, the permission scope is correct, the data path is tested, errors and revocation work, the UI displays truthful state, and the result is documented.
