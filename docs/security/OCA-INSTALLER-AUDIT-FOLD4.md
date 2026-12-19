# OCA Installer Audit — Samsung Galaxy Z Fold4

**Review status:** Static source review performed against the public OCA `master` branch on 2026-12-19. This is not a runtime test, independent security audit, or approval to execute the installer. The exact reviewed commit must be pinned before installation.

## Target device

- Device: Samsung Galaxy Z Fold4
- CPU target: ARM64 / AArch64 (must verify on-device with `uname -m`)
- Android version/API level: not yet confirmed
- Available storage and RAM: not yet measured
- Termux installation source: not yet selected
- Root: not required and not planned

## Source files inspected

- `bootstrap.sh`
- `install.sh`
- `scripts/install-glibc.sh`
- `scripts/install-nodejs.sh`
- `platforms/openclaw/install.sh`
- `SECURITY.md`
- Public README and troubleshooting documentation

## Findings

### F-01 — Bootstrap downloads and extracts a moving branch archive

The bootstrap downloads a repository archive from a branch URL, extracts it, and runs `install.sh`. This is not an immutable source reference. The README's bootstrap raw URL and the bootstrap archive URL also use different repository spellings (`OpenClawOnAndroid` and `OpenClaw-On-Android`); redirects or repository aliases must be verified rather than assumed.

**Required mitigation:** resolve the canonical repository URL; select a reviewed release/commit; download an immutable archive; verify its SHA-256 against a separately obtained trusted release digest where available; retain the archive and audit record. Do not execute the moving-branch bootstrap in the production setup.

### F-02 — Installer enables a broad optional-tool set automatically

The inspected `install.sh` sets multiple optional tool flags to true, including tmux, ttyd, dufs, Android tools, code-server, OpenCode, Go, Chromium, Homebrew, Playwright, Qwen Code CLI, and Gemini CLI. It then installs these components without an interactive per-tool selection in the inspected path.

**Risk:** unnecessary attack surface, storage consumption, background processes, exposed web services, dependency drift, and excessive resource use on a phone.

**Required mitigation:** maintain a minimal allowlist. Initial profile should contain only the Termux prerequisites, the reviewed runtime required for OpenClaw, OpenClaw itself, tmux, and SSH only if remote administration is explicitly enabled. Exclude ttyd, dufs, code-server, Chromium/Playwright, Homebrew, Go, and all optional coding CLIs until separately justified and reviewed.

### F-03 — glibc installer disables package signature verification temporarily

The inspected `scripts/install-glibc.sh` edits pacman configuration to `SigLevel = Never` when applying its GPGME workaround, performs pacman package synchronization/installation, then restores the backup on the normal success/failure paths.

**Risk:** package authenticity is not verified during the affected transaction. A temporary bypass is still a supply-chain trust downgrade.

**Required mitigation:** do not use this path unchanged. Determine whether a current supported package/keyring fix exists. Require signature verification for all package operations. If signature verification cannot be maintained, stop installation and document the incompatibility; do not silently bypass it.

### F-04 — OpenClaw package version floats

The inspected platform installer runs `npm install -g openclaw@latest --ignore-scripts` and then `openclaw update`. This makes the resulting installation non-reproducible and can cause version drift between runs.

**Required mitigation:** pin an explicitly reviewed OpenClaw version and dependency lock/integrity metadata where supported. Record Node, npm, OpenClaw, OCA commit, and package versions. Treat update as a separate reviewed maintenance operation, not an automatic install step.

### F-05 — DNS configuration writes public resolver addresses

The platform installer creates a glibc resolver file with public DNS addresses when one is absent.

**Risk:** DNS policy may diverge from the device/network's intended resolver path, including private DNS or VPN policy.

**Required mitigation:** inspect the device's intended DNS/private-DNS/VPN behavior first. Do not hard-code public resolvers without explicit operator approval. Verify DNS behavior after installation and document any resolver override.

### F-06 — OCA security policy acknowledges permissive service binding

The repository's security policy states that OCA services bind to `0.0.0.0` by default and recommends firewall or local-network restrictions. It also describes SSH password use as the default guidance.

**Required mitigation:** audit every service and its actual bind address before starting it. Gateway and local admin interfaces must bind to loopback by default. If SSH is enabled, configure key-only authentication and private-network-only reachability. No public port forwarding or public tunnel exposure.

### F-07 — Termux:Boot is not proof of 24/7 reliability

Termux:Boot supports startup scripts after boot, but Android vendor power management and process limits can still terminate workloads.

**Required mitigation:** make startup opt-in; use a minimal boot script; test reboot recovery, battery optimization settings, thermal behavior, low-memory behavior, and process-kill recovery on the actual Fold4. Never automatically resume a pending privileged task after restart without fresh authorization.

### F-08 — Installer-level verification is not independent security verification

The installer invokes its own `tests/verify-install.sh`. Passing an installer self-check would not prove that listeners are private, package signatures were enforced, secrets are protected, Android background execution is reliable, or the node is safe to connect to Mission Control.

**Required mitigation:** add independent checks for package provenance, listener inventory, SSH authentication mode, gateway bind address, token/log exposure, reboot behavior, resource use, and task authorization rejection cases.

## Minimal deployment profile

### Allowed for initial proof of concept

- Termux from one consistent official distribution source.
- Termux packages required for TLS, shell, archive handling, and source inspection.
- OCA source at a pinned, reviewed commit, with only the required runtime scripts executed.
- glibc runtime only if signature verification remains enabled.
- Pinned Node.js runtime compatible with the reviewed OCA/OpenClaw release.
- Pinned OpenClaw package.
- tmux for manually managed persistence.
- OpenSSH only if key-only authentication and private-network ingress are verified.

### Explicitly excluded initially

- ttyd and unauthenticated web terminals.
- dufs or general-purpose file servers.
- code-server.
- Chromium and Playwright.
- Homebrew and Go unless a specific reviewed dependency requires them.
- Automatically installed coding-agent CLIs.
- Root helpers, `tsu`, or any root access path.
- Automatic installation of third-party skills.

## Samsung-specific preflight (must be collected on device)

Run only after Termux has been installed from the selected trusted source. These commands are read-only:

~~~sh
printf 'Android/Termux device preflight\n'
uname -m
getprop ro.build.version.release
getprop ro.build.version.sdk
getprop ro.product.model
getprop ro.product.manufacturer
df -h "$HOME"
free -h 2>/dev/null || cat /proc/meminfo | head
termux-info
~~~

Expected architecture is `aarch64`; if it differs, stop and reassess. Record output without sharing secrets, identifiers, or personal data.

## Gate before installation

- [ ] Confirm the canonical OCA repository URL and exact commit.
- [ ] Inspect the complete transitive installer chain, including all sourced scripts, platform patches, package setup, and uninstall/update scripts.
- [ ] Verify archive integrity and package signatures.
- [ ] Resolve the pacman signature-verification workaround without disabling verification.
- [ ] Define a minimal installation profile and remove auto-enabled optional services.
- [ ] Pin Node.js and OpenClaw versions.
- [ ] Review DNS behavior and preserve Android Private DNS/VPN expectations.
- [ ] Confirm gateway and all local interfaces bind to loopback.
- [ ] Configure key-only SSH, if needed.
- [ ] Record Fold4 Android version, ABI, free storage, and resource baseline.
- [ ] Create backup and uninstall/recovery instructions.

## Current decision

**Do not run the published one-command installer unchanged on the Fold4.** Continue with a pinned-source, minimal-profile deployment only after the package-signature issue and complete script dependency chain have been resolved. No installation has been performed and no device test is claimed.
