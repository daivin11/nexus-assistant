import time

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.config import Thresholds
from app.services.diagnostic_engine import build_report

router = APIRouter(prefix="/api")


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    duration: int = Field(default=10, ge=6, le=60)


def start_diagnostic(state, duration=10):
    thresholds = Thresholds.model_validate(state.store.settings())

    def run():
        start = time.monotonic()
        if state.jobs.stop.wait(duration + 2):
            raise ValueError("Encerrando")
        samples = [s for s in state.monitor.history() if s["monotonic"] >= start]
        report = build_report(samples, thresholds)
        report["requested_seconds"] = duration
        report["id"] = state.store.save("diagnostic", report)
        return report

    return state.jobs.submit("diagnostic", run)


@router.post("/diagnostics")
def diagnose(body: AnalysisRequest, request: Request):
    try:
        return start_diagnostic(request.app.state, body.duration)
    except ValueError as error:
        raise HTTPException(429, str(error)) from None


@router.get("/diagnostics")
def history(request: Request):
    return request.app.state.store.history("diagnostic")


@router.get("/jobs/{key}")
def job(key: str, request: Request):
    value = request.app.state.jobs.get(key)
    if not value:
        raise HTTPException(404, "Operação não encontrada nesta sessão.")
    return value


@router.get("/settings")
def settings(request: Request):
    state = request.app.state
    return {
        "thresholds": Thresholds.model_validate(state.store.settings()).model_dump(),
        "roots": list(state.config.roots),
        "applications": list(state.config.applications),
        "tasks": state.config.tasks,
        "websites": state.config.websites,
        "interval_seconds": 2,
        "retention": 200,
        "ollama": {"enabled": state.config.ollama_enabled, "model": state.config.ollama_model},
        "gesture_enabled": state.config.gesture_enabled,
        "file_history_enabled": state.config.file_history_enabled,
    }


@router.put("/settings")
def update_settings(body: Thresholds, request: Request):
    request.app.state.store.save_settings(body.model_dump())
    return {"message": "Limites de diagnóstico salvos."}
