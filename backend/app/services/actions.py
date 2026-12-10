import secrets
import threading
import time

from pydantic import BaseModel, ConfigDict, Field

from app.services.automation_engine import Automation


class Routine(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,39}$")
    name: str = Field(min_length=1, max_length=60)
    description: str = Field(default="", max_length=200)
    actions: list[str] = Field(min_length=1, max_length=10)


def catalog(config):
    return (
        [f"app:{key}" for key in config.applications]
        + [f"site:{key}" for key in config.websites]
        + [f"folder:{key}" for key in config.roots]
        + ["tasks:local"]
    )


def routines(state):
    defaults = {
        key: {"id": key, "name": key, "description": "", "actions": actions}
        for key, actions in state.config.routines.items()
    }
    defaults.update(state.store.document("routines", {}))
    return defaults


class Confirmations:
    def __init__(self):
        self.lock = threading.Lock()
        self.pending = {}

    def list(self):
        with self.lock:
            now = time.monotonic()
            self.pending = {k: v for k, v in self.pending.items() if now < v["expires"]}
            return [{k: v for k, v in item.items() if k != "expires"} for item in self.pending.values()]

    def propose(self, routine, targets, source="system"):
        self.list()
        with self.lock:
            if len(self.pending) >= 5:
                raise ValueError("Confirme ou cancele as ações pendentes antes de continuar.")
            key = secrets.token_urlsafe(18)
            item = {
                "id": key,
                "routine": routine,
                "targets": list(targets),
                "source": source,
                "expires": time.monotonic() + 120,
            }
            self.pending[key] = item
            return {
                "message": "Revise os destinos e confirme a execução no painel de ações pendentes.",
                "source": "system",
                "confirmation": {k: v for k, v in item.items() if k != "expires"},
            }

    def take(self, key):
        with self.lock:
            item = self.pending.pop(key, None)
        if not item or time.monotonic() >= item["expires"]:
            raise KeyError("Confirmação expirada ou já utilizada.")
        return item


def propose_routine(state, key, source="system"):
    available = routines(state)
    if key == "youtube":
        targets = ["site:youtube"]
    elif key in available:
        targets = available[key]["actions"]
    else:
        raise ValueError("Rotina não autorizada.")
    automation = Automation(state.config)
    for target in targets:
        automation.validate(target)
    return state.confirmations.propose(key, targets, source)


def execute_confirmed(state, item):
    with state.action_lock:
        if time.monotonic() - state.last_action < 5:
            raise ValueError("Aguarde 5 segundos entre execuções.")
        state.last_action = time.monotonic()
    try:
        result = Automation(state.config).execute_targets(item["targets"])
    except (ValueError, OSError):
        state.store.save("automation", {"routine": item["routine"], "ok": False, "source": item["source"]})
        raise
    # Save only IDs/status, never tasks or absolute executable paths.
    state.store.save(
        "automation",
        {
            "routine": item["routine"],
            "ok": result["ok"],
            "source": item["source"],
            "steps": [{"target": step["target"], "ok": step["ok"]} for step in result["items"]],
        },
    )
    return {
        "message": "Rotina enviada ao Windows." if result["ok"] else "Rotina concluída com falhas.",
        "source": "system",
        **result,
    }
