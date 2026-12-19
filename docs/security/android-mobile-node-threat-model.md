# Android Mobile Node Threat Model

## Assets

- OpenClaw gateway authentication token and provider credentials.
- SSH private/public key material and host identity.
- Termux home directory, source checkouts, and local configuration.
- Agent task envelopes, approvals, results, and evidence metadata.
- Private-network device identity and access policy.
- Browser IDE and automation profiles.

## Trust boundaries

1. Android application sandbox and Termux user.
2. OCA installer and downloaded dependencies.
3. OpenClaw gateway and third-party skills.
4. SSH and private-network ingress.
5. Browser IDE / Playwright browser profile.
6. Mission Control policy service and future node adapter.
7. Human operator and approval interface.

## Threats and required mitigations

| Threat | Risk | Required control |
|---|---|---|
| Installer compromise or moving branch | Arbitrary code runs in Termux user context | Pin commit/release, inspect all scripts, download before execution, verify integrity where possible |
| Default or weak SSH credentials | Unauthorized access to Termux files and processes | Key-only SSH, disable password auth, private network only |
| Services listening on all interfaces | Exposure to LAN or untrusted networks | Loopback bind by default; explicit allowlisted private ingress only |
| Gateway token theft | Unauthorized agent control | Strong generated token, restricted file permissions, no token in URLs/logs/screenshots, rotation |
| Malicious OpenClaw skill | Data theft or unsafe local actions | Review source, install allowlisted skills only, minimal permissions, isolated workspace |
| Prompt injection in web/file content | Agent follows untrusted instructions | Treat retrieved content as data; tool policy independent of model instructions |
| Compromised coding CLI | Repository or credential access | Per-tool credentials, scoped tokens, dedicated workspaces, human review |
| Browser session compromise | Account takeover or data exfiltration | Dedicated profile, no personal browser profile, domain allowlist, explicit approval |
| Android process killing | Silent loss of service or incomplete work | Heartbeat, durable task states, recovery tests, no blind task resumption |
| Thermal/battery/storage exhaustion | Device degradation or data loss | Resource budgets, temperature/battery monitoring, retention limits, shutdown thresholds |
| Replay or forged task envelope | Repeated or unauthorized execution | Authenticated integrity, nonce, audience, expiry, approval digest, idempotency |
| Audit tampering | False claims about completed actions | Append-only event design, hash chaining/signing, remote backup, independent verification |

## Required baseline configuration

- Run without root.
- Keep OpenClaw gateway bound to loopback.
- Do not expose ports through router port forwarding.
- Do not use Tailscale Funnel for the initial deployment.
- Use a private authenticated network for remote administration.
- Configure SSH public-key authentication and disable password authentication.
- Protect private keys and gateway tokens with restrictive file permissions.
- Keep code-server and terminal web interfaces on loopback and behind authenticated private access.
- Do not expose unauthenticated ttyd, dufs, or other web terminal/file-server processes.
- Disable optional installers and services that are not required.
- Keep browser automation profiles separate from personal accounts.
- Maintain a documented update and rollback process.
- Redact secrets from logs and audit records.

## OCA-specific review findings

The referenced OCA repository's own security policy states that it installs an SSH server and that services bind to `0.0.0.0` by default. Its documentation recommends strong passwords and suggests key-based authentication. This project adopts a stricter baseline: key-only SSH and loopback-first listeners, with private ingress added only after review.

The original Gist also documents a default SSH password. That configuration must not be used.

The installer enables multiple optional components, including web terminals, file serving, code-server, browser automation, and coding CLIs. Do not assume that installing the bundle securely configures every service. Review each listener, authentication mode, filesystem scope, and update mechanism independently.

## Incident response

If compromise is suspected:

1. Disconnect the node from the private network.
2. Stop the gateway and all optional web services.
3. Preserve relevant logs without copying secrets into tickets or chat.
4. Revoke and rotate provider credentials and gateway tokens from a trusted device.
5. Rotate SSH keys and remove old authorized keys.
6. Review installed skills, shell startup files, Termux:Boot scripts, and recent package changes.
7. Rebuild from a pinned, reviewed source revision if integrity cannot be established.
8. Re-enroll the device and verify the node identity before reconnecting it.

## Security acceptance tests

- [ ] SSH password authentication fails.
- [ ] SSH public-key authentication succeeds only for the approved key.
- [ ] Gateway listener is loopback-only.
- [ ] No optional service listens on an unapproved interface.
- [ ] Gateway token is not present in shell history, process arguments, logs, or screenshots.
- [ ] Browser IDE and terminal UI require private authenticated access.
- [ ] Untrusted skill installation is blocked by operating procedure.
- [ ] Invalid, expired, replayed, or wrongly targeted task envelopes are rejected.
- [ ] Node recovery does not resume a task without revalidation.
- [ ] Logs redact credentials and sensitive values.

No deployment or test pass is claimed by this threat-model document.
