"""Plan-only proposals and exact-proposal approval records. No execution adapters exist."""
from __future__ import annotations
import hashlib, json, os, sqlite3, uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field, field_validator
from app.agent_registry import AGENT_BY_ID

TaskKind = Literal["inventory_review","defensive_review","lab_assessment_plan","incident_triage_plan","osint_research_plan","devsecops_review"]
class TaskProposal(BaseModel):
    agent_id: str
    kind: TaskKind
    title: str = Field(min_length=4,max_length=120)
    objective: str = Field(min_length=12,max_length=1200)
    scope: str = Field(min_length=3,max_length=160)
    constraints: list[str] = Field(default_factory=list,max_length=12)
    @field_validator("title","objective","scope")
    @classmethod
    def clean_text(cls,value: str) -> str:
        if any(ord(c)<32 and c not in "\\t\\n" for c in value): raise ValueError("Control characters are not allowed")
        return value.strip()
class ApprovalRequest(BaseModel):
    proposal_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    operator_confirmation: Literal["I_APPROVE_THIS_PLAN"]
DB_PATH = Path(os.environ.get("JARVIS_STATE_DIR",Path.home()/".local/state/jarvis-cyber-ops"))/"orchestration.db"

def _connect():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    db=sqlite3.connect(DB_PATH,timeout=5); db.row_factory=sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL"); db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,proposal_json TEXT NOT NULL,proposal_sha256 TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL,approved_at TEXT,approved_by TEXT);
    CREATE TABLE IF NOT EXISTS audit_events(id INTEGER PRIMARY KEY AUTOINCREMENT,task_id TEXT NOT NULL,event_type TEXT NOT NULL,event_at TEXT NOT NULL,actor TEXT NOT NULL,details_json TEXT NOT NULL,FOREIGN KEY(task_id) REFERENCES tasks(id));""")
    return db

def _now(): return datetime.now(timezone.utc).isoformat()
def _digest(data): return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def validate_proposal(p: TaskProposal):
    if p.agent_id not in AGENT_BY_ID: raise ValueError("Unknown specialist agent")
    allowed={"inventory_review":{"jarvis-coordinator","blue-team-analyst"},"defensive_review":{"blue-team-analyst","devsecops-reviewer"},"lab_assessment_plan":{"red-team-planner","purple-team-coordinator"},"incident_triage_plan":{"dfir-analyst","blue-team-analyst"},"osint_research_plan":{"osint-researcher"},"devsecops_review":{"devsecops-reviewer"}}
    if p.agent_id not in allowed[p.kind]: raise ValueError("Selected agent is not authorized for this task type")
    if p.scope!="local-readonly" and not p.scope.startswith("lab:"): raise ValueError("Scope must be local-readonly or an explicitly named lab:<identifier>")
    if p.scope.startswith("lab:"):
        lab=p.scope[4:]
        if not lab or len(lab)>100 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_." for c in lab): raise ValueError("Invalid lab identifier")
    if p.kind=="lab_assessment_plan" and not p.scope.startswith("lab:"): raise ValueError("Lab assessment plans require a named lab scope")
    if p.kind!="lab_assessment_plan" and p.scope.startswith("lab:") and AGENT_BY_ID[p.agent_id]["team"] not in {"blue-team","purple-team","dfir"}: raise ValueError("This specialist cannot use the requested lab scope")

def create_task(p: TaskProposal):
    validate_proposal(p); data=p.model_dump(); digest=_digest(data); task_id=str(uuid.uuid4()); now=_now()
    with _connect() as db:
        db.execute("INSERT INTO tasks(id,proposal_json,proposal_sha256,status,created_at) VALUES(?,?,?,?,?)",(task_id,json.dumps(data,sort_keys=True),digest,"pending_approval",now))
        db.execute("INSERT INTO audit_events(task_id,event_type,event_at,actor,details_json) VALUES(?,?,?,?,?)",(task_id,"proposal_created",now,"local-operator",json.dumps({"proposal_sha256":digest})))
    return {"id":task_id,"proposal":data,"proposal_sha256":digest,"status":"pending_approval","execution_enabled":False,"created_at":now}

def list_tasks():
    with _connect() as db: rows=db.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT 100").fetchall()
    return [{"id":r["id"],"proposal":json.loads(r["proposal_json"]),"proposal_sha256":r["proposal_sha256"],"status":r["status"],"created_at":r["created_at"],"approved_at":r["approved_at"],"execution_enabled":False} for r in rows]

def approve_task(task_id: str,req: ApprovalRequest):
    now=datetime.now(timezone.utc)
    with _connect() as db:
        r=db.execute("SELECT * FROM tasks WHERE id=?",(task_id,)).fetchone()
        if r is None: raise KeyError("Task not found")
        if r["status"]!="pending_approval": raise ValueError("Task is not awaiting approval")
        if r["proposal_sha256"]!=req.proposal_sha256: raise ValueError("Approval digest does not match the exact stored proposal")
        if now-datetime.fromisoformat(r["created_at"])>timedelta(minutes=15):
            db.execute("UPDATE tasks SET status='expired' WHERE id=?",(task_id,)); raise ValueError("Proposal expired; create a new proposal")
        approved=now.isoformat()
        db.execute("UPDATE tasks SET status='approved_plan_only',approved_at=?,approved_by=? WHERE id=?",(approved,"local-operator",task_id))
        db.execute("INSERT INTO audit_events(task_id,event_type,event_at,actor,details_json) VALUES(?,?,?,?,?)",(task_id,"plan_approved",approved,"local-operator",json.dumps({"proposal_sha256":r["proposal_sha256"],"execution_started":False})))
    return {"id":task_id,"status":"approved_plan_only","approved_at":approved,"execution_enabled":False,"message":"Plan approval recorded. No command or tool was executed."}

def audit_for_task(task_id: str):
    with _connect() as db: rows=db.execute("SELECT event_type,event_at,actor,details_json FROM audit_events WHERE task_id=? ORDER BY id",(task_id,)).fetchall()
    return [{"event":r["event_type"],"at":r["event_at"],"actor":r["actor"],"details":json.loads(r["details_json"])} for r in rows]
