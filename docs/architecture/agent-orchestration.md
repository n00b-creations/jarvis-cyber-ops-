# Agent Orchestration and Approval Framework

## Status
Implemented in v0.2.0: specialist registry, typed plan proposals, bounded scope validation, SQLite persistence, exact-proposal digest approval, and audit events. Not implemented: LLM calls, agent-to-agent messaging, external tool adapters, command execution, container/VM lifecycle, voice control, or automatic dispatch.

## Specialist roles
Jarvis Coordinator, Red Team Planner, Blue Team Analyst, Purple Team Coordinator, DFIR Analyst, OSINT Researcher, and DevSecOps Reviewer are static role contracts, not running autonomous agents. Every role has execution=false.

## Proposal lifecycle
pending_approval → approved_plan_only. The proposal is validated against a task-kind/agent matrix and a narrow scope grammar: local-readonly or lab:<identifier>. Approval requires the SHA-256 digest of the exact canonical proposal and an explicit confirmation literal. Proposals older than 15 minutes cannot be approved. Approval records operator intent only; there is no executor to invoke.

## API
- GET /api/v1/agents — specialist registry.
- POST /api/v1/tasks — validate and persist a plan proposal.
- GET /api/v1/tasks — list the latest 100 proposals.
- POST /api/v1/tasks/{id}/approve — approve the exact proposal for planning purposes only.
- GET /api/v1/tasks/{id}/audit — retrieve proposal and approval events.

## Persistence
SQLite defaults to ~/.local/state/jarvis-cyber-ops/orchestration.db. Set JARVIS_STATE_DIR to choose another state directory. This database is local application state and must not be committed.

## Future execution gate
Before any adapter is considered, define an immutable task envelope, operator identity, target ownership proof, lab isolation boundary, network egress policy, resource/time quotas, cancellation, artifact retention, adapter allowlist, and signed audit records. A future executor must be a separate process and must never accept raw model-generated shell strings.
