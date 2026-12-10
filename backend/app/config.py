import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[2]
ORIGINS = {"http://127.0.0.1:5173", "http://127.0.0.1:8000"}


class Thresholds(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cpu: float = Field(default=85, ge=10, le=100)
    memory: float = Field(default=85, ge=10, le=100)
    disk_free: float = Field(default=15, ge=1, le=50)
    sustained_seconds: int = Field(default=6, ge=2, le=60)


class LocalConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ollama_enabled: bool = False
    ollama_model: str = Field(default="", max_length=100, pattern=r"^[a-zA-Z0-9_.:/-]*$")
    gesture_enabled: bool = False
    file_history_enabled: bool = False
    roots: dict[str, str] = Field(default_factory=dict, max_length=20)
    applications: dict[str, str] = Field(default_factory=dict, max_length=20)
    websites: dict[str, str] = Field(
        default_factory=lambda: {
            "youtube": "https://www.youtube.com",
            "github": "https://github.com",
            "python_docs": "https://docs.python.org/3/",
            "mdn": "https://developer.mozilla.org/pt-BR/",
        }
    )
    routines: dict[str, list[str]] = Field(
        default_factory=lambda: {
            "development": ["app:vscode", "site:github", "site:python_docs", "folder:projects"],
            "study": ["site:mdn", "folder:studies", "tasks:local"],
            "productivity": ["tasks:local"],
            "work": ["tasks:local"],
        }
    )
    tasks: list[str] = Field(default_factory=list, max_length=100)


def load_config():
    path = ROOT / "config.local.json"
    return (
        LocalConfig.model_validate(json.loads(path.read_text(encoding="utf-8-sig")))
        if path.exists()
        else LocalConfig()
    )
