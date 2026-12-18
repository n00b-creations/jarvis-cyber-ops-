"""Read-only host isolation preflight for a future lab adapter.

This module observes the current process/host only. It does not configure namespaces,
profiles, cgroups, Podman, users, firewall rules, or any other host state.
"""
from __future__ import annotations

import os
import pwd
from pathlib import Path
from typing import Any

from app.podman_inspector import inspect_podman


def _read(path: str) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except (OSError, PermissionError):
        return None


def _status(ok: bool | None) -> str:
    return "pass" if ok is True else "fail" if ok is False else "unknown"


def _link(path: str) -> str | None:\n    try:\n        return os.readlink(path)\n    except OSError:\n        return None\n\n\ndef _mapping(path: str) -> list[tuple[int, int, int]] | None:
    raw = _read(path)
    if raw is None:
        return None
    rows: list[tuple[int, int, int]] = []
    try:
        for line in raw.splitlines():
            fields = line.split()
            if len(fields) != 3:
                return None
            rows.append(tuple(int(value) for value in fields))
    except ValueError:
        return None
    return rows or None


def _subid_range(path: str, username: str) -> bool | None:
    raw = _read(path)
    if raw is None:
        return None
    for line in raw.splitlines():
        fields = line.strip().split(":")
        if len(fields) != 3:
            continue
        if fields[0] == username:
            try:
                return int(fields[2]) > 0
            except ValueError:
                return None
    return False


def _check(check_id: str, status: str, detail: str) -> dict[str, str]:
    return {"id": check_id, "status": status, "detail": detail}


def inspect_lab_isolation() -> dict[str, Any]:
    """Collect conservative, read-only isolation indicators for the current host."""
    checks: list[dict[str, str]] = []
    uid = os.getuid()
    try:
        username = pwd.getpwuid(uid).pw_name
    except KeyError:
        username = str(uid)

    uid_map = _mapping("/proc/self/uid_map")
    gid_map = _mapping("/proc/self/gid_map")
    uid_ok = bool(uid_map and uid_map[0][0] == 0 and uid_map[0][1] == uid and uid_map[0][2] >= 1)
    gid_ok = bool(gid_map and gid_map[0][0] == 0 and gid_map[0][1] == os.getgid() and gid_map[0][2] >= 1)
    checks.append(_check(
        "uid_namespace_mapping", _status(uid_ok if uid_map is not None else None),
        "Current process UID map is present and begins at the caller's host UID."
        if uid_ok else "UID mapping is absent, unreadable, malformed, or not a rootless-style mapping.",
    ))
    checks.append(_check(
        "gid_namespace_mapping", _status(gid_ok if gid_map is not None else None),
        "Current process GID map is present and begins at the caller's host GID."
        if gid_ok else "GID mapping is absent, unreadable, malformed, or not a rootless-style mapping.",
    ))

    subuid = _subid_range("/etc/subuid", username)
    subgid = _subid_range("/etc/subgid", username)
    checks.append(_check(
        "subordinate_uid_range", _status(subuid),
        "A non-empty subordinate UID range is configured for the current user."
        if subuid else "No readable non-empty subordinate UID range was found for the current user.",
    ))
    checks.append(_check(
        "subordinate_gid_range", _status(subgid),
        "A non-empty subordinate GID range is configured for the current user."
        if subgid else "No readable non-empty subordinate GID range was found for the current user.",
    ))

    current_net = _read("/proc/self/ns/net")
    init_net = _read("/proc/1/ns/net")
    net_separate = (current_net != init_net) if current_net is not None and init_net is not None else None
    checks.append(_check(
        "current_process_network_namespace", _status(net_separate),
        "The current process network namespace differs from PID 1; this is not proof of a future container's network isolation."
        if net_separate else "The current process shares PID 1's network namespace or namespace metadata is unavailable.",
    ))

    apparmor_current = _read("/proc/self/attr/current")
    apparmor_active = bool(apparmor_current and apparmor_current not in ("unconfined", ""))
    checks.append(_check(
        "current_process_apparmor", _status(apparmor_active if apparmor_current is not None else None),
        f"Current process AppArmor label: {apparmor_current}."
        if apparmor_current is not None else "Current process AppArmor label is unavailable.",
    ))

    status_text = _read("/proc/self/status")
    seccomp_value = None
    if status_text:
        for line in status_text.splitlines():
            if line.startswith("Seccomp:"):
                try:
                    seccomp_value = int(line.split(":", 1)[1].strip())
                except ValueError:
                    pass
                break
    checks.append(_check(
        "current_process_seccomp", _status(seccomp_value == 2 if seccomp_value is not None else None),
        f"Current process Seccomp mode: {seccomp_value}; this does not establish Podman container profile enforcement."
        if seccomp_value is not None else "Current process seccomp status is unavailable.",
    ))

    controllers = _read("/sys/fs/cgroup/cgroup.controllers")
    required = {"cpu", "memory", "pids"}
    available = set(controllers.split()) if controllers is not None else set()
    cgroup_ok = required.issubset(available) if controllers is not None else None
    checks.append(_check(
        "cgroup_v2_resource_controllers", _status(cgroup_ok),
        "cgroup v2 exposes cpu, memory, and pids controllers; actual per-container limits remain unverified."
        if cgroup_ok else "Required cgroup v2 controllers are missing or the controller list is unavailable.",
    ))

    podman = inspect_podman()
    podman_rootless = podman.get("rootless") is True
    checks.append(_check(
        "podman_rootless_metadata", _status(podman_rootless if podman.get("available") else None),
        "Podman reports rootless mode; this is a candidate signal, not a sandbox certification."
        if podman_rootless else "Podman is absent or does not report rootless mode.",
    ))

    statuses = [item["status"] for item in checks]
    overall = "blocked" if "fail" in statuses else "unknown" if "unknown" in statuses else "ready"
    return {
        "overall_status": overall,
        "checks": checks,
        "inspection_mode": "read-only",
        "host_configuration_changed": False,
        "runtime_mutations_performed": False,
        "runtime_provisioning_enabled": False,
        "podman": podman,
        "limitations": [
            "Checks describe the current process and host, not a newly created container or VM.",
            "A ready result is a preflight signal only; it does not prove isolation or authorize execution.",
            "No firewall, namespace, subordinate ID, AppArmor, seccomp, or cgroup settings were changed.",
        ],
    }
