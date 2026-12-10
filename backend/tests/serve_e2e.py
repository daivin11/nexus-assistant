"""Isolated browser-test server. No personal configuration or history is used."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import uvicorn

from app.config import LocalConfig
from app.main import create_app

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="nexus-e2e-") as directory:
        folder = Path(directory)
        files = folder / "files"
        files.mkdir()
        (files / "a.txt").write_text("browser test duplicate", encoding="utf-8")
        (files / "b.txt").write_text("browser test duplicate", encoding="utf-8")
        config = LocalConfig(roots={"test-files": str(files)}, tasks=["Revisar diagnóstico local"])
        app = create_app(os.environ["NEXUS_TEST_TOKEN"], folder / "db", config)
        uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)
