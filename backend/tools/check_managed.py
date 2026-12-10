"""Verify launcher startup and graceful parent-controlled shutdown; no token output."""

import http.client
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[2]
probe = socket.socket()
if probe.connect_ex(("127.0.0.1", 8000)) == 0:
    raise SystemExit("Pare o backend e o E2E antes deste teste de lifecycle.")
probe.close()
token = secrets.token_urlsafe(32)
process = subprocess.Popen(
    [sys.executable, str(root / "backend/run.py"), "--managed", "--no-browser"],
    stdin=subprocess.PIPE,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    env={**os.environ, "NEXUS_DESKTOP_TOKEN": token},
    cwd=root,
)
try:
    ready = False
    for _ in range(50):
        connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=0.5)
        try:
            connection.request("GET", "/api/system", headers={"Authorization": "Bearer " + token})
            response = connection.getresponse()
            ready = response.status == 200
            response.read()
        except OSError:
            pass
        finally:
            connection.close()
        if ready:
            break
        time.sleep(0.1)
    assert ready, "Backend managed não ficou disponível"
    process.stdin.write(b"stop\n")
    process.stdin.flush()
    assert process.wait(timeout=10) == 0
    print("Managed lifecycle PASS: authenticated startup and graceful exit.")
finally:
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)
