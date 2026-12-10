import threading
import time
import uuid
from copy import deepcopy
from datetime import UTC, datetime

from app.config import Thresholds
from app.services.diagnostic_engine import build_report


class ActivitySessions:
    """One bounded recording, fed by the existing collector, independent of browser polling."""

    def __init__(self, monitor, store):
        self.monitor, self.store = monitor, store
        self.lock = threading.RLock()
        self.stop_event = threading.Event()
        self.active = None
        self.samples = []
        self.error = None
        abandoned = store.document("active_activity")
        if abandoned:
            abandoned.update(
                status="interrupted",
                finished=datetime.now(UTC).isoformat(),
                report=None,
                timeline=[],
                warning="Aplicação interrompida. Amostras em memória não foram recuperadas.",
            )
            self._persist_finished(abandoned)
        self.thread = threading.Thread(target=self._run, name="nexus-activities", daemon=True)

    def _persist_finished(self, value):
        history = self.store.document("activity_history", [])
        self.store.save_documents({"activity_history": [value, *history][:30], "active_activity": None})

    def start(self, name, context):
        with self.lock:
            if self.active:
                raise ValueError("Já existe uma sessão em andamento.")
            now = time.monotonic()
            baseline = self.monitor.latest()
            if not baseline or now - baseline["monotonic"] > 10 or baseline["cpu"]["percent"] is None:
                raise ValueError("Aguarde uma coleta válida antes de iniciar.")
            self.active = {
                "id": uuid.uuid4().hex,
                "name": name.strip(),
                "context": context.strip(),
                "status": "recording",
                "started": datetime.now(UTC).isoformat(),
                "baseline": {"cpu": baseline["cpu"]["percent"], "memory": baseline["memory"]["percent"]},
                "events": [],
                "thresholds": Thresholds.model_validate(self.store.settings()).model_dump(),
            }
            try:
                self.store.save_document("active_activity", self.active)
            except Exception:
                self.active = None
                raise
            self.started = now
            self.samples = []
            self.error = None
            return self._view()

    def capture(self):
        with self.lock:
            if not self.active:
                return
            sample = self.monitor.latest()
            if (
                sample
                and sample["monotonic"] >= self.started
                and (not self.samples or sample["monotonic"] > self.samples[-1]["monotonic"])
                and sample["monotonic"] <= self.started + 1800
            ):
                # Session reports concern system-wide resource usage, not process attribution.
                self.samples.append(
                    {k: deepcopy(sample[k]) for k in ("timestamp", "monotonic", "cpu", "memory", "disks")}
                    | {"processes": []}
                )
            if time.monotonic() - self.started >= 1800:
                self.finish(self.active["id"], "limit")

    def _view(self):
        return deepcopy(self.active) | {
            "elapsed_seconds": round(time.monotonic() - self.started, 1),
            "sample_count": len(self.samples),
            "timeline": self._timeline(),
        }

    def _timeline(self):
        return [
            {
                "timestamp": s["timestamp"],
                "seconds": round(s["monotonic"] - self.started, 1),
                "cpu": s["cpu"]["percent"],
                "memory": s["memory"]["percent"],
            }
            for s in self.samples
        ]

    def state(self):
        with self.lock:
            latest = self.monitor.latest()
            return {
                "ready": bool(
                    latest
                    and latest["cpu"]["percent"] is not None
                    and time.monotonic() - latest["monotonic"] <= 10
                ),
                "active": self._view() if self.active else None,
                "history": self.store.document("activity_history", []),
                "error": self.error,
            }

    def marker(self, key, text):
        with self.lock:
            self._check(key)
            if len(self.active["events"]) >= 100:
                raise ValueError("Limite de 100 marcadores por sessão.")
            event = {"text": text.strip(), "seconds": round(time.monotonic() - self.started, 1)}
            updated = deepcopy(self.active)
            updated["events"].append(event)
            self.store.save_document("active_activity", updated)
            self.active = updated
            return event

    def _check(self, key):
        if not self.active or self.active["id"] != key:
            raise ValueError("Esta sessão não está em andamento.")

    def finish(self, key, reason="manual"):
        with self.lock:
            self._check(key)
            result = self._view()
            try:
                report = build_report(self.samples, Thresholds.model_validate(self.active["thresholds"]))
            except ValueError:
                report = None
            result.update(
                status="interrupted" if reason == "shutdown" else "completed",
                finished=datetime.now(UTC).isoformat(),
                reason=reason,
                report=report,
                warning="Medições do computador inteiro. Marcadores não comprovam causalidade. "
                "Base inicial é uma única amostra anterior ao início. Picos entre coletas podem não aparecer.",
            )
            self._persist_finished(result)
            self.active, self.samples, self.error = None, [], None
            return result

    def _run(self):
        while not self.stop_event.wait(0.5):
            try:
                self.capture()
            except Exception:
                self.error = (
                    "Não foi possível atualizar a sessão. Verifique o espaço livre e encerre novamente."
                )

    def close(self):
        self.stop_event.set()
        self.thread.join(timeout=5)
        with self.lock:
            if self.active:
                self.finish(self.active["id"], "shutdown")
