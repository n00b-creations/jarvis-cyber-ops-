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
