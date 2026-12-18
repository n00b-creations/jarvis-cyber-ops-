# System Architecture

## Context
Jarvis is a user-space companion. It observes selected host facts through a local API and renders them in Mission Control. It does not replace Kodachi's native dashboard or security services.

## Current request path
1. Operator opens the user-local desktop launcher.
2. Launcher opens the locally served frontend.
3. Frontend sends GET requests to 127.0.0.1:8765.
4. FastAPI calls read-only host-inspection functions.
5. UI displays returned facts and labels uncertain states conservatively.

## Future execution path (not implemented)
Operator request → planner → typed task proposal → policy validation → explicit approval → isolated adapter → bounded lab target → result normalization → audit record → report.

No component may skip policy validation. The adapter must not accept arbitrary shell strings or unrestricted host paths.

## Trust zones
- UI zone: user-controlled browser inputs and rendered untrusted content.
- Local API zone: narrow read-only interface bound to loopback.
- Policy zone (future): validates scope and approval state.
- Execution zone (future): rootless disposable container or VM with resource and network controls.
- Evidence zone (future): stores result metadata and provenance with access controls.

## Data minimization
The initial API returns host metadata and tool presence. Avoid collecting usernames, home-directory contents, browser data, credentials, private network inventories, process command lines, or unrelated telemetry. Future collection requires explicit purpose, retention period, and operator control.
