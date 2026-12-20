# Jarvis Cyber Operations

<p align="center"><img src="docs/images/mission-control-concept.svg" alt="Jarvis Mission Control concept art" width="100%" /></p>
<p align="center"><strong>A modular, user-space cyber operations companion for Kodachi Linux 10.</strong><br/>Mission Control · Host visibility · Human-approved workflows · Isolated tool adapters</p>

![Status](https://img.shields.io/badge/status-foundation%20phase-16b8a6) ![Frontend](https://img.shields.io/badge/frontend-React%20%2B%20TypeScript-3178c6) ![Backend](https://img.shields.io/badge/backend-FastAPI-009688) ![Host access](https://img.shields.io/badge/host%20access-read--only-success)

> **Status:** This is an actively developed companion foundation, not a finished autonomous cyber platform. The React Mission Control shell now includes a Three.js / React Three Fiber spatial viewport, in-scene HUD, cached host queries, and a responsive DOM dashboard. Agent orchestration and lab lifecycle remain plan-only; voice automation, tool execution, production container/VM lifecycle, and native Kodachi dashboard embedding are not implemented. The visual above is illustrative concept art, not a screenshot of a running application.

## 1. Vision and scope

Jarvis Cyber Operations is intended to become a cohesive desktop companion for security work on Kodachi Linux 10. It brings host visibility, security-tool discovery, investigation workflows, lab management, and AI-assisted task planning into one consistent workspace—without replacing or destabilizing the operating system's existing security controls.

### Planned workspaces

- **Mission Control:** host posture, compatibility, inventory, activity, and integration status.
- **Red Team:** authorized assessment planning, scope tracking, and controlled tool adapters.
- **Blue Team:** defensive monitoring, host posture, triage, and response coordination.
- **Purple Team:** mapping defensive coverage to approved test scenarios and documenting outcomes.
- **OSINT:** collection planning, source tracking, and evidence provenance.
- **DFIR:** incident timelines, evidence handling, and investigation notes.
- **DevSecOps:** pipeline posture, dependency review, configuration checks, and findings.
- **AI Agents:** task decomposition, specialist routing, review, and human approval.
- **Labs:** isolated containers and virtual machines for authorized practice.

The first milestone deliberately prioritizes local-only APIs and read-only host inspection. Execution capabilities must be introduced as separately reviewed modules with explicit authorization and isolation.

## 2. Design principles

1. **Overlay, not replacement:** do not patch Kodachi system files, its native dashboard, firewall, VPN, Tor, DNS, AppArmor, or service configuration.
2. **Least privilege:** run as the logged-in user. No root daemon is part of the foundation.
3. **Local by default:** bind the API to 127.0.0.1; this is not a remote management service.
4. **Human authorization:** high-impact operations require approval for the exact action, parameters, and target.
5. **Isolation before execution:** future tool execution belongs in disposable containers or dedicated lab VMs—not the UI process or host API.
6. **Evidence and auditability:** future workflows must record scope, approvals, adapter identity, timestamps, and result references.
7. **Honest capability reporting:** distinguish implemented, detected, unavailable, unverified, and planned capabilities.
8. **Documented interfaces only:** do not assume Kodachi exposes an undocumented dashboard plugin API.

## 3. Implementation status

| Capability | Status | Notes |
|---|---|---|
| React + TypeScript Mission Control shell | Implemented | Responsive dashboard with spatial 3D viewport |
| FastAPI local backend | Implemented | Health, compatibility, inventory GET endpoints |
| OS / desktop detection | Implemented | Reads os-release; detects XFCE and Cairo Dock indicators |
| Security-tool discovery | Implemented | Fixed binary allowlist; presence only |
| Selected systemd service visibility | Implemented | Read-only state inspection for fixed unit names |
| Backend unit tests | Implemented | Parser, safe subprocess invocation, allowlist discovery |
| User-local XFCE launcher | Implemented | Writes only beneath the user's home directory |
| Kodachi 10 device validation | Not verified | Requires a real Kodachi 10 host |
| Native dashboard embedding | Planned / unverified | Requires supported extension API or maintainer approval |
| Voice assistant / wake-word service | Planned | No microphone capture or voice processing enabled |
| AI agent orchestration | Implemented — plan-only | Specialist registry, proposal validation, digest-bound approval, audit events; no autonomous execution |
| Tool execution adapters | Planned | No arbitrary command endpoint exists |
| Isolated lab policy registry | Implemented — plan-only | Podman/VM profiles, deny-all policy, bounded resource proposals, approval, cleanup intent, evidence manifests; no runtime adapter |
| Runtime adapter contract | Implemented — disabled | Strict Podman spec and capability manifest; lifecycle methods fail closed; no Podman invocation or provisioning |
| Disposable Podman integration harness | Implemented — opt-in / not host-verified | Requires explicit disposable-host opt-in and a locally cached pinned image; ordinary CI skips runtime creation |

A unit-test pass is not proof of compatibility with a physical Kodachi 10 installation. Do not describe planned capabilities as operational until implementation, tests, security review, and target-host validation are complete.

## 4. Target environment and compatibility

Initial target profile:
- Kodachi OS 10.x
- Debian 13 (Trixie) family
- amd64 / x86_64 (other architectures require validation)
- XFCE desktop session; Cairo Dock optional
- Python 3.11+
- Node.js 20+ and npm

The inspector reports indicators, not certification. A Debian-family system with XFCE may be classified as a compatibility **candidate**; only an on-device test matrix can establish actual Kodachi compatibility.

Kodachi 10's public upstream describes a Tauri + Svelte native dashboard. This project uses React + TypeScript for a separate companion UI. This repository does not claim native tab embedding. Do not install Arch / BlackArch packages directly into the Debian host merely to populate the UI. Prefer supported Debian packages, vendor guidance, rootless containers, or isolated VMs after review. Missing service indicators do not prove that a security control is disabled.

See [Kodachi 10 compatibility notes](docs/COMPATIBILITY-KODACHI-10.md).

## 5. Architecture

~~~mermaid
flowchart TB
  U[Desktop operator] --> L[User-local XFCE launcher]
  L --> UI[React + TypeScript Mission Control]
  UI -->|GET only / loopback| API[FastAPI 127.0.0.1:8765]
  API --> H[Read-only host inspector]
  API --> T[Allowlisted tool discovery]
  API --> S[Allowlisted service-state inspection]
  UI -. future / gated .-> P[Policy and approval broker]
  P -. future .-> A[Isolated adapter supervisor]
  A -. future .-> C[Rootless container or lab VM]
  P -. future .-> AU[Audit events]
~~~

| Component | Responsibility | Trust boundary |
|---|---|---|
| Mission Control | Display host status and workspaces | Browser UI is untrusted input |
| FastAPI | Narrow local read-only API | Loopback-only |
| Host inspector | Read OS metadata and fixed service states | No privileged actions |
| Tool inventory | Check fixed executable names | Presence detection only |
| Policy broker (future) | Validate scope, permissions, approvals | Separate threat model required |
| Adapter supervisor (future) | Launch approved isolated adapters | No arbitrary host shell |
| Lab runtime (future) | Disposable container / VM targets | Explicit network/resource boundaries |
| Audit store (future) | Record authorization and execution metadata | Tamper-resistance design required |

## 6. Repository layout

~~~text
jarvis-cyber-ops-/
├── .github/workflows/ci.yml
├── backend/
│   ├── app/{__init__.py,host.py,main.py}
│   ├── tests/test_host.py
│   └── requirements.txt
├── docs/
│   ├── images/mission-control-concept.svg
│   ├── architecture/system-architecture.md
│   ├── SPATIAL-MISSION-CONTROL.md
│   ├── COMPATIBILITY-KODACHI-10.md
│   ├── SECURITY-BOUNDARIES.md
│   └── ROADMAP.md
├── frontend/src/{App.tsx,main.tsx,style.css}
├── frontend/{index.html,package.json,tsconfig.json,vite.config.ts}
├── scripts/install-user-launcher.sh
├── .gitignore
└── README.md
~~~

## 7. Prerequisites

- Python 3.11+ and virtual-environment support
- Node.js 20+ and npm
- Git
- XFCE session for the optional desktop launcher

Check versions:

~~~bash
python3 --version
node --version
npm --version
git --version
~~~

## 8. Local development setup

### 8.1 Clone the repository

~~~bash
git clone https://github.com/n00b-creations/jarvis-cyber-ops-.git
cd jarvis-cyber-ops-
~~~

### 8.2 Start the backend

~~~bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload
~~~

In another terminal:

~~~bash
curl --fail http://127.0.0.1:8765/health
curl --fail http://127.0.0.1:8765/api/v1/host/compatibility
curl --fail http://127.0.0.1:8765/api/v1/host/inventory
~~~

Local interactive API docs are available at http://127.0.0.1:8765/docs.

### 8.3 Start the frontend

~~~bash
cd frontend
npm install
npm run dev
~~~

Open the Vite URL printed by the command. The frontend uses http://127.0.0.1:8765 for the local API.

### 8.4 Production frontend build

~~~bash
cd frontend
npm ci
npm run build
~~~

Build output is written to frontend/dist/. The current launcher is a development convenience, not a production packaging system.

## 9. API reference

Host inventory endpoints are read-only. POST endpoints accept bounded proposals and record human approval or lifecycle intent only; they do not execute commands or provision resources.

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Backend liveness and read-only mode |
| GET | /api/v1/host/compatibility | OS, desktop, and selected service indicators |
| GET | /api/v1/host/inventory | Presence of allowlisted security/lab binaries |
| GET | /api/v1/labs/runtime/podman | Read-only Podman capability metadata |
| GET | /api/v1/labs/runtime/preflight | Read-only host/process isolation indicators |
| GET | /api/v1/labs/runtime/adapter | Disabled adapter capability manifest |

Example health response:

~~~json
{"status":"ok","mode":"read-only","version":"0.1.0"}
~~~

The compatibility endpoint returns OS metadata, compatibility indicators, service-state observations, and inspection_mode: read-only. Inventory returns allowlisted binary names, purpose, presence, and resolved path when present.

**API constraints:** bind to 127.0.0.1; do not expose on 0.0.0.0. CORS is restricted to local Vite origins. Only GET methods are enabled. Never add arbitrary command, executable path, script, or user-supplied systemd unit endpoints.

## 10. Desktop launcher

Run:

~~~bash
./scripts/install-user-launcher.sh
~~~

The script writes only to ~/.local/share/applications/. It does not use sudo and does not write to /usr/share/applications, systemd, Kodachi configuration, or Cairo Dock configuration. Add the desktop entry to Cairo Dock manually if desired. Review the script before running it. The generated entry points to the local development URL.

## 11. Security model and required controls

The foundation is intentionally non-executing. It inventories host facts and displays them; it does not perform penetration tests, modify services, change routes, or control security software.

### Current safeguards
- Fixed executable and systemd-unit allowlists.
- subprocess.run() receives an argument array; no shell=True.
- Short subprocess timeouts.
- No privileged helper or root service.
- No arbitrary command endpoint.
- Localhost binding and restricted CORS.
- GET-only API methods.
- Planned execution components are labelled as planned.

### Required before any execution adapter
1. Documented use case and authorized target scope.
2. Strict typed task schema and bounded parameters.
3. Explicit approval for the exact action and target.
4. Deny-by-default policy engine.
5. Rootless container or disposable VM boundary with network egress controls.
6. CPU, memory, process, disk, and runtime limits.
7. Secret isolation and redaction.
8. Structured audit events and traceable result artifacts.
9. Cancellation, timeout, and cleanup behavior.
10. Unit, integration, abuse-case, and target-host tests.

AI agents may propose or summarize tasks; they must not bypass policy checks or grant themselves permissions. Voice input, if implemented, is untrusted input and cannot authorize high-impact operations by itself. See [Security Boundaries](docs/SECURITY-BOUNDARIES.md).

## 12. AI and voice roadmap

The intended assistant model is a coordinator with bounded specialist roles—not an unrestricted autonomous shell agent. Potential roles include Planner, Red Team Analyst, Blue Team Analyst, Purple Team Analyst, OSINT Researcher, DFIR Analyst, DevSecOps Analyst, and Report Writer. Each role needs a narrow task contract, evidence requirements, and explicit tool permissions.

Push-to-talk, speech-to-text, text-to-speech, and wake-word support are not implemented. Microphone access, recordings, retention, and local/cloud processing must be explicitly configured and documented before enabling voice features.

## 13. Testing and quality gates

Backend tests:

~~~bash
cd backend
. .venv/bin/activate
python -m unittest discover -s tests -v
~~~

Python syntax check:

~~~bash
python -m compileall -q backend/app backend/tests
~~~

Frontend production build:

~~~bash
cd frontend
npm ci
npm run build
~~~

Kodachi 10 acceptance checklist:
- [ ] Verify OS release metadata on a real Kodachi 10 host.
- [ ] Verify XFCE detection in a normal desktop session.
- [ ] Verify Cairo Dock detection when installed.
- [ ] Compare service observations with system tools without changing state.
- [ ] Confirm frontend reaches only the local backend.
- [ ] Confirm launcher is installed only for the current user.
- [ ] Confirm no Kodachi system file or service is modified.
- [ ] Confirm UI handles API-unavailable state.
- [ ] Confirm backend listener is loopback-only.

A successful unit test run is not a substitute for this host acceptance test.

## 14. Troubleshooting

- **Host not connected:** start the backend and check curl http://127.0.0.1:8765/health.
- **Compatibility unverified:** inspect /etc/os-release and desktop session; do not force a positive result.
- **Tool absent from inventory:** only fixed allowlisted binaries are reported; this is not a complete package database.
- **Service says inactive-or-unavailable:** it may be inactive, inaccessible, or managed under a different unit name. The inspector does not change it.
- **Launcher opens a blank page:** confirm the Vite development server is running at the URL configured in the desktop entry.

## 15. Roadmap

- **Phase 0 — Foundation:** read-only host API, Mission Control shell, launcher, docs, tests.
- **Phase 1 — Hardening:** typed API contracts, UI resilience, accessibility, CI and test coverage.
- **Phase 2 — Adapters and labs:** versioned adapter contract, rootless containers, VM isolation, artifact handling.
- **Phase 3 — Policy and audit:** deny-by-default policy, exact-action approval, audit event model.
- **Phase 4 — AI orchestration:** plan-first agents, provenance, bounded specialist roles, prompt-injection defenses.
- **Phase 5 — Voice and distribution:** privacy-reviewed voice interface, signed packaging, target-host validation.

See [Roadmap](docs/ROADMAP.md).

## 16. Documentation and contribution

Repository Markdown is the current documentation source of truth. A dedicated Mintlify section is planned; no live Mintlify deployment or navigation change is claimed by this commit.

For contributions:
1. Describe the use case and expected behavior in an issue.
2. Identify whether the change touches host inspection, UI, policy, or execution boundaries.
3. Add tests, including negative and abuse cases.
4. Update compatibility and security documentation.
5. Label behavior as planned, implemented, and verified accurately.
6. Never commit credentials, tokens, private keys, customer data, or real target details.

## 17. Upstream references

- [Kodachi OS upstream](https://github.com/WMAL/kodachios)
- [Kodachi 10 stable source tree](https://github.com/WMAL/kodachios/tree/main/Kodachi-OS-10-stable)
- [Kodachi 10 integration tree](https://github.com/WMAL/kodachios/tree/main/Kodachi-OS-10-stable/open)

Upstream references are research inputs, not endorsement or proof of integration. Recheck documentation and licenses before relying on an interface or redistributing components.

## 18. License

No license is declared in this initial repository foundation. Until a license file is added, all rights are reserved by default. Review Kodachi and third-party project licenses before copying code, bundling binaries, or distributing derivative work. Keep original code, dependencies, and upstream assets separated.

---

**Jarvis Cyber Operations** is a separate Kodachi companion project. It does not replace the existing Linux-Kodachi repository or the broader CYBER-OS project.


## 12. AI agent orchestration foundation (v0.2.0)

The first orchestration milestone is deliberately **plan-only**. Specialist roles are static capability contracts; they are not yet LLM-powered autonomous agents.

### Specialist registry

| Agent | Responsibility | Execution |
|---|---|---|
| Jarvis Coordinator | Task decomposition and routing | Disabled |
| Red Team Planner | Authorized lab assessment planning | Disabled |
| Blue Team Analyst | Defensive review and hardening recommendations | Disabled |
| Purple Team Coordinator | Defensive validation planning | Disabled |
| DFIR Analyst | Incident triage and evidence planning | Disabled |
| OSINT Researcher | Lawful open-source research planning | Disabled |
| DevSecOps Reviewer | Repository and pipeline review | Disabled |

### Proposal and approval lifecycle

1. A client submits a typed proposal with agent, task kind, title, objective, scope, and constraints.
2. The API validates the specialist/task-kind pairing and the scope grammar.
3. The proposal is stored in local SQLite with a canonical SHA-256 digest.
4. The operator may approve the exact proposal by supplying the returned digest and explicit confirmation.
5. Approval is recorded as `approved_plan_only`; it does not launch a tool, shell command, scan, or agent execution.

Proposals expire for approval after 15 minutes. Supported scopes are `local-readonly` and a named `lab:<identifier>`. Lab identifiers are labels only; the current release does not provision or verify a lab.

### Orchestration endpoints

- `GET /api/v1/agents`
- `POST /api/v1/tasks`
- `GET /api/v1/tasks`
- `POST /api/v1/tasks/{id}/approve`
- `GET /api/v1/tasks/{id}/audit`

See [API reference](docs/API.md), [orchestration architecture](docs/architecture/agent-orchestration.md), and [security boundaries](docs/SECURITY-BOUNDARIES.md).

### Local state

The orchestration database defaults to `~/.local/state/jarvis-cyber-ops/orchestration.db`. Set `JARVIS_STATE_DIR` before starting the backend to choose another state directory. Do not place this database in Git.

### Explicitly not implemented

LLM provider integration, dynamic agent spawning, inter-agent messaging, tool execution, container/VM lifecycle management, voice control, and native Kodachi dashboard embedding remain future work. Approval is not execution authorization.



## 19. Isolated Lab Management foundation (v0.3.0)

The Labs workspace now provides a profile catalog and plan-only lifecycle registry for rootless Podman and disposable VM environments.

- Rootless Podman and disposable VM profile contracts; runtime provisioning adapters remain disabled.
- Read-only Podman probe reports version, rootless metadata, and reported security features; it performs no runtime mutations.
- Read-only isolation preflight reports namespace maps, subordinate ID range presence, current-process namespace/security indicators, cgroup controllers, and Podman rootless metadata; `ready` is not sandbox certification.
- Runtime adapter contract validates a pinned-image, rootless, network-none, read-only-rootfs policy; create/start/stop/delete remain disabled.
- Opt-in disposable-host integration test checks the resulting Podman container configuration and read-only rootfs; it is skipped by ordinary CI and has not been run on Kodachi 10.
- Deny-all network policy only; no host networking, host mounts, devices, capabilities, privileged mode, or port forwarding.
- Bounded resource requests: 1–4 CPU, 512–8192 MiB RAM, 2–40 GiB disk, and 15–240 minute planned TTL.
- Human approval is SHA-256-bound to the exact canonical lab proposal.
- Specialist assignment is restricted to named lab-capable roles; evidence collectors must be assigned to the lab.
- Cleanup is recorded as an intent only. No container or VM is created or removed.
- Evidence manifests record filename, digest, size, media type, and collector. Artifact bytes are not uploaded or stored.

See [Isolated Lab Management](docs/ISOLATED-LAB-MANAGEMENT.md).

**Important:** resource limits and network settings are currently validated policy metadata, not runtime-enforced controls. Do not use this version as an actual sandbox for untrusted code or malware. Runtime adapters require separate implementation, threat modeling, integration tests, and host validation.


### TTL plan supervision and lifecycle evidence (Phase 3C)

The lifecycle supervisor adds explicit, plan-only TTL scheduling, cancellation, expiry marking, and per-lab SHA-256 hash-chained event evidence.

- TTL is derived from the approved lab proposal and bound to its immutable proposal digest.
- Scheduling requires an approved plan and an explicit operator confirmation.
- Cancellation records intent only; it does not stop a container or VM.
- The operator-triggered sweep marks elapsed plans as `expired_plan_only`; it is not a background daemon or runtime watchdog.
- Lifecycle evidence recomputes the event hash chain and reports whether the returned records are internally consistent.
- Evidence is **not digitally signed** and has no external trust anchor. It does not bind to a runtime/container identity or prove cleanup.
- Runtime adapter lifecycle operations remain disabled.

Endpoints: `POST /api/v1/labs/{id}/lifecycle/schedule`, `POST /api/v1/labs/{id}/lifecycle/cancel`, `GET /api/v1/labs/{id}/lifecycle`, `GET /api/v1/labs/{id}/lifecycle/evidence`, and `POST /api/v1/labs/lifecycle/sweep`.

See [API reference](docs/API.md) and [Isolated Lab Management](docs/ISOLATED-LAB-MANAGEMENT.md).


## 12. Spatial Mission Control frontend (v0.4.0)

The frontend now includes a Three.js operations viewport built with React Three Fiber. The 3D canvas is the spatial center of Mission Control; conventional status, inventory, and workflow panels remain in the DOM for accessibility, responsive layout, and readable operational data.

### Frontend stack

- React 19 + TypeScript + Vite.
- Three.js + React Three Fiber for the scene and interaction.
- Drei for orbit controls and instanced scene objects.
- `@react-three/uikit` for a compact in-scene spatial HUD.
- Tailwind CSS utilities with a small shadcn-style Button primitive.
- Zustand for shared spatial-layer selection.
- TanStack Query for cached host queries, refresh, and 30-second polling.
- `r3f-perf` is installed for development-time render profiling.

### Current 3D viewport

- Interactive orbital core, rings, node markers, and floor grid.
- Core / Red / Blue / DFIR layer selection updates the scene accent and spatial HUD.
- Orbit and zoom controls; touch-friendly canvas sizing.
- Demand rendering and capped device-pixel ratio.
- DOM overlay readouts for host-link state, inventory count, and execution policy.
- WebGL fallback message when the browser cannot create a rendering context.

The scene is an interface visualization, not a live network topology. Node positions are illustrative until backed by authorized inventory or telemetry data. Host status and tool counts come from the existing local read-only API. The UI polls those endpoints; a WebSocket/SSE telemetry stream is not yet implemented.

### Preserved capabilities and security boundaries

The existing Agent and Labs workspaces remain separate views. Agent proposals and approvals remain plan-only. Lab profiles, preflight, disabled Podman adapter contract, TTL plans, and hash-chained lifecycle evidence remain available through the Labs workspace. No container or VM lifecycle action has been enabled by the 3D frontend.

The UI does not embed itself into Kodachi's native Tauri/Svelte dashboard and does not modify Kodachi system files. It remains a separate user-space companion. Native dashboard integration is still unverified and is not claimed.

### Frontend development

```bash
cd frontend
npm install
npm run dev
npm run build
```

The 3D scene is designed to degrade gracefully when WebGL is unavailable. Test on the target Kodachi 10 hardware before treating rendering performance, touch behavior, or browser/GPU compatibility as verified.


## 20. Android JARVIS execution node (architecture defined; deployment pending)

The Android/Termux node is a separate mobile execution environment for persistent agent workloads. It does not replace Mission Control or modify Kodachi. The current first milestone is local-only: no Gateway is installed, no remote access or SSH service is enabled, and remote task execution remains disabled. Any later private-network access must be authenticated, narrowly scoped, and independently verified. The node architecture is documented; installation and runtime verification have not been performed.

- [Android JARVIS node specification](docs/ANDROID-JARVIS-NODE.md)
- [Mobile node architecture](docs/architecture/android-mobile-node.md)
- [Mobile node threat model](docs/security/android-mobile-node-threat-model.md)
- [OCA installer audit — Samsung Galaxy Z Fold4](docs/security/OCA-INSTALLER-AUDIT-FOLD4.md)
- [Clawd/OpenClaw plugin review — partial source audit](docs/security/CLAWD-OPENCLAW-PLUGIN-REVIEW.md)

The OCA installer is not approved for blind one-command execution. Pin and review its scripts, disable unnecessary services, replace permissive network defaults, and complete the security acceptance checklist before installation. Official OpenClaw Android companion support and community Termux gateway hosting are documented as separate deployment models.
