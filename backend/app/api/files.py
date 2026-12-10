import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.services.file_analyzer import FileAnalyzer
from app.utils.paths import pinned_path

router = APIRouter(prefix="/api/files")


class ScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    root: str = Field(min_length=1, max_length=80)
    save_history: bool = False


class LocationRequest(ScanRequest):
    relative: str = Field(min_length=1, max_length=2000)


@router.post("/analyze")
def analyze(body: ScanRequest, request: Request):
    analyzer = FileAnalyzer(request.app.state.config.roots)
    try:
        analyzer.location(body.root, "")
        state = request.app.state
        if body.save_history and not state.config.file_history_enabled:
            raise ValueError("Histórico de arquivos desativado na configuração local.")

        def run():
            result = analyzer.analyze(body.root)
            if body.save_history:
                # Deliberately omit paths and duplicate filenames from persistence.
                state.store.save(
                    "files",
                    {
                        key: result[key]
                        for key in [
                            "root",
                            "file_count",
                            "total_bytes",
                            "extensions",
                            "duplicate_groups",
                            "partial",
                            "duration_seconds",
                        ]
                    },
                )
            return result

        return state.jobs.submit("files", run)
    except (ValueError, OSError):
        raise HTTPException(400, "Raiz indisponível, não autorizada ou operação já em andamento.") from None


@router.post("/location")
def location(body: LocationRequest, request: Request):
    try:
        with pinned_path(request.app.state.config.roots, body.root, body.relative) as (path, _):
            root = Path(request.app.state.config.roots[body.root]).resolve(strict=True)
            if not path.is_file() or not path.parent.is_relative_to(root):
                raise ValueError("Selecione um arquivo dentro da raiz.")
            # Open only the containing directory, never launch the selected file.
            os.startfile(str(path.parent))
        return {"message": "Localização enviada ao Explorador do Windows."}
    except (ValueError, OSError):
        raise HTTPException(400, "Localização indisponível ou não autorizada.") from None


@router.get("/history")
def file_history(request: Request):
    return request.app.state.store.history("files")
