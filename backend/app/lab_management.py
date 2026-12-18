"""Isolated lab catalog and approval ledger. No runtime adapter or host execution exists."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.agent_registry import AGENT_BY_ID

DB_PATH = Path(os.environ.get("JARVIS_STATE_DIR", Path.home() / ".local/state/jarvis-cyber-ops")) / "labs.db"

# Profiles describe intended isolation. They are not executable runtime definitions.
LAB_PROFILES = {
    "podman-rootless": {
        "name": "Rootless Podman Lab",
        "runtime": "podman",
        "disposable": True,
        "adapter_enabled": False,
        "network_policy": "deny_all",
        "host_network": False,
        "host_mounts": [],
        "privileged": False,
        "capabilities": [],
        "devices": [],
        "port_forwards": [],
    },
    "disposable-vm": {
        "name": "Disposable Virtual Machine",
        "runtime": "vm",
        "disposable": True,
        "adapter_enabled": False,
        "network_policy": "deny_all",
        "host_network": False,
        "host_mounts": [],
        "privileged": False,
        "capabilities": [],
        "devices": [],
        "port_forwards": [],
    },
}

AGENT_LAB_ROLES = {
    "red-team-planner", "blue-team-analyst", "purple-team-coordinator",
    "dfir-analyst", "devsecops-reviewer",
}
NAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9 _.-]{2,63}$")
FILE_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$")


class LabProposal(BaseModel):
    name: str = Field(min_length=3, max_length=64)
    profile_id: Literal["podman-rootless", "disposable-vm"]
    purpose: Literal["defensive_training", "authorized_assessment", "static_malware_analysis", "incident_reproduction"]
    objective: str = Field(min_length=20, max_length=1000)
    authorization_basis: str = Field(min_length=20, max_length=500)
    assigned_agents: list[str] = Field(default_factory=list, max_length=5)
    cpu_limit: int = Field(default=2, ge=1, le=4)
    memory_mb: int = Field(default=2048, ge=512, le=8192)
    disk_gb: int = Field(default=10, ge=2, le=40)
    ttl_minutes: int = Field(default=60, ge=15, le=240)
    network_policy: Literal["deny_all"] = "deny_all"

    @field_validator("name")
    @classmethod
    def valid_name(cls, value: str) -> str:
        value = value.strip()
        if not NAME_RE.fullmatch(value):
            raise ValueError("Name must be 3-64 safe characters")
        return value

    @field_validator("objective", "authorization_basis")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.strip()
        if any(ord(c) < 32 and c not in "\t\n" for c in value):
            raise ValueError("Control characters are not allowed")
        return value

    @field_validator("assigned_agents")
    @classmethod
    def valid_agents(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("Agent assignments must be unique")
        for agent_id in values:
            if agent_id not in AGENT_LAB_ROLES or agent_id not in AGENT_BY_ID:
                raise ValueError(f"Agent is not permitted in isolated labs: {agent_id}")
        return values


class LabApproval(BaseModel):
    proposal_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    operator_confirmation: Literal["I_APPROVE_THIS_LAB_PLAN"]


class CleanupRequest(BaseModel):
    operator_confirmation: Literal["I_REQUEST_LAB_CLEANUP_PLAN"]


class EvidenceManifest(BaseModel):
    filename: str = Field(min_length=1, max_length=128)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    size_bytes: int = Field(ge=0, le=2_147_483_648)
    media_type: Literal["text/plain", "application/json", "application/pdf", "image/png", "image/jpeg", "application/octet-stream"]
    collected_by: str

    @field_validator("filename")
    @classmethod
    def safe_filename(cls, value: str) -> str:
        if not FILE_RE.fullmatch(value) or value in {".", ".."}:
            raise ValueError("Use a simple filename; paths and traversal are not accepted")
        return value

    @field_validator("collected_by")
    @classmethod
    def known_agent(cls, value: str) -> str:
        if value not in AGENT_LAB_ROLES:
            raise ValueError("Evidence collector is not an authorized lab specialist")
        return value


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _digest(data: dict) -> str:
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def _db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(DB_PATH, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS labs(
            id TEXT PRIMARY KEY, proposal_json TEXT NOT NULL, proposal_sha256 TEXT NOT NULL,
            status TEXT NOT NULL, created_at TEXT NOT NULL, approved_at TEXT,
            cleanup_requested_at TEXT
        );
        CREATE TABLE IF NOT EXISTS lab_audit(
            id INTEGER PRIMARY KEY AUTOINCREMENT, lab_id TEXT NOT NULL,
            event TEXT NOT NULL, event_at TEXT NOT NULL, actor TEXT NOT NULL,
            details_json TEXT NOT NULL, FOREIGN KEY(lab_id) REFERENCES labs(id)
        );
        CREATE TABLE IF NOT EXISTS evidence_manifests(
            id TEXT PRIMARY KEY, lab_id TEXT NOT NULL, filename TEXT NOT NULL,
            sha256 TEXT NOT NULL, size_bytes INTEGER NOT NULL, media_type TEXT NOT NULL,
            collected_by TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(lab_id) REFERENCES labs(id)
        );
    """)
    return db


def _audit(db, lab_id: str, event: str, details: dict) -> None:
    db.execute(
        "INSERT INTO lab_audit(lab_id,event,event_at,actor,details_json) VALUES(?,?,?,?,?)",
        (lab_id, event, _now(), "local-operator", json.dumps(details, sort_keys=True)),
    )


def validate_lab_proposal(proposal: LabProposal) -> None:
    for agent_id in proposal.assigned_agents:
        if agent_id not in AGENT_BY_ID:
            raise ValueError("Unknown agent assignment")
        if agent_id not in AGENT_LAB_ROLES:
            raise ValueError(f"Agent is not permitted in isolated labs: {agent_id}")
    # A lab request is only a proposal. The operator's authorization statement is
    # recorded for review; it is not independently verified by this local service.
    if proposal.network_policy != "deny_all":
        raise ValueError("Only fully isolated, deny-all network policy is supported")
    if proposal.memory_mb > 8192 or proposal.cpu_limit > 4:
        raise ValueError("Requested resources exceed the local safety ceiling")


def create_lab_plan(proposal: LabProposal) -> dict:
    validate_lab_proposal(proposal)
    data = proposal.model_dump()
    profile = LAB_PROFILES[data["profile_id"]]
    data["enforced_profile"] = profile
    digest = _digest(data)
    lab_id = str(uuid.uuid4())
    created = _now()
    with closing(_db()) as db:
        db.execute(
            "INSERT INTO labs(id,proposal_json,proposal_sha256,status,created_at) VALUES(?,?,?,?,?)",
            (lab_id, json.dumps(data, sort_keys=True), digest, "pending_approval", created),
        )
        _audit(db, lab_id, "lab_plan_created", {"proposal_sha256": digest, "runtime_started": False})
        db.commit()
    return {
        "id": lab_id, "proposal": data, "proposal_sha256": digest,
        "status": "pending_approval", "runtime_started": False,
        "adapter_enabled": False, "created_at": created,
    }


def list_labs() -> list[dict]:
    with closing(_db()) as db:
        rows = db.execute("SELECT * FROM labs ORDER BY created_at DESC LIMIT 100").fetchall()
    return [{
        "id": row["id"], "proposal": json.loads(row["proposal_json"]),
        "proposal_sha256": row["proposal_sha256"], "status": row["status"],
        "created_at": row["created_at"], "approved_at": row["approved_at"],
        "runtime_started": False, "adapter_enabled": False,
    } for row in rows]


def approve_lab_plan(lab_id: str, request: LabApproval) -> dict:
    now = datetime.now(timezone.utc)
    with closing(_db()) as db:
        row = db.execute("SELECT * FROM labs WHERE id=?", (lab_id,)).fetchone()
        if row is None:
            raise KeyError("Lab plan not found")
        if row["status"] != "pending_approval":
            raise ValueError("Lab plan is not awaiting approval")
        if row["proposal_sha256"] != request.proposal_sha256:
            raise ValueError("Approval digest does not match the exact lab proposal")
        if now - datetime.fromisoformat(row["created_at"]) > timedelta(minutes=15):
            db.execute("UPDATE labs SET status='expired' WHERE id=?", (lab_id,))
            _audit(db, lab_id, "lab_plan_expired", {})
            db.commit()
            raise ValueError("Lab plan expired; create a new plan")
        approved = now.isoformat()
        db.execute("UPDATE labs SET status='approved_plan_only',approved_at=? WHERE id=?", (approved, lab_id))
        _audit(db, lab_id, "lab_plan_approved", {"runtime_started": False, "execution_authorized": False})
        db.commit()
    return {
        "id": lab_id, "status": "approved_plan_only", "approved_at": approved,
        "runtime_started": False, "execution_authorized": False,
        "message": "Plan approval recorded. No container or VM was created.",
    }


def request_cleanup_plan(lab_id: str, request: CleanupRequest) -> dict:
    with closing(_db()) as db:
        row = db.execute("SELECT * FROM labs WHERE id=?", (lab_id,)).fetchone()
        if row is None:
            raise KeyError("Lab plan not found")
        if row["status"] not in {"approved_plan_only", "cleanup_plan_only"}:
            raise ValueError("Only an approved lab plan can receive a cleanup plan")
        now = _now()
        db.execute("UPDATE labs SET status='cleanup_plan_only',cleanup_requested_at=? WHERE id=?", (now, lab_id))
        _audit(db, lab_id, "cleanup_plan_requested", {"runtime_cleanup_performed": False})
        db.commit()
    return {
        "id": lab_id, "status": "cleanup_plan_only",
        "runtime_cleanup_performed": False,
        "message": "Cleanup intent recorded. No runtime existed and no host resources were changed.",
    }


def add_evidence_manifest(lab_id: str, manifest: EvidenceManifest) -> dict:
    with closing(_db()) as db:
        row = db.execute("SELECT * FROM labs WHERE id=?", (lab_id,)).fetchone()
        if row is None:
            raise KeyError("Lab plan not found")
        proposal = json.loads(row["proposal_json"])
        if row["status"] not in {"approved_plan_only", "cleanup_plan_only"}:
            raise ValueError("Evidence manifests require an approved lab plan")
        if manifest.collected_by not in proposal["assigned_agents"]:
            raise ValueError("Collector is not assigned to this lab")
        evidence_id = str(uuid.uuid4())
        created = _now()
        db.execute(
            """INSERT INTO evidence_manifests
            (id,lab_id,filename,sha256,size_bytes,media_type,collected_by,created_at)
            VALUES(?,?,?,?,?,?,?,?)""",
            (evidence_id, lab_id, manifest.filename, manifest.sha256,
             manifest.size_bytes, manifest.media_type, manifest.collected_by, created),
        )
        _audit(db, lab_id, "evidence_manifest_registered", {
            "evidence_id": evidence_id, "sha256": manifest.sha256,
            "size_bytes": manifest.size_bytes, "bytes_stored": False,
        })
        db.commit()
    return {
        "id": evidence_id, "lab_id": lab_id, "filename": manifest.filename,
        "sha256": manifest.sha256, "size_bytes": manifest.size_bytes,
        "media_type": manifest.media_type, "collected_by": manifest.collected_by,
        "created_at": created, "bytes_stored": False,
    }


def lab_evidence(lab_id: str) -> list[dict]:
    with closing(_db()) as db:
        rows = db.execute(
            "SELECT * FROM evidence_manifests WHERE lab_id=? ORDER BY created_at",
            (lab_id,),
        ).fetchall()
    return [{
        "id": r["id"], "filename": r["filename"], "sha256": r["sha256"],
        "size_bytes": r["size_bytes"], "media_type": r["media_type"],
        "collected_by": r["collected_by"], "created_at": r["created_at"],
        "bytes_stored": False,
    } for r in rows]


def lab_audit(lab_id: str) -> list[dict]:
    with closing(_db()) as db:
        rows = db.execute(
            "SELECT event,event_at,actor,details_json FROM lab_audit WHERE lab_id=? ORDER BY id",
            (lab_id,),
        ).fetchall()
    return [{
        "event": r["event"], "at": r["event_at"], "actor": r["actor"],
        "details": json.loads(r["details_json"]),
    } for r in rows]
