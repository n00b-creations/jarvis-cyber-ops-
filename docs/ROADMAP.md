# Implementation Roadmap

## Phase 0 — Foundation
Delivered: React + TypeScript Mission Control shell; FastAPI local API; read-only host compatibility and inventory; user-local launcher; starter tests and documentation.

## Phase 1 — Agent orchestration foundation (v0.2.0)
Delivered: static specialist registry; typed plan proposals; agent/task-type authorization matrix; bounded local/lab scope grammar; SQLite persistence; exact-proposal SHA-256 approval; 15-minute proposal expiry; audit events; API endpoints; backend regression tests. Approval cannot trigger execution.

## Phase 2 — Mission Control workflow UI
Agent registry and task queue screens; proposal review with scope, constraints, digest, and expiry; explicit approve/reject controls and audit timeline; accessibility and responsive validation.

## Phase 3 — Isolated lab adapters
Adapter interface and capability manifests; rootless disposable container and VM lifecycle; network isolation, quotas, cleanup, artifact handling; per-adapter license and threat-model review.

## Phase 4 — AI planning
Model-backed plan generation with structured output and provenance; prompt-injection handling for untrusted tool output; no model-generated direct command execution.

## Phase 5 — Voice and distribution
Push-to-talk before wake-word behavior; explicit consent and audio retention controls; signed packages and reproducible releases.

## Non-goals
Unrestricted autonomous hacking, remote command-and-control, direct system modification, direct BlackArch package installation on Debian, and undocumented native dashboard embedding.


## Phase 2A — Isolated lab policy foundation (v0.3.0)

**Implemented:** static rootless Podman and disposable VM profile contracts; bounded resource request fields; deny-all network policy; assigned-agent allowlist; digest-bound human approval; plan-only cleanup intent; evidence manifest metadata; lab audit events.

**Not implemented:** container/VM creation, network namespace or firewall enforcement, runtime quota enforcement, snapshots, TTL watchdog, cleanup execution, artifact byte storage, malware scanning, immutable evidence retention, or host integration validation. Runtime adapters remain disabled.

**Phase 3A — Runtime adapter contract (implemented, disabled):** typed `LabRuntimeAdapter` protocol; strict immutable Podman lab specification; pinned image digest requirement; rootless-only, network-none, read-only-rootfs, no-new-privileges, drop-all-capabilities, no mounts/devices/ports/privileged/host networking; bounded resource and TTL fields; explicit disabled lifecycle methods; capability manifest reports enforcement as unverified. Contract validation is metadata-only and never invokes Podman.

**Implemented test harness, not yet executed on target hardware:** an opt-in disposable-host Podman integration test that requires two explicit environment acknowledgements and a locally cached digest-pinned image. It checks rootless mode, container configuration, and read-only-rootfs behavior, then removes the test container. Ordinary CI skips runtime creation.

**Not implemented / not verified:** approval-to-runtime binding, image allowlist/signature verification, production container creation, independent network egress verification, enforced disk quota, TTL supervisor, cancellation, verified cleanup under host failure, evidence byte handling, or Kodachi host integration tests.

**Phase 3B — Disposable-host verification harness (implemented, not executed):** opt-in checks now inspect network-none configuration and in-container route tables, read-only rootfs and mount boundaries, configured CPU/memory/PID limits, and forced-stop cleanup. The suite requires two explicit disposable-host acknowledgements plus a locally cached digest-pinned image; normal CI skips it. It does not prove external egress denial, resource enforcement under stress, TTL supervision, cancellation, daemon-failure cleanup, disk quotas, signed evidence, or Kodachi compatibility.

**Next gate:** run the suite only on an approved disposable Kodachi-compatible host, add independent external network verification and bounded resource enforcement tests, then implement a separate watchdog for TTL/cancellation and signed evidence. Keep lifecycle methods disabled until runtime evidence and independent security review pass.


**Phase 3C — TTL plan supervisor and lifecycle evidence (implemented, plan-only):** explicit schedule/cancel/sweep API, TTL derived from the approved proposal, immutable proposal-digest binding, idempotent expiry marking, and per-lab SHA-256 hash-chained lifecycle events with a verifier. This is not a background watchdog; expiry does not stop a runtime. No digital signatures, external trust anchor, runtime identity binding, or cleanup proof exists. Runtime adapter remains disabled.


## Phase 4A — Spatial Mission Control frontend (implemented; target-host validation pending)

**Implemented:** React 19 / TypeScript / Vite frontend dependency alignment; Three.js and React Three Fiber canvas; Drei orbit controls and instanced node markers; `@react-three/uikit` in-scene HUD; Zustand spatial-layer state; TanStack Query host-data cache and polling; Tailwind utility configuration and shadcn-style Button primitive; responsive DOM overlays; capped DPR, demand rendering, and WebGL fallback.

**Visualization limits:** the orbital core, rings, node markers, and grid are illustrative scene geometry, not a discovered network topology. Host and tool counts are backed by the existing read-only API; the scene itself is not yet bound to live topology or telemetry. TanStack Query currently polls host endpoints every 30 seconds; WebSocket/SSE ingestion is not implemented.

**Preserved controls:** Agent and Labs workspaces remain separate views. Approval remains plan-only; Podman runtime lifecycle remains disabled. No arbitrary command execution, container provisioning, or Kodachi system-file modification is introduced.

**Not yet verified:** physical Kodachi 10 GPU/browser compatibility, mobile touch behavior on target hardware, real telemetry ingestion, multi-monitor behavior, and performance under large node counts. `r3f-perf` is available for development profiling but should be used during local visual tuning.


## Phase 6 — Android mobile execution node (architecture defined; implementation pending)

**Defined:** Android/Termux node role; distinction between official OpenClaw Android companion support and community Termux Gateway hosting; trust boundaries; proposed health/capability/task protocol; installer review requirements; private-network access model; SSH key-only baseline; threat model; operational and security acceptance criteria.

**Not implemented:** Android installation, OCA runtime, OpenClaw gateway on device, Tailscale enrollment, SSH configuration, code-server deployment, node API, Mission Control node registry, remote task submission, or mobile execution. No device has been tested.

**Next gate:** inspect and pin the complete OCA installer dependency chain; produce a minimal hardened installation profile; validate loopback-only listeners and key-only SSH; test Termux persistence and Android process/battery behavior on the target phone. Add read-only node health visibility before implementing task submission.

**Execution gate:** keep remote task execution disabled until signed/ authenticated task envelopes, nonce/replay rejection, capability allowlists, approval-digest binding, bounded execution, cancellation, result validation, and audit correlation have passed negative and integration tests.
