# Kodachi 10 Compatibility Notes

## Target
Kodachi OS 10.x, Debian 13 (Trixie), amd64, XFCE desktop, with Cairo Dock optional.

## Integration posture
This project is a separate user-space overlay. It must not replace the native Kodachi dashboard or modify Kodachi system files, networking, firewall, VPN, Tor, DNS, AppArmor, or service configuration.

Kodachi 10 upstream documents a native Tauri + Svelte dashboard. This project uses React + TypeScript for its companion interface. No native dashboard plugin API is assumed. Embedding requires a documented extension point or explicit upstream maintainer approval.

## Detection semantics
- Debian family and Trixie indicators are read from /etc/os-release.
- Kodachi detection uses release identity strings and is not cryptographic attestation.
- XFCE detection uses desktop environment metadata or the presence of xfce4-session.
- Cairo Dock detection checks for the cairo-dock executable.
- Service state is observational and may be unknown, inaccessible, inactive, or managed under another unit name.

A candidate status is not a compatibility certification. Test on a real supported Kodachi 10 host before claiming compatibility.

## Package policy
Do not install Arch / BlackArch packages directly into the Debian base. Evaluate Debian-native packages, vendor-supported install methods, rootless containers, or disposable VMs individually.

## Upstream
- https://github.com/WMAL/kodachios
- https://github.com/WMAL/kodachios/tree/main/Kodachi-OS-10-stable
