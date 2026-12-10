import os
import secrets
import time
from collections import deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.activities import router as activities_router
from app.api.automation import router as automation_router
from app.api.automation import setup_actions
from app.api.diagnostics import router as diagnostic_router
from app.api.files import router as files_router
from app.api.gesture import router as gesture_router
from app.config import ORIGINS, ROOT, Thresholds, load_config
from app.database.store import Store
from app.services.activity_sessions import ActivitySessions
from app.services.assistant import AssistantService
from app.services.jobs import Jobs
from app.services.system_monitor import Monitor


def create_app(token=None, data_dir=None, config=None):
    monitor = Monitor()

    @asynccontextmanager
    async def lifespan(app):
        app.state.store = Store((data_dir or ROOT / "data") / "nexus.sqlite3")
        app.state.jobs = Jobs()
        app.state.activities = ActivitySessions(monitor, app.state.store)
        monitor.start()
        app.state.activities.thread.start()
        yield
        app.state.activities.close()
        app.state.jobs.close()
        monitor.stop()

    app = FastAPI(
        title="NEXUS Local API",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        telemetry={
            "tracing": False,
            "metrics": False,
            "logs": False,
            "operation_spans": False,
            "auto_configure": False,
        },
    )
    app.state.token = token or secrets.token_urlsafe(32)
    app.state.monitor = monitor
    app.state.config = config or load_config()
    setup_actions(app.state)
    app.state.assistant = AssistantService()
    app.state.last_gesture = 0
    app.state.gesture_token = os.environ.get("NEXUS_GESTURE_TOKEN", "")
    writes = deque()

    @app.middleware("http")
    async def secure(request: Request, call_next):
        host = request.headers.get("host", "")
        if host not in {"127.0.0.1:8000", "127.0.0.1"}:
            return JSONResponse({"detail": "Host não permitido."}, 403)
        if request.url.path.startswith("/api/"):
            origin = request.headers.get("origin")
            if origin and origin not in ORIGINS:
                return JSONResponse({"detail": "Origem não permitida."}, 403)
            if request.method not in {"GET", "HEAD", "OPTIONS"} and origin not in ORIGINS:
                return JSONResponse({"detail": "Origem local obrigatória."}, 403)
            credential = app.state.token
            if request.url.path == "/api/gesture/events":
                if not app.state.config.gesture_enabled:
                    return JSONResponse({"detail": "Integração Gesture Control desativada."}, 403)
                credential = app.state.gesture_token
                if len(credential) < 32:
                    return JSONResponse(
                        {"detail": "Configure uma credencial dedicada para Gesture Control."}, 403
                    )
            if request.method != "OPTIONS" and not secrets.compare_digest(
                request.headers.get("authorization", ""), "Bearer " + credential
            ):
                return JSONResponse({"detail": "Sessão inválida. Reabra pelo launcher."}, 401)
            try:
                length = int(request.headers.get("content-length", "0"))
                if length < 0:
                    raise ValueError
            except ValueError:
                return JSONResponse({"detail": "Comprimento de requisição inválido."}, 400)
            if length > 16384:
                return JSONResponse({"detail": "Requisição muito grande."}, 413)
            if request.method in {"POST", "PUT"}:
                now = time.monotonic()
                while writes and now - writes[0] > 60:
                    writes.popleft()
                if len(writes) >= 60:
                    return JSONResponse({"detail": "Limite de 60 operações por minuto atingido."}, 429)
                writes.append(now)
                body = bytearray()
                async for chunk in request.stream():
                    body.extend(chunk)
                    if len(body) > 16384:
                        return JSONResponse({"detail": "Requisição muito grande."}, 413)
                request._body = bytes(body)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"
        )
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(ORIGINS),
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/api/system")
    def system():
        snapshot = monitor.latest()
        if not snapshot:
            return JSONResponse({"detail": "Aguardando primeira amostra."}, 503)
        snapshot.pop("processes")
        snapshot["history"] = monitor.chart_history()
        snapshot["collector_error"] = monitor.error
        snapshot["stale"] = time.monotonic() - snapshot["monotonic"] > 10
        limits = Thresholds.model_validate(app.state.store.settings())
        alerts = []
        if not snapshot["stale"]:
            if snapshot["memory"]["percent"] >= limits.memory:
                alerts.append(
                    {
                        "metric": "RAM",
                        "observed": snapshot["memory"]["percent"],
                        "threshold": limits.memory,
                        "detail": "Uso acima do limite nesta amostra. Execute um diagnóstico para observar o período.",
                    }
                )
            for disk in snapshot["disks"]:
                if 100 - disk["percent"] < limits.disk_free:
                    alerts.append(
                        {
                            "metric": f"Espaço livre {disk['mount']}",
                            "observed": round(100 - disk["percent"], 1),
                            "threshold": limits.disk_free,
                            "detail": "Espaço livre abaixo do limite configurado.",
                        }
                    )
        snapshot["alerts"] = alerts
        return snapshot

    @app.get("/api/processes")
    def processes(
        sort: str = Query("memory", pattern="^(cpu|memory)$"), limit: int = Query(100, ge=1, le=500)
    ):
        snapshot = monitor.latest()
        if not snapshot:
            return JSONResponse({"detail": "Aguardando primeira amostra."}, 503)
        key = "cpu_percent" if sort == "cpu" else "memory_bytes"
        if time.monotonic() - snapshot["monotonic"] > 10:
            return JSONResponse({"detail": "Coleta de processos desatualizada."}, 503)
        return {
            "items": sorted(snapshot["processes"], key=lambda p: p[key] or 0, reverse=True)[:limit],
            "total": snapshot["process_count"],
            "timestamp": snapshot["timestamp"],
        }

    app.include_router(diagnostic_router)
    app.include_router(activities_router)
    app.include_router(automation_router)
    app.include_router(files_router)
    app.include_router(gesture_router)
    if (ROOT / "frontend" / "dist").exists():
        app.mount("/", StaticFiles(directory=ROOT / "frontend" / "dist", html=True), name="frontend")
    return app
