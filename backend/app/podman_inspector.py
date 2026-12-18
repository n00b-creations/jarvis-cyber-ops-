"""Read-only Podman capability inspection.

This module never creates, starts, stops, removes, pulls, or modifies containers,
images, networks, volumes, users, or host configuration.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from typing import Any


def _run_read_only(argv: list[str], timeout: float = 4.0) -> tuple[int | None, str, str]:
    try:
        result = subprocess.run(
            argv,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "LC_ALL": "C"},
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return None, "", "timeout"
    except OSError as exc:
        return None, "", type(exc).__name__


def _nested(data: dict[str, Any], *keys: str) -> Any:
    value: Any = data
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def inspect_podman() -> dict[str, Any]:
    """Return conservative runtime capability facts from fixed read-only CLI calls."""
    binary = shutil.which("podman")
    if not binary:
        return {
            "available": False,
            "binary": None,
            "version": None,
            "rootless": "unknown",
            "security": {"seccomp": "unknown", "apparmor": "unknown", "selinux": "unknown"},
            "capability_status": "podman_not_installed",
            "inspection_mode": "read-only",
            "runtime_mutations_performed": False,
        }

    version_rc, version_out, _ = _run_read_only([binary, "version", "--format", "json"])
    info_rc, info_out, info_err = _run_read_only([binary, "info", "--format", "json"], timeout=5.0)

    version = None
    if version_rc == 0:
        try:
            version_data = json.loads(version_out)
            version = _nested(version_data, "Client", "Version") or _nested(version_data, "client", "version")
            if version is None and isinstance(version_data, dict):
                version = version_data.get("Version") or version_data.get("version")
        except (ValueError, TypeError):
            version = None

    info: dict[str, Any] = {}
    parse_error = False
    if info_rc == 0:
        try:
            parsed = json.loads(info_out)
            info = parsed if isinstance(parsed, dict) else {}
            parse_error = not bool(info)
        except (ValueError, TypeError):
            parse_error = True

    rootless = _nested(info, "host", "security", "rootless")
    if not isinstance(rootless, bool):
        rootless = "unknown"

    seccomp = _nested(info, "host", "security", "seccompEnabled")
    apparmor = _nested(info, "host", "security", "apparmorEnabled")
    selinux = _nested(info, "host", "security", "selinuxEnabled")

    def tri_state(value: Any) -> str:
        return "enabled" if value is True else "disabled" if value is False else "unknown"

    if info_rc is None:
        status = "inspection_timeout" if info_err == "timeout" else "inspection_unavailable"
    elif info_rc != 0:
        status = "podman_info_failed"
    elif parse_error:
        status = "unparseable_info"
    elif rootless is True:
        status = "rootless_candidate"
    elif rootless is False:
        status = "rootful_runtime_detected"
    else:
        status = "rootless_status_unknown"

    return {
        "available": True,
        "binary": binary,
        "version": version,
        "rootless": rootless,
        "security": {
            "seccomp": tri_state(seccomp),
            "apparmor": tri_state(apparmor),
            "selinux": tri_state(selinux),
        },
        "capability_status": status,
        "inspection_mode": "read-only",
        "runtime_mutations_performed": False,
        "warning": "Capability metadata is not proof of network isolation or a secure sandbox.",
    }
