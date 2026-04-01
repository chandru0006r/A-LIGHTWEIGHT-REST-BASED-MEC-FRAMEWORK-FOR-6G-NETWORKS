from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
import time
import uuid

app = FastAPI(title="MEC Containerized Service (Standardized)")

class ServiceInvocation(BaseModel):
    args: List[str] = []
    timeout: int = 30

# --- Standardized API (v1) ---

@app.get("/api/v1/services")
async def list_services():
    """Health check endpoint expected by live_experiments.py."""
    return [{"name": "standard-svc", "type": "container"}]

@app.post("/api/v1/invoke")
async def unified_invoke(invocation: ServiceInvocation):
    """Standardized invocation endpoint for measurement harness."""
    received_at = time.time()
    start_time = time.time()
    
    # Simulate a minimal execution workload (< 0.1ms)
    # The goal is to isolate orchestration overhead (Tctrl)
    
    end_time = time.time()
    execution_duration = end_time - start_time
    overhead = start_time - received_at

    return {
        "status": "success",
        "task_id": str(uuid.uuid4()),
        "service_name": "standard-svc",
        "execution_time": execution_duration,
        "overhead_latency": overhead,
        "received_at": received_at,
        "start_time": start_time,
        "end_time": end_time,
        "stdout": "Task processed by standardized container",
        "stderr": ""
    }

# --- Legacy & Compatibility Endpoints ---

@app.post("/invoke")
async def legacy_invoke(invocation: ServiceInvocation):
    """Legacy endpoint for older test scripts."""
    return await unified_invoke(invocation)

@app.get("/")
async def root():
    return {"message": "MEC Container Active", "version": "1.1"}