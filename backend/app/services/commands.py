import re
import time
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel, ConfigDict

from app.api.diagnostics import start_diagnostic


class Interpreter(Protocol):
    """Future models may suggest an ID; the same validated registry executes it."""

    def interpret(self, text: str) -> str | None: ...


class RuleInterpreter:
    aliases = {
        "open_youtube": ["abra o youtube", "abrir youtube"],
        "processes_memory": ["mostre os processos que mais usam memoria", "processos por memoria"],
        "processes_cpu": ["mostre os processos que mais usam cpu", "processos por cpu"],
        "diagnose": ["analise meu computador", "analisar meu computador", "diagnostico"],
        "development": ["abra meu ambiente de desenvolvimento", "modo desenvolvimento"],
        "study": ["modo estudos", "abra meu ambiente de estudos"],
        "productivity": ["modo produtividade"],
        "work": ["modo trabalho"],
    }

    @staticmethod
    def normalize(text):
        normalized = "".join(
            c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn"
        )
        normalized = re.sub(r"\s+", " ", normalized).strip().rstrip(".!?")
        return normalized

    def interpret(self, text):
        normalized = self.normalize(text)
        return next((key for key, aliases in self.aliases.items() if normalized in aliases), None)


class NoParameters(BaseModel):
    model_config = ConfigDict(extra="forbid")


@dataclass(frozen=True)
class Command:
    id: str
    description: str
    parameters: type[BaseModel]
    execute: Callable


class CommandRegistry:
    def __init__(self, state):
        self.state = state
        self.commands = {
            "diagnose": Command("diagnose", "Analisar meu computador", NoParameters, self.diagnose),
            "processes_memory": Command(
                "processes_memory",
                "Processos por memória",
                NoParameters,
                lambda: self.processes("memory_bytes"),
            ),
            "processes_cpu": Command(
                "processes_cpu", "Processos por CPU", NoParameters, lambda: self.processes("cpu_percent")
            ),
            "open_youtube": Command(
                "open_youtube", "Abrir YouTube", NoParameters, lambda: self.automate("youtube")
            ),
        }
        for key, description in [
            ("development", "Modo desenvolvimento"),
            ("study", "Modo estudos"),
            ("productivity", "Modo produtividade"),
            ("work", "Modo trabalho"),
        ]:
            self.commands[key] = Command(key, description, NoParameters, lambda key=key: self.automate(key))

    def execute(self, key, parameters=None):
        if key not in self.commands:
            raise ValueError("Comando não autorizado.")
        command = self.commands[key]
        command.parameters.model_validate(parameters or {})
        return command.execute()

    def diagnose(self):
        job = start_diagnostic(self.state)
        return {"message": "Iniciando diagnóstico do sistema. Acompanhe a coleta abaixo.", "job": job}

    def processes(self, key):
        sample = self.state.monitor.latest()
        if not sample or time.monotonic() - sample["monotonic"] > 10:
            raise ValueError("Aguardando medições.")
        items = sorted(sample["processes"], key=lambda p: p[key] or 0, reverse=True)[:5]
        return {"message": "Processos com maior utilização nas medições disponíveis.", "processes": items}

    def automate(self, key):
        from app.services.actions import propose_routine

        return propose_routine(self.state, key)
