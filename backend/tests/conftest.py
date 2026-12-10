import time

import pytest


@pytest.fixture
def wait_for_monitor():
    def wait(client):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            response = client.get("/api/system")
            if response.status_code == 200 and not response.json()["stale"]:
                return
            time.sleep(0.05)
        pytest.fail("O monitor não disponibilizou uma amostra atual em 10 segundos.")

    return wait
