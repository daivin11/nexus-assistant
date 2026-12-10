import threading
import time

from app.services.actions import routines
from app.services.commands import CommandRegistry, RuleInterpreter
from app.services.ollama_client import OllamaClient


def context(state):
    sample = state.monitor.latest()
    if not sample or time.monotonic() - sample["monotonic"] > 10:
        raise ValueError("Métricas atuais indisponíveis. Não é possível avaliar o estado atual.")
    reports = state.store.history("diagnostic")
    return {
        "timestamp": sample["timestamp"],
        "cpu": sample["cpu"],
        "memory": sample["memory"],
        "disks": sample["disks"],
        "process_count": sample["process_count"],
        "top_processes": sorted(sample["processes"], key=lambda p: p["memory_bytes"], reverse=True)[:5],
        "latest_diagnostic": reports[0]["result"] if reports else None,
        "routines": list(routines(state)),
    }


class AssistantService:
    def __init__(self):
        self.lock = threading.Lock()

    def reply(self, state, text):
        if not self.lock.acquire(blocking=False):
            raise ValueError("O assistente já está processando uma pergunta.")
        try:
            history = state.store.conversation()
            command = RuleInterpreter().interpret(text)
            if command:
                result = CommandRegistry(state).execute(command)
                result["source"] = "system"
            else:
                data = context(state)
                lower = text.lower()
                normalized = RuleInterpreter.normalize(text)
                if normalized in {
                    "como esta meu computador",
                    "mostre o status do sistema",
                    "status do sistema",
                }:
                    result = {
                        "message": f"CPU: {data['cpu']['percent']}%. RAM: {data['memory']['percent']}%. {data['process_count']} processos ativos. Amostra: {data['timestamp']}.",
                        "source": "system",
                    }
                elif "alerta" in lower or "diagnóstico" in lower or "diagnostico" in lower:
                    report = data["latest_diagnostic"]
                    result = {
                        "message": "\n".join(a["title"] + ": " + a["detail"] for a in report["alerts"])
                        if report and report["alerts"]
                        else (
                            "Ainda não existe diagnóstico. Execute uma análise para coletar evidências."
                            if report is None
                            else "Nenhum alerta no último diagnóstico disponível. Execute uma nova análise para observar outra janela."
                        ),
                        "source": "system",
                    }
                elif "rotina" in lower or "automaç" in lower:
                    result = {
                        "message": "Rotinas cadastradas: "
                        + ", ".join(data["routines"])
                        + ". Abra o Automation Center para revisar e solicitar a execução.",
                        "source": "system",
                    }
                elif state.config.ollama_enabled:
                    try:
                        result = OllamaClient(state.config.ollama_model).explain(text, data, history)
                    except (ValueError, OSError, TimeoutError):
                        result = self.fallback(data, unavailable=True)
                elif any(word in lower for word in ["memória", "memoria", "recursos", "desempenho"]):
                    result = self.fallback(data)
                else:
                    result = {
                        "message": "Não reconheci esse comando. Use “Analise meu computador”, “Processos por memória”, “Como está meu computador?” ou “Modo desenvolvimento”. O NEXUS não executa comandos de shell.",
                        "source": "system",
                    }
            state.store.add_message("user", text, "user")
            state.store.add_message("nexus", result["message"], result.get("source", "system"))
            return result
        finally:
            self.lock.release()

    @staticmethod
    def fallback(data, unavailable=False):
        return {
            "source": "system",
            "processes": data["top_processes"],
            "message": (
                "Ollama indisponível ou modelo não local. Continuando pelas regras. " if unavailable else ""
            )
            + f"RAM em {data['memory']['percent']}%, CPU em {data['cpu']['percent']}%. Os processos abaixo são os maiores consumidores de memória desta amostra. Uma amostra não estabelece a causa: execute um diagnóstico durante a atividade que deseja investigar.",
        }
