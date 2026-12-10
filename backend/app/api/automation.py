import threading
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.services.actions import Confirmations, Routine, catalog, execute_confirmed, propose_routine, routines
from app.services.automation_engine import Automation

router = APIRouter(prefix="/api")


def setup_actions(state):
    state.action_lock = threading.Lock()
    state.last_action = 0
    state.confirmations = Confirmations()


@router.get("/automations")
def list_routines(request: Request):
    state = request.app.state
    items = []
    for routine in routines(state).values():
        problems = []
        for target in routine["actions"]:
            try:
                Automation(state.config).validate(target)
            except (ValueError, OSError):
                problems.append(f"{target}: não configurado ou indisponível")
        items.append(
            {**routine, "targets": routine["actions"], "available": not problems, "problems": problems}
        )
    return {"items": items, "catalog": catalog(state.config), "history": state.store.history("automation")}


@router.put("/routines/{key}")
def save_routine(key: str, body: Routine, request: Request):
    state = request.app.state
    if (
        key == "youtube"
        or key != body.id
        or any(action not in catalog(state.config) for action in body.actions)
    ):
        raise HTTPException(400, "Use somente ações do catálogo autorizado.")
    with state.action_lock:
        custom = state.store.document("routines", {})
        if key not in custom and len(custom) >= 20:
            raise HTTPException(400, "Máximo de 20 rotinas personalizadas.")
        custom[key] = body.model_dump()
        state.store.save_document("routines", custom)
    return {"message": "Rotina salva. A execução continua exigindo confirmação."}


@router.post("/automations/{key}")
def propose(key: str, request: Request):
    try:
        return propose_routine(request.app.state, key)
    except (ValueError, OSError):
        raise HTTPException(400, "Rotina indisponível ou não configurada.") from None


@router.get("/actions")
def pending(request: Request):
    return request.app.state.confirmations.list()


class Confirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmed: Literal[True]


@router.post("/actions/{key}/confirm")
def confirm(key: str, body: Confirmation, request: Request):
    try:
        item = request.app.state.confirmations.take(key)
        return execute_confirmed(request.app.state, item)
    except KeyError:
        raise HTTPException(404, "Confirmação expirada ou já utilizada.") from None
    except (ValueError, OSError):
        raise HTTPException(
            400, "Não foi possível executar. Aguarde 5s e solicite novamente; verifique os destinos."
        ) from None


@router.post("/actions/{key}/cancel")
def cancel(key: str, request: Request):
    try:
        request.app.state.confirmations.take(key)
    except KeyError:
        raise HTTPException(404, "Confirmação não encontrada.") from None
    return {"message": "Execução cancelada."}


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=300)


@router.post("/assistant")
def assistant(body: ChatRequest, request: Request):
    try:
        return request.app.state.assistant.reply(request.app.state, body.text)
    except (ValueError, OSError):
        raise HTTPException(
            400,
            "Não foi possível executar agora. Verifique a configuração, a conexão e se há operação em andamento.",
        ) from None


@router.get("/conversation")
def conversation(request: Request):
    return request.app.state.store.conversation()


@router.post("/conversation/clear")
def clear_conversation(request: Request):
    state = request.app.state
    if not state.assistant.lock.acquire(blocking=False):
        raise HTTPException(409, "Aguarde a resposta atual antes de limpar a conversa.")
    try:
        state.store.clear_conversation()
    finally:
        state.assistant.lock.release()
    return {"message": "Histórico local limpo."}
