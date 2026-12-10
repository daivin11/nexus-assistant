"""Create an isolated demo folder/config only when no local config exists."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
config = ROOT / "config.local.json"
if config.exists():
    print("Configuracao existente preservada. Consulte config.example.json para adicionar pastas e tarefas.")
    raise SystemExit(0)
folder = ROOT / "data" / "demo-files"
folder.mkdir(parents=True, exist_ok=True)
for name, content in {
    "leia-me.txt": "Arquivos de demonstracao NEXUS. Nao sao dados pessoais.\n",
    "exemplo-a.txt": "Duplicado intencional para demonstracao.\n",
    "exemplo-b.txt": "Duplicado intencional para demonstracao.\n",
}.items():
    path = folder / name
    if not path.exists():
        path.write_text(content, encoding="utf-8")
values = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8-sig"))
values["roots"] = {"demo": str(folder)}
values["routines"] = {
    "productivity": ["tasks:local"],
    "work": ["tasks:local"],
    "development": ["folder:demo", "tasks:local"],
    "study": ["tasks:local"],
}
values["tasks"] = [
    "Iniciar uma sessao de atividade",
    "Marcar o inicio da tarefa",
    "Encerrar e comparar duas execucoes",
]
values["file_history_enabled"] = True
with config.open("x", encoding="utf-8") as output:
    json.dump(values, output, ensure_ascii=False, indent=2)
print("Configuracao local criada com a pasta demo e tarefas. Reinicie o NEXUS se estiver aberto.")
