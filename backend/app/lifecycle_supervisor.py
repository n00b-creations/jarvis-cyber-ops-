"""Plan-only TTL supervision and hash-chained lifecycle evidence.

This module never launches, stops, or deletes a runtime. A sweep records that a
plan's requested lifetime elapsed; it is not a runtime watchdog and cannot prove
resource cleanup. Event hashes provide tamper-evident linkage, not signatures.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.lab_management import DB_PATH, _db as _ensure_lab_schema

GENESIS_HASH = "0" * 64


class TTLPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operator_confirmation: Literal["I_SCHEDULE_LAB_TTL_PLAN"]


class TTLCancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operator_confirmation: Literal["I_CANCEL_LAB_TTL_PLAN"]


def _timestamp(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("Lifecycle timestamps must be timezone-aware")
    return current.astimezone(timezone.utc).isoformat()


def _canonical(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _connect():
    # Ensure the canonical lab tables exist even when the first lifecycle request
    # references an unknown lab ID in a fresh state directory.
    lab_db = _ensure_lab_schema()
    lab_db.close()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(DB_PATH, timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS lifecycle_leases(
            lab_id TEXT PRIMARY KEY,
            proposal_sha256 TEXT NOT NULL,
            scheduled_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN (
                'scheduled_plan_only','cancelled_plan_only','expired_plan_only'
            )),
            updated_at TEXT NOT NULL,
            FOREIGN KEY(lab_id) REFERENCES labs(id)
        );
        CREATE TABLE IF NOT EXISTS lifecycle_events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lab_id TEXT NOT NULL,
            sequence INTEGER NOT NULL,
            event TEXT NOT NULL,
            event_at TEXT NOT NULL,
            details_json TEXT NOT NULL,
            previous_hash TEXT NOT NULL,
            event_hash TEXT NOT NULL,
            UNIQUE(lab_id, sequence),
            FOREIGN KEY(lab_id) REFERENCES labs(id)
        );
    """)
    return db


def _append_event(db: sqlite3.Connection, lab_id: str, event: str,
                  at: str, details: dict) -> dict:
    previous = db.execute(
        "SELECT sequence,event_hash FROM lifecycle_events WHERE lab_id=? ORDER BY sequence DESC LIMIT 1",
        (lab_id,),
    ).fetchone()
    sequence = (previous["sequence"] + 1) if previous else 1
    previous_hash = previous["event_hash"] if previous else GENESIS_HASH
    payload = {
        "lab_id": lab_id, "sequence": sequence, "event": event,
        "event_at": at, "details": details, "previous_hash": previous_hash,
    }
    event_hash = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
    db.execute(
        """INSERT INTO lifecycle_events
        (lab_id,sequence,event,event_at,details_json,previous_hash,event_hash)
        VALUES(?,?,?,?,?,?,?)""",
        (lab_id, sequence, event, at, _canonical(details), previous_hash, event_hash),
    )
    return {**payload, "event_hash": event_hash}


def schedule_ttl_plan(lab_id: str, request: TTLPlanRequest,
                      now: datetime | None = None) -> dict:
    at = _timestamp(now)
    with closing(_connect()) as db:
        db.execute("BEGIN IMMEDIATE")
        lab = db.execute("SELECT * FROM labs WHERE id=?", (lab_id,)).fetchone()
        if lab is None:
            db.rollback()
            raise KeyError("Lab plan not found")
        if lab["status"] != "approved_plan_only" or not lab["approved_at"]:
            db.rollback()
            raise ValueError("TTL planning requires an approved plan-only lab")
        existing = db.execute(
            "SELECT status FROM lifecycle_leases WHERE lab_id=?", (lab_id,)
        ).fetchone()
        if existing:
            db.rollback()
            raise ValueError("A lifecycle TTL plan already exists for this lab")
        proposal = json.loads(lab["proposal_json"])
        expires = datetime.fromisoformat(lab["approved_at"]) + timedelta(
            minutes=proposal["ttl_minutes"]
        )
        expires_at = _timestamp(expires)
        db.execute(
            """INSERT INTO lifecycle_leases
            (lab_id,proposal_sha256,scheduled_at,expires_at,status,updated_at)
            VALUES(?,?,?,?,?,?)""",
            (lab_id, lab["proposal_sha256"], at, expires_at, "scheduled_plan_only", at),
        )
        event = _append_event(db, lab_id, "ttl_plan_scheduled", at, {
            "proposal_sha256": lab["proposal_sha256"],
            "expires_at": expires_at, "runtime_started": False,
            "runtime_identity": None, "runtime_operations_enabled": False,
        })
        db.commit()
    return {
        "lab_id": lab_id, "status": "scheduled_plan_only",
        "scheduled_at": at, "expires_at": expires_at,
        "runtime_started": False, "runtime_operations_enabled": False,
        "event_hash": event["event_hash"],
    }


def cancel_ttl_plan(lab_id: str, request: TTLCancelRequest,
                    now: datetime | None = None) -> dict:
    at = _timestamp(now)
    with closing(_connect()) as db:
        db.execute("BEGIN IMMEDIATE")
        lease = db.execute(
            "SELECT * FROM lifecycle_leases WHERE lab_id=?", (lab_id,)
        ).fetchone()
        if lease is None:
            db.rollback()
            raise KeyError("TTL plan not found")
        if lease["status"] != "scheduled_plan_only":
            db.rollback()
            raise ValueError("Only a scheduled TTL plan can be cancelled")
        db.execute(
            "UPDATE lifecycle_leases SET status='cancelled_plan_only',updated_at=? WHERE lab_id=?",
            (at, lab_id),
        )
        event = _append_event(db, lab_id, "ttl_plan_cancelled", at, {
            "runtime_stop_performed": False, "runtime_identity": None,
        })
        db.commit()
    return {
        "lab_id": lab_id, "status": "cancelled_plan_only",
        "runtime_stop_performed": False, "event_hash": event["event_hash"],
    }


def sweep_due_ttl_plans(now: datetime | None = None) -> dict:
    """Explicitly mark due plans; this does not stop or clean up a runtime."""
    at = _timestamp(now)
    with closing(_connect()) as db:
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute(
            "SELECT * FROM lifecycle_leases WHERE status='scheduled_plan_only' AND expires_at<=? ORDER BY expires_at",
            (at,),
        ).fetchall()
        expired = []
        for row in rows:
            db.execute(
                "UPDATE lifecycle_leases SET status='expired_plan_only',updated_at=? WHERE lab_id=? AND status='scheduled_plan_only'",
                (at, row["lab_id"]),
            )
            event = _append_event(db, row["lab_id"], "ttl_plan_elapsed", at, {
                "planned_expiry": row["expires_at"],
                "runtime_stop_performed": False,
                "cleanup_verified": False,
                "runtime_identity": None,
            })
            expired.append({"lab_id": row["lab_id"], "event_hash": event["event_hash"]})
        db.commit()
    return {
        "checked_at": at, "expired_plan_count": len(expired), "expired_plans": expired,
        "runtime_operations_performed": False,
    }


def lifecycle_status(lab_id: str) -> dict:
    with closing(_connect()) as db:
        lab = db.execute("SELECT id FROM labs WHERE id=?", (lab_id,)).fetchone()
        if lab is None:
            raise KeyError("Lab plan not found")
        row = db.execute("SELECT * FROM lifecycle_leases WHERE lab_id=?", (lab_id,)).fetchone()
    if row is None:
        return {"lab_id": lab_id, "status": "not_scheduled", "runtime_operations_enabled": False}
    return {
        "lab_id": lab_id, "status": row["status"],
        "proposal_sha256": row["proposal_sha256"],
        "scheduled_at": row["scheduled_at"], "expires_at": row["expires_at"],
        "updated_at": row["updated_at"], "runtime_operations_enabled": False,
    }


def lifecycle_evidence(lab_id: str) -> dict:
    with closing(_connect()) as db:
        lab = db.execute("SELECT id FROM labs WHERE id=?", (lab_id,)).fetchone()
        if lab is None:
            raise KeyError("Lab plan not found")
        rows = db.execute(
            "SELECT * FROM lifecycle_events WHERE lab_id=? ORDER BY sequence", (lab_id,)
        ).fetchall()
    events = []
    previous_hash = GENESIS_HASH
    valid = True
    for row in rows:
        details = json.loads(row["details_json"])
        payload = {
            "lab_id": lab_id, "sequence": row["sequence"], "event": row["event"],
            "event_at": row["event_at"], "details": details,
            "previous_hash": row["previous_hash"],
        }
        calculated = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
        if row["previous_hash"] != previous_hash or calculated != row["event_hash"]:
            valid = False
        previous_hash = row["event_hash"]
        events.append({**payload, "event_hash": row["event_hash"]})
    return {
        "lab_id": lab_id, "events": events, "event_count": len(events),
        "chain_valid": valid, "chain_head": previous_hash,
        "cryptographic_signature_present": False,
        "runtime_identity_bound": False,
        "runtime_cleanup_verified": False,
    }
