"""FastAPI application entrypoint with timing telemetry, CORS, and SPA static serving."""

from __future__ import annotations

import logging
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.api.routes import router as api_v1_router
from backend.config.settings import get_settings
from backend.data_engineering.store import get_data_store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("aetheriq.main")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.app_name} Enterprise AI & Data Intelligence API",
        version="0.1.0",
        description="Modular Medallion Data Engineering & Grounded AI Copilot Platform",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def record_latency_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if request.url.path.startswith("/api/"):
            get_data_store().record_api_latency(elapsed_ms)
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response

    @app.get("/api/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "app": settings.app_name}

    app.include_router(api_v1_router)

    # Serve built React SPA if present
    dist_dir = settings.frontend_dist_dir
    assets_dir = dist_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):  # type: ignore[no-untyped-def]
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "API route not found"}, status_code=404)
        index_file = dist_dir / "index.html"
        if index_file.exists():
            candidate = dist_dir / full_path
            if full_path and candidate.is_file():
                return FileResponse(str(candidate))
            return FileResponse(str(index_file))
        return JSONResponse(
            {
                "message": "AetherIQ API is running. Build frontend (npm run build) to serve the UI on port 8000.",
                "docs_url": "/docs",
            }
        )

    return app


app = create_app()
