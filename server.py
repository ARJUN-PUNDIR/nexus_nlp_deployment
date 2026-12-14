"""
FastAPI Server Entrypoint for Nexus AI REST API
Run with: python server.py (or uvicorn server:app --reload)
Access Swagger Docs at: http://localhost:8000/docs
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router

# Initialize FastAPI App
app = FastAPI(
    title="🤖 Nexus AI Research Platform REST API",
    description="Enterprise REST API for Autonomous Multi-Agent Workflows, 2-Stage FlashRank RAG, and Stateful Memory.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS Middleware (Enables future React / Next.js / Streamlit UIs to connect)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Router
app.include_router(api_router)


import os
import socket


def get_available_port(default_port: int = 8000) -> int:
    env_port = os.environ.get("PORT")
    if env_port:
        return int(env_port)
    for p in [default_port, 8001, 8005, 8080]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    return default_port


if __name__ == "__main__":
    port = get_available_port(8000)
    print(f"\n🚀 Starting Nexus AI FastAPI Server on port {port}...")
    print(f"📖 Web Studio:     http://localhost:{port}/")
    print(f"📖 Swagger UI Docs: http://localhost:{port}/docs")
    print(f"📖 ReDoc Docs:      http://localhost:{port}/redoc\n")
    reload_enabled = os.environ.get("UVICORN_RELOAD", "false").lower() == "true"
    uvicorn.run("server:app", host="0.0.0.0", port=port, reload=reload_enabled)
