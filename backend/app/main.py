from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.host import discover_tools,inspect_host
from app.agent_registry import AGENTS
from app.orchestration import ApprovalRequest,TaskProposal,create_task,list_tasks,approve_task,audit_for_task
app=FastAPI(title="Jarvis Cyber Operations API",version="0.2.0",description="Local read-only host inspector and plan-only agent orchestration API.")
app.add_middleware(CORSMiddleware,allow_origins=["http://127.0.0.1:5173","http://localhost:5173"],allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["Content-Type"])
@app.get("/health")
def health(): return {"status":"ok","mode":"read-only-plus-plan-only","version":"0.2.0"}
@app.get("/api/v1/host/compatibility")
def compatibility(): return inspect_host()
@app.get("/api/v1/host/inventory")
def inventory(): return {"tools":discover_tools()}
@app.get("/api/v1/agents")
def agents(): return {"agents":AGENTS,"execution_enabled":False}
@app.post("/api/v1/tasks",status_code=201)
def submit_task(proposal:TaskProposal):
 try: return create_task(proposal)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
@app.get("/api/v1/tasks")
def tasks(): return {"tasks":list_tasks(),"execution_enabled":False}
@app.post("/api/v1/tasks/{task_id}/approve")
def approve(task_id:str,request:ApprovalRequest):
 try: return approve_task(task_id,request)
 except KeyError as exc: raise HTTPException(status_code=404,detail=str(exc)) from exc
 except ValueError as exc: raise HTTPException(status_code=409,detail=str(exc)) from exc
@app.get("/api/v1/tasks/{task_id}/audit")
def task_audit(task_id:str):
 events=audit_for_task(task_id)
 if not events: raise HTTPException(status_code=404,detail="Task not found or has no audit events")
 return {"task_id":task_id,"events":events}
