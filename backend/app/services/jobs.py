import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy


class Jobs:
    """Bounded operations: one active job per kind, two workers in total."""

    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="nexus-job")
        self.lock = threading.Lock()
        self.items = {}
        self.last = {}
        self.stop = threading.Event()

    def submit(self, kind, function):
        with self.lock:
            if any(j["kind"] == kind and j["status"] == "running" for j in self.items.values()):
                raise ValueError("Uma operação deste tipo já está em andamento.")
            if time.monotonic() - self.last.get(kind, 0) < 5:
                raise ValueError("Aguarde alguns segundos antes de repetir.")
            self.last[kind] = time.monotonic()
            key = uuid.uuid4().hex
            while len(self.items) >= 20:
                old = next(k for k, v in self.items.items() if v["status"] != "running")
                del self.items[old]
            self.items[key] = {"id": key, "kind": kind, "status": "running", "result": None, "error": None}

        def run():
            try:
                result = function()
                with self.lock:
                    self.items[key].update(status="completed", result=result)
            except Exception:
                with self.lock:
                    self.items[key].update(
                        status="failed",
                        error="A operação não pôde ser concluída. Verifique permissões, configuração e disponibilidade das medições.",
                    )

        self.pool.submit(run)
        return {"id": key, "kind": kind, "status": "running"}

    def get(self, key):
        with self.lock:
            return deepcopy(self.items.get(key))

    def close(self):
        self.stop.set()
        self.pool.shutdown(wait=True, cancel_futures=True)
