"""Passive, privacy-minimized local network topology snapshot.

This module reads only kernel-provided interface metadata from sysfs/procfs.
It does not scan, resolve, probe, capture packets, or alter network settings.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

_INTERFACE_NAME = re.compile(r"^[A-Za-z0-9_.:-]{1,15}$")
_ALLOWED_STATES = {"up", "down", "unknown", "dormant", "lowerlayerdown", "notpresent", "testing"}


def _read_text(path: Path, default: str = "") -> str:
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return default


def _default_route_interface(route_file: Path) -> str | None:
    """Return interface for a default route without exposing gateway addresses."""
    content = _read_text(route_file)
    for line in content.splitlines()[1:]:
        fields = line.split()
        if len(fields) < 8:
            continue
        interface, destination, _gateway, flags = fields[:4]
        try:
            is_default = int(destination, 16) == 0
            is_up = bool(int(flags, 16) & 0x1)
        except ValueError:
            continue
        if is_default and is_up and _INTERFACE_NAME.fullmatch(interface):
            return interface
    return None


def _interface_names(sys_class_net: Path) -> Iterable[str]:
    try:
        names = (entry.name for entry in sys_class_net.iterdir() if entry.is_dir())
        return sorted(name for name in names if _INTERFACE_NAME.fullmatch(name))
    except OSError:
        return []


def collect_topology(
    sys_class_net: Path = Path("/sys/class/net"),
    route_file: Path = Path("/proc/net/route"),
) -> dict:
    """Return a normalized point-in-time snapshot of local interfaces."""
    default_route = _default_route_interface(route_file)
    nodes = [{"id": "host:local", "kind": "host", "label": "This host", "state": "observed"}]
    edges = []
    interface_count = 0

    for name in _interface_names(sys_class_net):
        state = _read_text(sys_class_net / name / "operstate", "unknown").lower()
        if state not in _ALLOWED_STATES:
            state = "unknown"
        is_loopback = name == "lo"
        node_id = f"interface:{name}"
        nodes.append({
            "id": node_id,
            "kind": "interface",
            "label": name,
            "state": state,
            "loopback": is_loopback,
            "default_route": name == default_route,
        })
        edges.append({"source": "host:local", "target": node_id, "kind": "host_interface"})
        interface_count += 1

    if default_route and any(node["id"] == f"interface:{default_route}" for node in nodes):
        nodes.append({
            "id": "route:default",
            "kind": "route",
            "label": "Default route",
            "state": "observed",
        })
        edges.append({
            "source": f"interface:{default_route}",
            "target": "route:default",
            "kind": "default_route",
        })

    canonical = json.dumps(
        {"nodes": nodes, "edges": edges},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return {
        "schema_version": "1.0",
        "snapshot_id": hashlib.sha256(canonical).hexdigest(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "local_sysfs_procfs",
        "collection_mode": "passive_read_only",
        "telemetry_status": "available" if interface_count else "unavailable",
        "summary": {
            "interface_count": interface_count,
            "default_route_present": bool(default_route),
            "external_addresses_collected": False,
            "packet_capture_enabled": False,
            "active_probing_enabled": False,
        },
        "nodes": nodes,
        "edges": edges,
    }
