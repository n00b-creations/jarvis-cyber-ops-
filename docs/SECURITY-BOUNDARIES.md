# Security Boundaries

## Current behavior
The API provides read-only host inspection and plan-only orchestration. Proposals are typed, scope-checked, persisted locally, and can receive an explicit approval record bound to a SHA-256 digest of the exact proposal. Approval does not execute anything.

## Prohibited patterns
- shell=True or shell command construction from user input.
- Endpoints accepting arbitrary executable names, paths, scripts, or systemd units.
- Running the backend as root to simplify access.
- Disabling or reconfiguring firewall, VPN, Tor, DNS, AppArmor, or other host controls.
- Passing raw model output directly to a shell or adapter.
- Treating a voice transcript as authorization.
- Treating approval of a plan as permission to run an action.

## Future adapter requirements
Every adapter must declare purpose, accepted typed inputs, required permissions, target boundary, network behavior, resource limits, output schema, and cleanup method. It must reject unknown fields and out-of-scope targets. Approval must bind to a specific action and target, not a generic allow-agent toggle.

## Secrets
Use environment variables or an approved local secret store for development credentials. Never commit .env files, API keys, tokens, private keys, cookies, or customer data. Logs and reports must redact secrets and sensitive identifiers.
