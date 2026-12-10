import time

import pytest
from fastapi.testclient import TestClient

from app.config import LocalConfig
from app.main import create_app
from app.services.actions import Confirmations
from app.services.ollama_client import OllamaClient


def test_expired_confirmation_and_pending_limit():
    confirmations = Confirmations()
    proposal = confirmations.propose("test", ["tasks:local"])
    key = proposal["confirmation"]["id"]
    confirmations.pending[key]["expires"] = 0
    with pytest.raises(KeyError):
        confirmations.take(key)
    for _ in range(5):
        confirmations.propose("test", ["tasks:local"])
    with pytest.raises(ValueError):
        confirmations.propose("test", ["tasks:local"])


def test_ollama_failure_preserves_rules(tmp_path, monkeypatch, wait_for_monitor):
    def unavailable(*args):
        raise OSError("offline")

    monkeypatch.setattr(OllamaClient, "explain", unavailable)
    config = LocalConfig(ollama_enabled=True, ollama_model="local:latest")
    with TestClient(
        create_app("test", tmp_path, config),
        base_url="http://127.0.0.1:8000",
        headers={"Authorization": "Bearer test", "Origin": "http://127.0.0.1:8000"},
    ) as client:
        wait_for_monitor(client)
        result = client.post("/api/assistant", json={"text": "Por que a RAM está ocupada?"}).json()
        assert result["source"] == "system"
        assert "Continuando pelas regras" in result["message"]


def test_conversation_retention_and_optional_file_history(tmp_path):
    config = LocalConfig(roots={"test": str(tmp_path)}, file_history_enabled=True)
    (tmp_path / "test.txt").write_text("fixture")
    with TestClient(
        create_app("test", tmp_path / "db", config),
        base_url="http://127.0.0.1:8000",
        headers={"Authorization": "Bearer test", "Origin": "http://127.0.0.1:8000"},
    ) as client:
        for index in range(45):
            client.app.state.store.add_message("user", str(index))
        assert len(client.get("/api/conversation").json()) == 40
        job = client.post("/api/files/analyze", json={"root": "test", "save_history": True}).json()
        for _ in range(50):
            result = client.get("/api/jobs/" + job["id"]).json()
            if result["status"] != "running":
                break
            time.sleep(0.05)
        assert result["status"] == "completed"
        record = client.get("/api/files/history").json()[0]["result"]
        assert "largest" not in record and "duplicates" not in record
        assert record["file_count"] > 0


def test_gesture_credential_cannot_confirm_or_read_other_api(tmp_path, monkeypatch):
    monkeypatch.setenv("NEXUS_GESTURE_TOKEN", "g" * 32)
    config = LocalConfig(gesture_enabled=True, routines={"development": ["tasks:local"]})
    with TestClient(
        create_app("session", tmp_path, config),
        base_url="http://127.0.0.1:8000",
        headers={"Authorization": "Bearer " + "g" * 32, "Origin": "http://127.0.0.1:8000"},
    ) as client:
        assert client.get("/api/system").status_code == 401
        result = client.post("/api/gesture/events", json={"event": "OPEN_DEVELOPMENT_MODE"}).json()
        assert result["confirmation"]["source"] == "gesture"
        key = result["confirmation"]["id"]
        assert client.post(f"/api/actions/{key}/confirm", json={"confirmed": True}).status_code == 401
        assert not client.app.state.store.history("automation")


def test_ollama_transport_never_follows_redirect(monkeypatch):
    import http.client

    class Response:
        status = 302

        def read(self, limit):
            return b"{}"

    class Connection:
        def __init__(self, host, port, timeout):
            assert (host, port) == ("127.0.0.1", 11434)

        def request(self, *args):
            pass

        def getresponse(self):
            return Response()

        def close(self):
            pass

    monkeypatch.setattr(http.client, "HTTPConnection", Connection)
    with pytest.raises(ValueError):
        OllamaClient("local").explain("question", {}, [])


@pytest.mark.parametrize("response", [[], None, {"details": None}])
def test_ollama_malformed_metadata_rejected(response):
    with pytest.raises(ValueError):
        OllamaClient("local", transport=lambda *args: response).explain("question", {}, [])
