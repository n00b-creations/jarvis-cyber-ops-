# Android Mobile Node Architecture

## Architectural decision

Use the Android device as a separately managed execution node for Jarvis Cyber Operations. Keep the Kodachi Mission Control frontend/backend and the Android runtime in separate trust zones.

The Android node may host a community Termux-based OpenClaw Gateway after compatibility and security validation. This is distinct from the official OpenClaw Android companion model, which connects to a Gateway hosted elsewhere.

## Deployment topology

- **Kodachi / Mission Control:** local desktop companion, current read-only host API, plan-only agent proposal/approval records.
- **Android / Termux:** optional mobile agent runtime, local gateway, persistent sessions, narrowly scoped local tools.
- **Private network:** authenticated device-to-device connectivity. No public listener is required.
- **Future bridge:** typed task and status protocol between Mission Control policy service and the Android node. No bridge exists yet.

## Integration protocol requirements

A future protocol must use a versioned JSON schema and an authenticated transport. Each task envelope must include:

- protocol and schema version;
- unique task ID and one-time nonce;
- issuer and intended node audience;
- exact agent and capability identifier;
- typed parameters with strict bounds;
- approved scope and target;
- approval digest from the existing policy service;
- issued-at and expiry timestamps;
- cancellation reference;
- integrity protection.

The Android node must reject missing/unknown fields, invalid signatures or MACs, expired requests, reused nonces, wrong audiences, unknown capabilities, and out-of-scope targets.

Do not use an unrestricted `command`, `shell`, `script`, or `exec` string field. Tools are registered by stable identifiers and accept typed parameters only.

## Suggested API surface

These are future contracts, not implemented endpoints:

| Method | Route | Purpose |
|---|---|---|
| GET | `/v1/node/health` | Minimal health and version response |
| GET | `/v1/node/capabilities` | Declared, allowlisted capabilities |
| POST | `/v1/tasks` | Submit a signed, approved task envelope |
| GET | `/v1/tasks/{task_id}` | Retrieve task state |
| POST | `/v1/tasks/{task_id}/cancel` | Request cooperative cancellation |
| GET | `/v1/tasks/{task_id}/result` | Retrieve structured result metadata |

The health and capability routes should be read-only. Task routes remain disabled until policy enforcement, replay prevention, authentication, audit correlation, and abuse-case tests are implemented.

## Failure behavior

- No network: node reports offline; queued work is not executed later without revalidation.
- Expired approval: reject; require a new approval.
- Duplicate nonce/task envelope: reject and record a security event.
- Gateway unavailable: report degraded; do not silently start an alternate listener.
- Android reboot: recover only approved services; no pending task is resumed automatically without fresh validation.
- Resource pressure: stop accepting new work and report degraded.
- Tool failure: return structured failure metadata; do not broaden permissions or retry with a different tool automatically.

## Observability

Collect only:
- node ID and node type;
- OS/runtime and component versions;
- gateway state and bind address;
- heartbeat timestamp;
- declared capabilities;
- task ID, approval digest, lifecycle state, timestamps, exit category, and evidence references.

Do not collect shell history, API keys, environment variables, browser cookies, private messages, personal files, or unrestricted process arguments.

## Current implementation boundary

This document defines architecture only. The current repository's agent proposals and approvals remain plan-only. No Android bridge, remote task submission, OpenClaw integration, SSH provisioning, or mobile runtime lifecycle is implemented by this documentation change.
