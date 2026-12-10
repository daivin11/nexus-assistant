import time
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from app.api.diagnostics import start_diagnostic
from app.services.actions import propose_routine

router = APIRouter(prefix="/api/gesture")


class GestureEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: Literal["OPEN_DEVELOPMENT_MODE", "OPEN_STUDY_MODE", "SHOW_SYSTEM_STATUS", "START_DIAGNOSTIC"]


@router.post("/events")
def gesture(body: GestureEvent, request: Request):
    state = request.app.state
    if not state.config.gesture_enabled:
        raise HTTPException(403, "Integração Gesture Control desativada.")
    with state.action_lock:
        now = time.monotonic()
        if now - state.last_gesture < 5:
            raise HTTPException(429, "Aguarde 5 segundos entre eventos.")
        state.last_gesture = now
    try:
        if body.event == "SHOW_SYSTEM_STATUS":
            snapshot = state.monitor.latest()
            if not snapshot or now - snapshot["monotonic"] > 10:
                raise HTTPException(503, "Métricas atuais indisponíveis.")
            result = {
                "cpu": snapshot["cpu"],
                "memory": snapshot["memory"],
                "timestamp": snapshot["timestamp"],
            }
        elif body.event == "START_DIAGNOSTIC":
            result = {"job": start_diagnostic(state)}
        else:
            key = "development" if body.event == "OPEN_DEVELOPMENT_MODE" else "study"
            result = propose_routine(state, key, source="gesture")
        state.store.save(
            "gesture",
            {
                "event": body.event,
                "status": "pending_confirmation" if "confirmation" in result else "accepted",
            },
        )
        return result
    except (ValueError, OSError):
        state.store.save("gesture", {"event": body.event, "status": "rejected"})
        raise HTTPException(
            400, "Ação indisponível; verifique a configuração e as operações em andamento."
        ) from None
