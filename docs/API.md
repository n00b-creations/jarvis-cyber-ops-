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
- `GET /api/v1/labs/runtime/preflight` — read-only isolation preflight (host/process indicators only)
- `GET /api/v1/labs/runtime/adapter` — disabled Podman adapter capability manifest
- `GET /api/v1/labs/profiles`
- `GET /api/v1/labs`
- `POST /api/v1/labs`
- `POST /api/v1/labs/{id}/approve`
- `POST /api/v1/labs/{id}/cleanup`
- `POST /api/v1/labs/{id}/evidence`
- `GET /api/v1/labs/{id}/evidence`
- `GET /api/v1/labs/{id}/audit`

Lab endpoints are a plan and metadata registry only. Podman and VM adapters are disabled. The adapter manifest reports enforcement as unverified; it is not an execution interface. Evidence endpoints store metadata only, not files.


## TTL and lifecycle evidence (plan-only)

The lifecycle supervisor stores a digest-bound TTL plan after operator approval. The explicit sweep endpoint marks elapsed plans as `expired_plan_only`; it is not a background watchdog and does not stop or delete a runtime. Cancellation records intent only. Events are linked by per-lab SHA-256 hashes and can be verified through the lifecycle evidence endpoint. The chain is **not digitally signed**, has no external trust anchor, and does not establish runtime identity or cleanup. Runtime adapters remain disabled.


## Passive topology telemetry

- `GET /api/v1/topology/snapshot` — normalized point-in-time snapshot of local network interfaces and the presence of a default route.

The endpoint reads kernel metadata from `/sys/class/net` and `/proc/net/route`. It does not expose gateway addresses, interface MAC addresses, assigned IP addresses, packet contents, or remote hosts. It does not run discovery probes, packet capture, DNS resolution, or network scans. The snapshot includes a deterministic topology hash, generation timestamp, node/edge arrays, and collection flags. Polling is performed by the frontend; no streaming event channel or durable event history exists yet.
