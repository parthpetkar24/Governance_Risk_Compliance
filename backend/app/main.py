from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.auth import AuthExtensionMiddleware
from app.api.routes import router
from app.models.db import get_session_factory
from app.services import ensure_initialized


@asynccontextmanager
async def lifespan(_: FastAPI):
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        ensure_initialized(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Annex: GRC SoA Builder API",
    version="1.0.0",
    description="Single-user local API for ISO 27001/42001 Statement of Applicability and regulatory overlay.",
    lifespan=lifespan,
)

app.add_middleware(AuthExtensionMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# Serve built frontend in single-container / production mode if present
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/")
    def serve_index():
        return FileResponse(str(FRONTEND_DIST / "index.html"))
