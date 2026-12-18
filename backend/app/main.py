from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.host import discover_tools, inspect_host

app = FastAPI(title="Jarvis Cyber Operations API", version="0.1.0",
              description="Local read-only host compatibility and inventory API.")
app.add_middleware(CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False, allow_methods=["GET"], allow_headers=["Content-Type"])

@app.get("/health")
def health():
    return {"status": "ok", "mode": "read-only", "version": "0.1.0"}

@app.get("/api/v1/host/compatibility")
def compatibility():
    return inspect_host()

@app.get("/api/v1/host/inventory")
def inventory():
    return {"tools": discover_tools()}
