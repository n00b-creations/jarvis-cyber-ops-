# Implementation Roadmap

Stages are complete only when exit criteria are demonstrated in code, tests, and supported environments.

## Phase 0 — Foundation (current)
Delivered: React + TypeScript Mission Control shell; FastAPI loopback API; read-only host compatibility and inventory; user-local launcher; backend unit tests; security and compatibility notes.
Exit criteria: backend tests pass, Python compile check passes, frontend production build succeeds in CI, and no privileged actions or arbitrary command execution exist.

## Phase 1 — Product hardening
- Typed frontend API models and explicit loading, error, and empty states.
- Accessibility review, keyboard navigation, reduced motion, responsive testing.
- Backend endpoint tests and API schema checks.
- CI dependency and static checks.
- Configuration validation and structured logs without sensitive data.

## Phase 2 — Integration adapters and labs
- Versioned adapter contract and read-only adapters first.
- Evaluate rootless Podman and disposable VM support.
- Define network isolation, resource quotas, artifact handling, cleanup.
- Review every upstream integration's license, maintenance, and threat model.

## Phase 3 — Policy, approval, and audit
- Define operator identity and local session trust assumptions.
- Deny-by-default task policy.
- Bind approval to exact task, target, parameters, and expiry.
- Tamper-evident audit events, cancellation, and timeout enforcement.

## Phase 4 — AI orchestration
- Plan-only agent workflows first.
- Structured outputs and provenance for findings.
- Route proposed actions through policy and approval gates.
- Bounded specialist roles and evidence-backed reports.
- Prompt-injection resistance for untrusted documents and tool output.

## Phase 5 — Voice and distribution
- Evaluate push-to-talk before always-on wake-word behavior.
- Document audio processing location, retention, and consent.
- Signed packaging and reproducible release builds.
- Validate on supported Kodachi 10 hardware and desktop sessions.

## Non-goals for the foundation
- Unrestricted autonomous hacking or shell access.
- Remote command-and-control infrastructure.
- Automatic modification of Kodachi system settings.
- Direct installation of BlackArch packages into the Debian host.
- Native dashboard embedding without a supported extension API.
