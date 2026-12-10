import os
import subprocess
import webbrowser
from pathlib import Path
from urllib.parse import urlsplit

from app.utils.paths import authorized_path, is_link, pinned_path


def open_target(kind, value):
    if kind == "site":
        if not webbrowser.open(value):
            raise OSError("Não foi possível abrir o navegador.")
    elif kind == "app":
        subprocess.Popen([value], shell=False, close_fds=True)
    elif kind == "folder":
        if os.name != "nt":
            raise OSError("Esta ação requer Windows.")
        os.startfile(value)


class Automation:
    def __init__(self, config, opener=open_target):
        self.config = config
        self.opener = opener

    def validate(self, target):
        kind, _, key = target.partition(":")
        if kind == "site" and key in self.config.websites:
            value = self.config.websites[key]
            parsed = urlsplit(value)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("Apenas destinos HTTPS cadastrados são permitidos.")
        elif kind == "app" and key in self.config.applications:
            path = Path(self.config.applications[key])
            if (
                not path.is_absolute()
                or str(path).startswith("\\\\")
                or path.suffix.lower() != ".exe"
                or not path.is_file()
            ):
                raise ValueError("Aplicativo deve ser um .exe local existente.")
            if any(is_link(p) for p in [*path.parents, path]):
                raise ValueError("Executável redirecionado não permitido.")
            value = os.path.abspath(path)
        elif kind == "folder" and key in self.config.roots:
            _, path = authorized_path(self.config.roots, key)
            if not path.is_dir():
                raise ValueError("Pasta indisponível.")
            value = str(path)
        elif kind == "tasks" and key == "local":
            value = "\n".join(self.config.tasks) or "Nenhuma tarefa cadastrada."
        else:
            raise ValueError(f"Destino {target} não configurado. Edite config.local.json e reinicie.")
        return kind, key, value

    def describe(self):
        result = []
        for key, targets in self.config.routines.items():
            problems = []
            for target in targets:
                try:
                    self.validate(target)
                except (ValueError, OSError):
                    problems.append(f"{target}: não configurado ou indisponível")
            result.append({"id": key, "targets": targets, "available": not problems, "problems": problems})
        return result

    def execute_targets(self, targets):
        if len(targets) > 10:
            raise ValueError("Máximo de 10 destinos por rotina.")
        actions = [self.validate(target) for target in targets]
        results = []
        for kind, key, value in actions:
            try:
                if kind == "folder":
                    with pinned_path(self.config.roots, key) as (path, _):
                        self.opener(kind, str(path))
                elif kind == "app":
                    executable = Path(value)
                    with pinned_path({"app": str(executable.parent)}, "app", executable.name) as (path, _):
                        self.opener(kind, str(path))
                elif kind != "tasks":
                    self.opener(kind, value)
                results.append(
                    {
                        "target": f"{kind}:{key}",
                        "ok": True,
                        "message": value
                        if kind == "tasks"
                        else "Solicitação de abertura enviada ao Windows.",
                    }
                )
            except (OSError, ValueError):
                results.append(
                    {
                        "target": f"{kind}:{key}",
                        "ok": False,
                        "message": "Não foi possível abrir este destino.",
                    }
                )
        return {"items": results, "ok": all(r["ok"] for r in results)}

    def run(self, key):
        if key not in self.config.routines:
            raise ValueError("Rotina não autorizada.")
        return self.execute_targets(self.config.routines[key])
