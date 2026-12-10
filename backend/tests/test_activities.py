import time
from types import SimpleNamespace

import pytest

from app.database.store import Store
from app.services.activity_sessions import ActivitySessions


def make_sample(at, cpu=20):
    return {
        "timestamp": "2026-11-29T12:00:00+00:00",
        "monotonic": at,
        "cpu": {"percent": cpu},
        "memory": {"percent": 40, "total": 1000},
        "disks": [],
        "processes": [],
    }


@pytest.fixture
def sessions(tmp_path):
    monitor = SimpleNamespace(sample=make_sample(time.monotonic()))
    monitor.latest = lambda: monitor.sample
    return ActivitySessions(monitor, Store(tmp_path / "test.sqlite3"))


def test_record_mark_finish_and_persist(sessions):
    active = sessions.start("Build", "sem cache")
    with pytest.raises(ValueError):
        sessions.start("Outro", "")
    for offset in (1, 3, 5):
        sessions.monitor.sample = make_sample(sessions.started + offset)
        sessions.capture()
        sessions.capture()  # never double count the same collector reading
    sessions.marker(active["id"], "compilação iniciada")
    result = sessions.finish(active["id"])
    assert result["report"]["sample_count"] == 3
    assert result["report"]["cpu"]["average"] == 20
    assert len(result["timeline"]) == 3
    assert result["events"][0]["text"] == "compilação iniciada"
    assert sessions.state()["active"] is None
    assert sessions.store.document("active_activity") is None
    assert sessions.state()["history"][0]["id"] == active["id"]
    with pytest.raises(ValueError):
        sessions.finish(active["id"])


def test_short_stale_and_interrupted_sessions(sessions):
    sessions.monitor.sample["monotonic"] -= 20
    with pytest.raises(ValueError):
        sessions.start("Build", "")
    sessions.monitor.sample = make_sample(time.monotonic())
    first = sessions.start("Build", "")
    assert sessions.finish(first["id"])["report"] is None
    active = sessions.start("Build", "")
    sessions.marker(active["id"], "Antes de interromper")
    recovered = ActivitySessions(sessions.monitor, sessions.store)
    record = recovered.state()["history"][0]
    assert record["status"] == "interrupted"
    assert record["report"] is None
    assert record["events"][0]["text"] == "Antes de interromper"
    assert recovered.state()["active"] is None


def test_limits_and_frozen_thresholds(sessions):
    active = sessions.start("Build", "")
    for _ in range(100):
        sessions.marker(active["id"], "evento")
    with pytest.raises(ValueError):
        sessions.marker(active["id"], "excedente")
    sessions.store.save_settings({"cpu": 99})
    assert sessions.state()["active"]["thresholds"]["cpu"] != 99
    sessions.started -= 1801
    sessions.capture()
    assert sessions.state()["active"] is None
    assert sessions.state()["history"][0]["reason"] == "limit"


def test_api_validation_and_auth(tmp_path):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(
        create_app("test", tmp_path),
        base_url="http://127.0.0.1:8000",
        headers={"Origin": "http://127.0.0.1:8000", "Authorization": "Bearer test"},
    ) as client:
        assert client.get("/api/activities", headers={"Authorization": "bad"}).status_code == 401
        assert client.post("/api/activities", json={"name": "  "}).status_code == 422
        assert client.post("/api/activities", json={"name": "a", "shell": "cmd"}).status_code == 422
        assert client.post("/api/activities/missing/finish", json={}).status_code == 409
        assert client.get("/api/activities").json()["active"] is None
