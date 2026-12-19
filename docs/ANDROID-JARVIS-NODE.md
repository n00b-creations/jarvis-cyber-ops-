# Android JARVIS Execution Node

**Status:** Architecture and deployment specification. No Android installation, OpenClaw gateway, SSH service, Tailscale route, or production integration is claimed as deployed or verified.

## Purpose

The Android device is a dedicated mobile execution node for Jarvis Cyber Operations. It hosts a persistent Termux environment and, subject to compatibility and security validation, a community-supported OpenClaw gateway. It is not a replacement for the Kodachi Mission Control application, the Kodachi operating system, or a trusted policy/approval service.

The desktop/Kodachi project remains a separate user-space overlay. The Android node communicates through a narrow authenticated integration boundary. Neither side may silently acquire administrative access to the other.

## Relationship to the existing project

The existing `jarvis-cyber-ops-` repository remains the source of truth for Kodachi Mission Control, read-only host inspection, agent proposals, policy/approval records, and future isolated lab adapters.

The Android node is a separate execution environment:

- It does not install into or modify Kodachi.
- It does not change Kodachi firewall, VPN, Tor, DNS, AppArmor, systemd, or native dashboard configuration.
- It does not become a general-purpose remote shell for the Kodachi host.
- It does not receive unrestricted authority from an LLM or an OpenClaw skill.
- It may report health/capabilities and accept narrowly typed, approved work only after the integration adapter is implemented and reviewed.

## Upstream compatibility boundary

Two deployment models must not be conflated:

1. **Official OpenClaw Android companion:** upstream documentation describes Android as a node that connects to a Gateway running on a supported host. Android does not, by itself, establish official support for hosting the Gateway.
2. **Community Termux gateway hosting:** the referenced OpenClaw-on-Android (OCA) project provides a community-maintained Termux/glibc installation path intended to host OpenClaw directly on Android.

This project will evaluate the second model as an experimental mobile server. It must be labelled community-supported and device-dependent. A successful install on one device does not establish upstream support or compatibility with every Android release.

References:
- [OCA repository](https://github.com/PsProsen-Dev/OpenClawOnAndroid)
- [Original installation Gist](https://gist.github.com/PsProsen-Dev/b50ca0edfc1d41e0e9df6754c78dbf22)
- [Official OpenClaw Android platform documentation](https://docs.openclaw.ai/platforms/android)

## Target component stack

| Layer | Component | Intended responsibility | Initial state |
|---|---|---|---|
| Android runtime | Termux | User-space Linux-like environment | To be installed and verified |
| Compatibility | OCA glibc/runtime layer | Run supported Linux ARM64 binaries | Experimental; inspect and pin |
| Agent gateway | OpenClaw | Agent sessions, skills, gateway protocol | Not installed |
| Process persistence | tmux | Keep operator-managed sessions attached/detached | Planned |
| Boot integration | Termux:Boot | Restart only approved user services after reboot | Planned; opt-in |
| Remote administration | OpenSSH | Key-only administration over private network | Planned; not exposed publicly |
| Private networking | Tailscale | Authenticated private reachability | Planned; account/device enrollment required |
| Browser IDE | code-server | Browser-based editing | Optional; localhost only |
| Browser automation | Playwright/Chromium | Approved browser workflows | Optional; isolated profiles |
| Coding tools | OpenCode, Gemini CLI, Codex where supported | Human-directed development assistance | Optional; per-tool support and licensing review |
| Command center | Existing React Mission Control | Show node status and approved task state | Integration not implemented |

Do not automatically install every optional tool. Each tool needs a purpose, provenance, version pin, permission review, and independent verification.

## Logical architecture

~~~mermaid
flowchart TB
  OP[Operator] --> MC[Jarvis Mission Control]
  MC --> PB[Existing policy and approval service]
  PB -->|signed, scoped task envelope| AD[Future Android node adapter]
  AD -->|private authenticated channel| TG[Termux node API / gateway bridge]
  TG --> OC[OpenClaw gateway on loopback]
  OC --> AG[Bounded agent sessions]
  AG --> TOOLS[Allowlisted local tools]
  TOOLS --> ART[Result and evidence bundle]
  ART --> AD
  AD --> PB
  PB --> AUDIT[Existing audit trail]
  ANDROID[Android device] --- TG
  KODACHI[Kodachi host] --- MC
~~~

The diagram describes a target architecture, not a currently working integration. The Android node must not call a generic command endpoint on Mission Control, and Mission Control must not forward arbitrary model-generated shell text to Android.

## Trust boundaries and data flow

1. The operator submits a task to Mission Control.
2. The existing policy layer validates the specialist, task kind, scope, constraints, and expiry.
3. The operator approves the exact canonical task and target.
4. A future node adapter issues a short-lived, replay-resistant task envelope.
5. The Android node verifies the envelope, its audience, expiry, nonce, task schema, and allowed capability.
6. OpenClaw may plan and invoke only explicitly registered tools within the task boundary.
7. The node returns structured status and result references, not an unrestricted interactive shell.
8. Mission Control validates the result and records the event in the existing audit trail.

If any verification step fails, the node rejects the request. Network reachability is not authorization.

## Initial implementation scope

### Milestone A — Documentation and threat model
- Document the node role and upstream support distinction.
- Define network, credential, process, and agent boundaries.
- Establish a manual, inspect-before-execute installation procedure.
- Define the node health and capability report schema.
- Preserve the current Mission Control execution-disabled behavior.

### Milestone B — Device preparation
- Confirm device model, Android release, CPU ABI, free storage, battery condition, and Termux source.
- Install Termux and companion apps only from a consistent trusted source.
- Update packages and validate basic shell, TLS, DNS, and storage behavior.
- Enable battery settings appropriate for a long-running process.
- Record baseline battery, thermal, memory, and process-kill behavior.

### Milestone C — OCA source audit and controlled installation
- Pin a reviewed OCA commit or release; do not install from a moving branch in production.
- Download installer files to disk before execution.
- Review the complete bootstrap, install, platform, post-setup, update, uninstall, and root-helper scripts.
- Verify checksums/signatures where upstream provides them; otherwise record the limitation and reviewed commit.
- Disable unneeded services and optional tool installations.
- Replace unsafe network defaults before starting services.
- Keep an uninstall/recovery procedure and backup of user-owned configuration.

### Milestone D — Private access and persistence
- Keep the OpenClaw gateway bound to loopback.
- Use a private authenticated network path; do not use Tailscale Funnel or public port forwarding for the initial deployment.
- Configure SSH key-only authentication; disable password authentication.
- Restrict SSH and browser IDE access to the private interface/tailnet.
- Use tmux for operator-managed sessions and Termux:Boot only after startup/recovery tests.
- Confirm Android background-process restrictions do not silently terminate the node.

### Milestone E — Read-only Mission Control visibility
- Add a node registry entry with stable node ID and operator-controlled label.
- Poll a narrow health/capability endpoint over the private channel.
- Display online, offline, degraded, unsupported, and unverified distinctly.
- Report software versions, uptime, last heartbeat, and declared capabilities.
- Do not expose environment variables, API keys, command history, private files, or raw process arguments.

### Milestone F — Approved task integration
This milestone is blocked until the policy and adapter review passes:
- Typed task envelope with exact target, capability, constraints, expiry, nonce, and approval digest.
- Signature or authenticated integrity protection and replay rejection.
- Capability allowlist and strict input validation.
- Per-task timeout, resource budget, cancellation, and cleanup behavior.
- Structured result schema and evidence hashes.
- Audit correlation from Mission Control approval to node execution.
- Negative tests for expired, replayed, malformed, unapproved, and out-of-scope tasks.

## Node status schema (proposed)

~~~json
{
  "schema_version": "1.0",
  "node_id": "operator-assigned-stable-id",
  "node_type": "android-termux",
  "status": "unverified",
  "gateway": {
    "installed": false,
    "running": false,
    "bind": "127.0.0.1",
    "version": null
  },
  "runtime": {
    "termux": null,
    "android_api_level": null,
    "cpu_abi": null
  },
  "capabilities": [],
  "last_heartbeat": null
}
~~~

The example is a schema illustration. The placeholder ID is not a real device identity. The node must report only facts it can actually verify.

## Operational constraints

- Android is not a guaranteed 24/7 server: OEM power management, thermal throttling, battery health, process limits, and OS updates can interrupt service.
- Do not rely on the phone as the only copy of code, evidence, or credentials.
- Keep sensitive long-lived secrets out of shell history, command-line arguments, screenshots, and logs.
- Avoid root. The mobile node should run as the Termux app user.
- Do not run untrusted skills, arbitrary downloaded scripts, or unknown browser extensions.
- Browser automation must use a dedicated profile and explicit domain/task allowlists.
- No malware execution, persistence testing, credential collection, or network scanning is enabled by this integration specification.

## Acceptance criteria

The node is not marked operational until all applicable checks pass and evidence is recorded:

- [ ] Termux source and package signatures verified.
- [ ] Device ABI and Android release recorded.
- [ ] OCA commit pinned and installer scripts reviewed.
- [ ] Gateway binds to 127.0.0.1 only.
- [ ] SSH accepts keys and rejects passwords.
- [ ] No public listener or port-forward exists.
- [ ] Private-network access and device identity verified.
- [ ] Boot/restart behavior tested across reboot and Android process pressure.
- [ ] Battery, temperature, storage, and memory behavior observed.
- [ ] Secret handling and log redaction tested.
- [ ] Node health response validated against schema.
- [ ] Mission Control displays stale/offline states correctly.
- [ ] Task-envelope negative tests pass before any execution capability is enabled.
- [ ] Kodachi host files and services remain unchanged.

## Status language

Use these terms precisely:
- **Designed:** architecture/documentation exists.
- **Implemented:** code exists in the repository.
- **Installed:** installed on the named device.
- **Tested:** a named test was executed and its result recorded.
- **Verified:** required checks passed with evidence.
- **Unverified:** not yet tested on the target device or environment.

At the time this document is added, the Android node is **designed only**. No install or runtime verification is claimed.
