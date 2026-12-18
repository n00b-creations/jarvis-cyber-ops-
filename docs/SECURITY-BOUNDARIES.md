# Security Boundaries

## Current behavior
The current API is a local read-only inspector. It reads OS release metadata, checks fixed executable names, and queries a fixed set of systemd unit names. It does not execute user-provided commands or change host state.

## Prohibited patterns
- shell=True or shell command construction from user input.
- Endpoints accepting arbitrary executable names, paths, scripts, or systemd units.
- Running the backend as root to simplify access.
- Disabling or reconfiguring firewall, VPN, Tor, DNS, AppArmor, or other host controls.
- Passing raw model output directly to a shell or adapter.
- Treating a voice transcript as authorization.

## Future adapter requirements
Every adapter must declare its purpose, accepted typed inputs, required permissions, target boundary, network behavior, resource limits, output schema, and cleanup method. It must reject unknown fields and out-of-scope targets. Approval must bind to a specific action and target, not a generic “allow agent” toggle.

## Secrets
Use environment variables or an approved local secret store for development credentials. Never commit .env files, API keys, tokens, private keys, cookies, or customer data. Logs and reports must redact secrets and sensitive identifiers.

## Vulnerability reporting
Do not publish exploit details or sensitive host information in public issues. Use a private disclosure channel controlled by the repository owner.
