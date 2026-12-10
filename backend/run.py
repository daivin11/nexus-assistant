"""Start one local worker. Never print or persist the session credential."""

import argparse
import os
import sys
import threading
import time
import webbrowser

import uvicorn

from app.main import create_app

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dev", action="store_true", help="Open Vite at 127.0.0.1:5173")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--managed", action="store_true", help="Internal desktop lifecycle: stop on stdin EOF/line"
    )
    args = parser.parse_args()
    managed_token = os.environ.pop("NEXUS_DESKTOP_TOKEN", None) if args.managed else None
    if args.managed and (not managed_token or len(managed_token) < 32):
        parser.error("Managed mode requires a private session credential from its parent.")
    app = create_app(token=managed_token)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000, access_log=False))
    if not args.no_browser:
        port = 5173 if args.dev else 8000

        def open_when_ready():
            for _ in range(100):
                if server.started:
                    webbrowser.open(f"http://127.0.0.1:{port}/#token={app.state.token}")
                    return
                time.sleep(0.1)

        threading.Thread(target=open_when_ready, daemon=True).start()
    if args.managed:

        def watch_parent():
            sys.stdin.readline()
            server.should_exit = True

        threading.Thread(target=watch_parent, daemon=True).start()
    server.run()
