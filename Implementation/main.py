from fastapi import FastAPI
from app.api import router as api_router, unified_invoke
from app.models import ServiceInvocation
import uvicorn

app = FastAPI(title="MEC Framework Standardized")

# Standardized root endpoint for Depth 1
@app.post("/invoke")
async def root_invoke(invocation: ServiceInvocation):
    """Unified entry point for all depths (d=1 standardized)."""
    response = await unified_invoke(invocation)
    return {
        "status": "success",
        "result": response.dict()
    }

app.include_router(api_router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {"message": "MEC Prototype Active", "version": "1.0-standardized"}

import argparse
import os

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MEC Depth 1 Service")
    parser.add_argument("--port", type=int, default=int(os.getenv("MEC_PORT", 8000)), help="Port to run the service on")
    args = parser.parse_args()
    
    uvicorn.run("main:app", host="0.0.0.0", port=args.port, reload=True)
