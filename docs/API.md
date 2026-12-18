# API Reference

All endpoints bind to the local loopback API. Host inspection endpoints are read-only. Agent and lab approvals record plans only; they never execute commands or provision resources.

## Health and host
- `GET /health`
- `GET /api/v1/host/compatibility`
- `GET /api/v1/host/inventory`

## AI orchestration
- `GET /api/v1/agents`
- `POST /api/v1/tasks`
- `GET /api/v1/tasks`
- `POST /api/v1/tasks/{id}/approve`
- `GET /api/v1/tasks/{id}/audit`

## Isolated labs
- `GET /api/v1/labs/runtime/podman` — read-only Podman capability inspection
- `GET /api/v1/labs/runtime/preflight` — read-only isolation preflight (host/process indicators only)\n- `GET /api/v1/labs/runtime/adapter` — disabled Podman adapter capability manifest
- `GET /api/v1/labs/profiles`
- `GET /api/v1/labs`
- `POST /api/v1/labs`
- `POST /api/v1/labs/{id}/approve`
- `POST /api/v1/labs/{id}/cleanup`
- `POST /api/v1/labs/{id}/evidence`
- `GET /api/v1/labs/{id}/evidence`
- `GET /api/v1/labs/{id}/audit`

Lab endpoints are a plan and metadata registry only. Podman and VM adapters are disabled. The adapter manifest reports enforcement as unverified; it is not an execution interface. Evidence endpoints store metadata only, not files.
