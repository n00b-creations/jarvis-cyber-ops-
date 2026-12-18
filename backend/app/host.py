"""Read-only Kodachi / Debian host inspection. No arbitrary command execution."""
from __future__ import annotations
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Optional

TOOL_ALLOWLIST = {
    "nmap": "Network mapper", "wireshark": "Packet analyzer GUI",
    "tshark": "Packet analyzer CLI", "tcpdump": "Packet capture",
    "burpsuite": "Web application testing", "nikto": "Web server scanner",
    "sqlmap": "SQL injection testing", "gobuster": "Content discovery",
    "ffuf": "Web fuzzing", "whatweb": "Web fingerprinting",
    "john": "Password auditing", "hashcat": "Password auditing",
    "yara": "Pattern-based malware classification", "lynis": "System auditing",
    "osqueryi": "Endpoint querying", "podman": "Rootless container runtime",
    "virsh": "Virtualization management CLI",
    "qemu-system-x86_64": "QEMU virtual machine runtime",
}
SERVICE_ALLOWLIST = ("apparmor", "firewalld", "nftables", "ufw", "tor", "systemd-resolved")

def _read_os_release() -> dict[str, str]:
    result: dict[str, str] = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            result[key] = value.strip().strip('"').strip("'")
    except OSError:
        pass
    return result

def _command_output(argv: list[str], timeout: float = 2.0) -> Optional[str]:
    """Run a fixed read-only command using argv; never invoke a shell."""
    try:
        completed = subprocess.run(argv, check=False, capture_output=True, text=True,
                                   timeout=timeout, env={**os.environ, "LC_ALL": "C"})
        if completed.returncode == 0:
            return completed.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None
    return None

def _service_state(unit: str) -> str:
    if not shutil.which("systemctl"):
        return "unknown"
    output = _command_output(["systemctl", "is-active", unit], timeout=1.5)
    if output:
        return output
    detail = _command_output(["systemctl", "show", unit, "--property=LoadState", "--value"], timeout=1.5)
    if detail == "not-found":
        return "not-found"
    return "inactive-or-unavailable"

def inspect_host() -> dict:
    release = _read_os_release()
    pretty = release.get("PRETTY_NAME", "Unknown Linux")
    codename = release.get("VERSION_CODENAME", "")
    id_like = release.get("ID_LIKE", "")
    debian_based = release.get("ID", "").lower() in {"debian", "kali"} or "debian" in id_like.lower()
    kodachi = "kodachi" in pretty.lower() or "kodachi" in release.get("ID", "").lower()
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    xfce = "xfce" in desktop or bool(shutil.which("xfce4-session"))
    cairo = bool(shutil.which("cairo-dock"))
    return {
        "os": {"pretty_name": pretty, "id": release.get("ID", "unknown"),
               "version_id": release.get("VERSION_ID", "unknown"),
               "codename": codename or "unknown", "kernel": platform.release(),
               "architecture": platform.machine()},
        "compatibility": {"debian_family": debian_based,
                          "debian_13_trixie": release.get("ID", "").lower() == "debian" and codename.lower() == "trixie",
                          "kodachi_detected": kodachi, "xfce_detected": xfce,
                          "cairo_dock_detected": cairo,
                          "target_profile": "Kodachi 10 / Debian 13 / XFCE",
                          "status": "candidate" if debian_based and xfce else "unverified"},
        "services": {unit: _service_state(unit) for unit in SERVICE_ALLOWLIST},
        "inspection_mode": "read-only",
    }

def discover_tools() -> list[dict[str, str | bool]]:
    found = []
    for name, purpose in TOOL_ALLOWLIST.items():
        path = shutil.which(name)
        found.append({"binary": name, "purpose": purpose, "installed": path is not None, "path": path or ""})
    return found
