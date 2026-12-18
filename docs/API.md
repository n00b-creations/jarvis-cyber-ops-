# Local API Reference

Base URL: http://127.0.0.1:8765. Intended for a local user session only.

| Method | Path | Purpose | Current effect |
|---|---|---|---|
| GET | /health | Health and capability mode | Status only |
| GET | /api/v1/host/compatibility | OS, desktop, and service observations | Read-only inspection |
| GET | /api/v1/host/inventory | Fixed allowlist binary presence | Read-only inspection |
| GET | /api/v1/agents | Specialist role registry | Static metadata |
| POST | /api/v1/tasks | Submit typed task proposal | Persists plan only |
| GET | /api/v1/tasks | List proposals | Reads local SQLite |
| POST | /api/v1/tasks/{id}/approve | Approve exact proposal digest | Records approval only |
| GET | /api/v1/tasks/{id}/audit | Task audit history | Reads local SQLite |

No endpoint runs a shell command, starts a scan, launches a tool, or changes host configuration. Approval is not execution authorization.
