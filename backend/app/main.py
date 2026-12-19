from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.host import discover_tools, inspect_host
from app.network_topology import collect_topology
from app.agent_registry import AGENTS
from app.orchestration import (
    ApprovalRequest, TaskProposal, create_task, list_tasks, approve_task, audit_for_task,
)
from app.podman_inspector import inspect_podman
from app.lab_preflight import inspect_lab_isolation
from app.runtime_adapter import get_podman_adapter_manifest
from app.lifecycle_supervisor import (
    TTLPlanRequest, TTLCancelRequest, schedule_ttl_plan, cancel_ttl_plan,
    sweep_due_ttl_plans, lifecycle_status, lifecycle_evidence,
)
from app.lab_management import (
    LAB_PROFILES, LabProposal, LabApproval, CleanupRequest, EvidenceManifest,
    create_lab_plan, list_labs, approve_lab_plan, request_cleanup_plan,
    add_evidence_manifest, lab_evidence, lab_audit,
)

app = FastAPI(
    title="Jarvis Cyber Operations API",
    version="0.4.1",
    description="Local read-only host and topology inspector with plan-only agent and isolated-lab management.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "mode": "read-only-plus-plan-only",
        "version": "0.4.1",
        "runtime_adapters_enabled": False,
    }


@app.get("/api/v1/host/compatibility")
def compatibility():
    return inspect_host()


@app.get("/api/v1/host/inventory")
def inventory():
    return {"tools": discover_tools()}


@app.get("/api/v1/topology/snapshot")
def topology_snapshot():
    """Passive local interface topology; no active discovery or packet capture."""
    return collect_topology()


@app.get("/api/v1/agents")
def agents():
    return {"agents": AGENTS, "execution_enabled": False}


@app.post("/api/v1/tasks", status_code=201)
def submit_task(proposal: TaskProposal):
    try:
        return create_task(proposal)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/tasks")
def tasks():
    return {"tasks": list_tasks(), "execution_enabled": False}


@app.post("/api/v1/tasks/{task_id}/approve")
def approve(task_id: str, request: ApprovalRequest):
    try:
        return approve_task(task_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/v1/tasks/{task_id}/audit")
def task_audit(task_id: str):
    events = audit_for_task(task_id)
    if not events:
        raise HTTPException(status_code=404, detail="Task not found or has no audit events")
    return {"task_id": task_id, "events": events}


@app.get("/api/v1/labs/runtime/podman")
def podman_runtime_inspection():
    return inspect_podman()


@app.get("/api/v1/labs/runtime/preflight")
def lab_runtime_preflight():
    return inspect_lab_isolation()


@app.get("/api/v1/labs/runtime/adapter")
def lab_runtime_adapter_manifest():
    return get_podman_adapter_manifest()


@app.get("/api/v1/labs/profiles")
def lab_profiles():
    return {
        "profiles": LAB_PROFILES,
        "runtime_adapters_enabled": False,
        "network_policy_supported": ["deny_all"],
    }


@app.get("/api/v1/labs")
def labs():
    return {
        "labs": list_labs(),
        "runtime_adapters_enabled": False,
        "runtime_started": False,
    }


@app.post("/api/v1/labs", status_code=201)
def create_lab(proposal: LabProposal):
    try:
        return create_lab_plan(proposal)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/labs/{lab_id}/approve")
def approve_lab(lab_id: str, request: LabApproval):
    try:
        return approve_lab_plan(lab_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/v1/labs/{lab_id}/cleanup")
def cleanup_lab(lab_id: str, request: CleanupRequest):
    try:
        return request_cleanup_plan(lab_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/v1/labs/{lab_id}/evidence", status_code=201)
def register_evidence(lab_id: str, manifest: EvidenceManifest):
    try:
        return add_evidence_manifest(lab_id, manifest)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/v1/labs/{lab_id}/evidence")
def evidence(lab_id: str):
    manifests = lab_evidence(lab_id)
    if not manifests and not any(lab["id"] == lab_id for lab in list_labs()):
        raise HTTPException(status_code=404, detail="Lab plan not found")
    return {"lab_id": lab_id, "manifests": manifests, "artifact_bytes_stored": False}



@app.post("/api/v1/labs/{lab_id}/lifecycle/schedule")
def schedule_lab_ttl(lab_id: str, request: TTLPlanRequest):
    try:
        return schedule_ttl_plan(lab_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/v1/labs/{lab_id}/lifecycle/cancel")
def cancel_lab_ttl(lab_id: str, request: TTLCancelRequest):
    try:
        return cancel_ttl_plan(lab_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/v1/labs/{lab_id}/lifecycle")
def lab_lifecycle(lab_id: str):
    try:
        return lifecycle_status(lab_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/v1/labs/{lab_id}/lifecycle/evidence")
def lab_lifecycle_evidence(lab_id: str):
    try:
        return lifecycle_evidence(lab_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/v1/labs/lifecycle/sweep")
def sweep_lab_lifecycle():
    return sweep_due_ttl_plans()

@app.get("/api/v1/labs/{lab_id}/audit")
def lab_audit_events(lab_id: str):
    events = lab_audit(lab_id)
    if not events and not any(lab["id"] == lab_id for lab in list_labs()):
        raise HTTPException(status_code=404, detail="Lab plan not found")
    return {"lab_id": lab_id, "events": events}
