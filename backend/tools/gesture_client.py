"""Local bridge example. Credentials come only from the environment."""

import argparse
import http.client
import json
import os

parser = argparse.ArgumentParser()
parser.add_argument(
    "event", choices=["SHOW_SYSTEM_STATUS", "START_DIAGNOSTIC", "OPEN_DEVELOPMENT_MODE", "OPEN_STUDY_MODE"]
)
args = parser.parse_args()
token = os.environ.get("NEXUS_GESTURE_TOKEN", "")
if len(token) < 32:
    parser.error("Configure NEXUS_GESTURE_TOKEN com a mesma credencial dedicada do backend.")
connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=10)
try:
    connection.request(
        "POST",
        "/api/gesture/events",
        json.dumps({"event": args.event}),
        {
            "Authorization": "Bearer " + token,
            "Origin": "http://127.0.0.1:8000",
            "Content-Type": "application/json",
        },
    )
    response = connection.getresponse()
    result = json.loads(response.read(65536))
    if "confirmation" in result:
        result = {"message": result["message"]}
    print(json.dumps({"status": response.status, "result": result}, ensure_ascii=False, indent=2))
finally:
    connection.close()
