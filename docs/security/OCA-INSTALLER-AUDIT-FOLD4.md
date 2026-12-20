# OCA Installer Audit — Samsung Galaxy Z Fold4

**Review status:** Static source review performed against the public OCA `master` branch on 2026-12-19. This is not a runtime test, independent security audit, or approval to execute the installer. The exact reviewed commit must be pinned before installation.

## Target device and verified preflight

- Device: Samsung Galaxy Z Fold4 (`SM-F936U`)
- Architecture: `aarch64` (verified in Termux)
- Android: 13 / API level 33 (verified)
- Supported ABIs: `arm64-v8a`, `armeabi-v7a`, `armeabi`
- RAM: 10 GiB total; approximately 4 GiB available at the time of the supplied check
- Swap: 8 GiB reported
- Termux: GitHub APK source, version `0.119.0-beta.3`, version code `1022`; debuggable build
- Termux package manager: `apt`; configured mirror: `https://mirror.fcix.net/termux`
- Termux Node.js: `v26.15.0`
- Termux npm: `12.2.3`
- OpenClaw CLI: not installed
- Root: not used and not planned

These are user-supplied device command results. They establish the reported environment at the time of collection, not a live health check.

## Storage and environment constraints

The most recent supplied filesystem check reported approximately **1.3 GiB available** on the shared device volume (100% used as reported by `df`). Earlier output showed 5.3 GiB available, so free space has varied and must be rechecked immediately before any package operation.

Reported directory sizes:
- Termux home: approximately 1.9 GiB
- Termux prefix: approximately 4.2 GiB
- Ubuntu Proot container: approximately 2.5 GiB
- `~/.npm`: approximately 490 MiB
- `~/.cargo`: approximately 756 MiB
- `~/clawd-on-desk`: approximately 682 MiB, mostly Git history
- `~/squashfs-root`: approximately 534 MiB; identified as an OpenBot 0.81.3 Electron desktop application bundle

The npm cache verification completed successfully for 1,672 entries; it garbage-collected 17 entries (about 8.6 MB). No cleanup of project directories was performed. Preserve `clawd-on-desk`, `squashfs-root` (OpenBot), the Ubuntu container, `dadsontcg`, `Termux-NetHunter`, `jarvis-sec`, and `.ssh` unless the operator explicitly approves a separately reviewed cleanup.

**Storage gate:** do not install OCA, OpenClaw, browser tooling, or optional coding agents while free space remains near 1.3 GiB. Recheck `df -h "$HOME"` first. Target at least 8–10 GiB free before a broader installation; any smaller footprint requires a deliberately reduced and measured install plan. Do not delete package directories or project data merely to reach this threshold.

## Runtime separation finding

Ubuntu Proot reports Ubuntu 26.04.1, but its `node` and `npm` resolve to the Termux executables under `/data/data/com.termux/files/usr`. Its npm global prefix also resolves to the Termux global module directory. This is a shared runtime, not an independent Ubuntu Node installation.

**Required handling:** treat native Termux as the candidate Android Gateway host. Do not install global npm packages from inside Ubuntu Proot until the prefix and executable ownership are isolated. Keep Ubuntu Proot as a separate development environment. OpenClaw is not currently installed in either environment.

## Existing local components to preserve

- `~/clawd-on-desk`: existing Clawd-on-Desk Electron project; Git working tree was reported clean at the last check.
- `~/squashfs-root`: OpenBot 0.81.3 Electron bundle, not OpenClaw and not an OpenClaw Gateway.
- `~/dadsontcg`, `~/Termux-NetHunter`, and `~/jarvis-sec`: existing project directories.
- `~/.ssh`: existing SSH material; do not overwrite, regenerate, print, or copy private keys during setup.

The Clawd-on-Desk desktop app is not assumed to run as an Android service. Any Android integration must be a separate adapter/profile and must not require the Electron desktop app to be running.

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

### F-09 — Available storage is currently below the installation gate

The latest supplied filesystem result reported approximately 1.3 GiB available, with the device volume at 100% usage. The environment already contains large, preserved development and application directories.

**Risk:** interrupted package extraction, failed upgrades, partial runtime state, and loss of working space for Android itself.

**Required mitigation:** do not start the OCA or OpenClaw installation. Recheck storage and prepare a reviewed cleanup plan that distinguishes disposable caches from project data. Do not delete `squashfs-root`, Proot containers, repositories, or SSH material as an expedient.

## Minimal deployment profile

### First milestone: local-only proof of concept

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

## Read-only recheck commands

Run in Termux immediately before any package operation:

~~~sh
printf '%s\\n' '=== DEVICE ==='
uname -m
getprop ro.build.version.release
getprop ro.build.version.sdk
getprop ro.product.model
printf '%s\\n' '=== STORAGE ==='
df -h "$HOME"
du -sh "$HOME/.npm" "$HOME/.cache" 2>/dev/null
printf '%s\\n' '=== RUNTIME ==='
node --version
npm --version
command -v node
command -v npm
printf '%s\\n' '=== OPENCLAW ==='
command -v openclaw || printf '%s\\n' 'OpenClaw CLI not installed'
~~~

These commands are diagnostic only. They do not free space or install packages.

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
- [x] Confirm Fold4 model, ARM64 ABI, Android 13/API 33, and RAM baseline from supplied device output.\n- [x] Confirm Termux GitHub build/version and current Node/npm versions from supplied output.\n- [x] Confirm OpenClaw CLI is not installed.\n- [x] Identify Ubuntu Proot's Node/npm as Termux-shared executables.\n- [x] Identify OpenBot bundle and preserve it as a separate application.\n- [ ] Recheck current free storage and reach a safe installation margin.
- [ ] Create backup and uninstall/recovery instructions.

## Current decision

**Do not run the published one-command installer unchanged on the Fold4. Do not begin installation while free space is near 1.3 GiB.** Continue with a pinned-source, minimal-profile deployment only after the package-signature issue, complete script dependency chain, and storage gate have been resolved. No OpenClaw installation, Gateway startup, remote access, or Android execution test has been performed.
