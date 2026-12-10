import time

from fastapi.testclient import TestClient

from app.main import create_app


def test_api_session_origin_and_real_metrics(tmp_path):
    app = create_app("test-session-only", data_dir=tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        assert client.get("/api/system").status_code == 401
        headers = {"Authorization": "Bearer test-session-only"}
        assert (
            client.get("/api/system", headers={**headers, "Origin": "https://evil.example"}).status_code
            == 403
        )
        assert client.get("/api/system", headers={**headers, "Host": "evil.example"}).status_code == 403
        for _ in range(30):
            response = client.get("/api/system", headers=headers)
            if response.status_code == 200:
                break
            time.sleep(0.1)
        assert response.status_code == 200
        assert response.json()["memory"]["total"] > 0
        assert client.get("/api/processes?sort=cpu", headers=headers).json()["items"]
        assert client.get("/api/processes?sort=bad", headers=headers).status_code == 422
