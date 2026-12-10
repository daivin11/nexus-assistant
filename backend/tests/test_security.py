import os
import time

import pytest
from fastapi.testclient import TestClient

from app.config import LocalConfig
from app.main import create_app
from app.services.commands import CommandRegistry
from app.services.file_analyzer import FileAnalyzer


@pytest.fixture
def client(tmp_path):
    app = create_app(
        "test-only", data_dir=tmp_path / "db", config=LocalConfig(roots={"sandbox": str(tmp_path)})
    )
    with TestClient(
        app,
        base_url="http://127.0.0.1:8000",
        headers={"Authorization": "Bearer test-only", "Origin": "http://127.0.0.1:8000"},
    ) as client:
        yield client


def test_state_changes_require_origin_and_token(client):
    settings = {"cpu": 80, "memory": 80, "disk_free": 10, "sustained_seconds": 6}
    assert client.put("/api/settings", json=settings).status_code == 200
    assert client.get("/api/settings").json()["thresholds"]["cpu"] == 80
    assert (
        client.put("/api/settings", json=settings, headers={"Origin": "https://evil.test"}).status_code == 403
    )
    assert client.put("/api/settings", json=settings, headers={"Origin": ""}).status_code == 403
    assert (
        client.put("/api/settings", json=settings, headers={"Authorization": "Bearer bad"}).status_code == 401
    )
    assert client.put("/api/settings", json={**settings, "cpu": 999}).status_code == 422
    assert client.put("/api/settings", json={**settings, "roots": ["C:/"]}).status_code == 422


def test_request_size_limit_and_invalid_length(client):
    assert client.post("/api/assistant", content="x" * 20000).status_code == 413
    assert (
        client.post("/api/assistant", content="{}", headers={"Content-Length": "broken"}).status_code == 400
    )


def test_registry_rejects_extra_parameters(client):
    with pytest.raises(ValueError):
        CommandRegistry(client.app.state).execute("open_youtube", {"url": "https://evil.test"})


def test_jobs_and_history_end_to_end(client):
    assert client.post("/api/diagnostics", json={"duration": 100}).status_code == 422
    job = client.post("/api/diagnostics", json={"duration": 6}).json()
    assert client.post("/api/diagnostics", json={"duration": 6}).status_code == 429
    for _ in range(100):
        result = client.get("/api/jobs/" + job["id"]).json()
        if result["status"] != "running":
            break
        time.sleep(0.1)
    assert result["status"] == "completed", result
    assert result["result"]["sample_count"] >= 2
    assert client.get("/api/diagnostics").json()[0]["result"]["cpu"]["maximum"] >= 0
    assert client.post("/api/assistant", json={"text": "Processos por memória"}).json()["processes"]
    assert "não executa" in client.post("/api/assistant", json={"text": "cmd.exe"}).json()["message"]
    assert client.get("/api/jobs/unknown").status_code == 404


def test_no_file_access_outside_root(client):
    assert client.post("/api/files/analyze", json={"root": "unknown"}).status_code == 400
    assert (
        client.post("/api/files/location", json={"root": "sandbox", "relative": "../secret"}).status_code
        == 400
    )


def test_location_cannot_open_parent_of_root(client, monkeypatch):
    opened = []
    monkeypatch.setattr(os, "startfile", lambda path: opened.append(path))
    assert client.post("/api/files/location", json={"root": "sandbox", "relative": "."}).status_code == 400
    assert not opened


def test_junction_is_rejected(tmp_path):
    if os.name != "nt":
        pytest.skip("Windows junction test")
    import _winapi

    root, outside = tmp_path / "root", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    (outside / "private.txt").write_text("do not read")
    _winapi.CreateJunction(str(outside), str(root / "link"))
    analyzer = FileAnalyzer({"test": str(root)})
    with pytest.raises(ValueError):
        analyzer.location("test", "link/private.txt")
    result = analyzer.analyze("test")
    assert result["file_count"] == 0
    assert result["skipped"] == 1


def test_hash_budget_is_reported(tmp_path):
    (tmp_path / "a").write_bytes(b"x" * 10)
    (tmp_path / "b").write_bytes(b"x" * 10)
    result = FileAnalyzer({"test": str(tmp_path)}, hash_budget=5).analyze("test")
    assert result["partial"] and result["unhashed"] == 2
    assert not result["duplicates"]
