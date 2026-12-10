import pytest
from fastapi.testclient import TestClient

from app.config import LocalConfig
from app.main import create_app
from app.services.ollama_client import OllamaClient


@pytest.fixture
def client(tmp_path):
    with TestClient(
        create_app("test", tmp_path, LocalConfig()),
        base_url="http://127.0.0.1:8000",
        headers={"Authorization": "Bearer test", "Origin": "http://127.0.0.1:8000"},
    ) as client:
        yield client


def test_confirmation_required_and_single_use(client, monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", lambda url: opened.append(url) or True)
    proposal = client.post("/api/automations/productivity", json={}).json()
    assert not opened
    key = proposal["confirmation"]["id"]
    assert client.post(f"/api/actions/{key}/confirm", json={"confirmed": False}).status_code == 422
    assert client.post(f"/api/actions/{key}/confirm", json={"confirmed": True}).status_code == 200
    assert client.post(f"/api/actions/{key}/confirm", json={"confirmed": True}).status_code == 404


def test_custom_routines_only_accept_catalog(client):
    body = {"id": "my-routine", "name": "Minha rotina", "description": "Teste", "actions": ["tasks:local"]}
    assert client.put("/api/routines/my-routine", json=body).status_code == 200
    assert any(x["id"] == "my-routine" for x in client.get("/api/automations").json()["items"])
    assert client.put("/api/routines/my-routine", json={**body, "actions": ["cmd:calc"]}).status_code == 400


def test_gesture_disabled_and_strict(client):
    assert client.post("/api/gesture/events", json={"event": "SHOW_SYSTEM_STATUS"}).status_code == 403
    client.app.state.config.gesture_enabled = True
    client.app.state.gesture_token = "g" * 32
    client.headers["Authorization"] = "Bearer " + "g" * 32
    assert client.post("/api/gesture/events", json={"event": "EXECUTE_SHELL"}).status_code == 422
    assert client.post("/api/gesture/events", json={"event": "SHOW_SYSTEM_STATUS"}).status_code in {200, 503}
    assert client.post("/api/gesture/events", json={"event": "SHOW_SYSTEM_STATUS"}).status_code == 429


def test_youtube_reserved_and_no_unmeasured_alert_claim(client, wait_for_monitor):
    assert (
        client.put(
            "/api/routines/youtube", json={"id": "youtube", "name": "X", "actions": ["tasks:local"]}
        ).status_code
        == 400
    )
    wait_for_monitor(client)
    result = client.post("/api/assistant", json={"text": "Quais alertas existem?"}).json()
    assert "Ainda não existe diagnóstico" in result["message"]


def test_conversation_history_and_rules_fallback(client, wait_for_monitor):
    wait_for_monitor(client)
    response = client.post("/api/assistant", json={"text": "Como está meu computador?"}).json()
    assert response["source"] == "system"
    history = client.get("/api/conversation").json()
    assert len(history) == 2
    assert history[-1]["role"] == "nexus"


def test_ollama_local_only_and_no_tool_execution(monkeypatch):
    calls = []

    def transport(path, body):
        calls.append((path, body))
        if path == "/api/show":
            return {"details": {"format": "gguf"}, "model_info": {"general.architecture": "llama"}}
        return {
            "message": {
                "content": "A RAM está elevada conforme as métricas.",
                "tool_calls": [{"function": {"name": "shell", "arguments": {"cmd": "bad"}}}],
            }
        }

    client = OllamaClient("local-model:latest", transport=transport)
    answer = client.explain("Por quê?", {"memory": {"percent": 90}}, [])
    assert answer["source"] == "ollama"
    assert len(calls) == 2
    assert not calls[-1][1].get("tools")
    with pytest.raises(ValueError):
        OllamaClient("something:cloud").explain("question", {}, [])


def test_ollama_remote_metadata_is_rejected():
    calls = []

    def transport(path, body):
        calls.append(path)
        return {"remote_host": "https://ollama.com", "details": {"format": "gguf"}}

    with pytest.raises(ValueError):
        OllamaClient("alias", transport=transport).explain("question", {}, [])
    assert calls == ["/api/show"]
