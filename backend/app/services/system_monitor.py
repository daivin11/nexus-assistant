"""One sampler per application, independent from request frequency."""

import os
import platform
import threading
import time
from collections import deque
from copy import deepcopy
from datetime import UTC, datetime

import psutil


class Monitor:
    def __init__(self, interval: float = 2):
        self.interval = interval
        self._samples = deque(maxlen=150)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self._previous = {}
        self._primed = False
        self.error = False
        self.system_info = {
            "os": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "architecture": platform.machine(),
        }

    def collect(self):
        now = time.monotonic()
        cpu = psutil.cpu_percent(interval=None)
        memory = psutil.virtual_memory()
        logical = psutil.cpu_count() or 1
        processes, previous = [], {}
        pids = psutil.pids()
        for pid in pids:
            if pid == 0:  # Windows idle process is not application workload.
                continue
            try:
                process = psutil.Process(pid)
                with process.oneshot():
                    key = (pid, process.create_time())
                    times = process.cpu_times()
                    total = times.user + times.system
                    before = self._previous.get(key)
                    percent = None
                    if before and now > before[1]:
                        percent = round(
                            min(100, max(0, (total - before[0]) / (now - before[1]) / logical * 100)), 2
                        )
                    previous[key] = (total, now)
                    processes.append(
                        {
                            "pid": pid,
                            "name": process.name(),
                            "cpu_percent": percent,
                            "memory_bytes": process.memory_info().rss,
                        }
                    )
            except (psutil.Error, OSError):
                continue
        self._previous = previous
        disks = []
        for partition in psutil.disk_partitions(all=False):
            if "cdrom" in partition.opts or not partition.fstype:
                continue
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disks.append(
                    {
                        "mount": partition.mountpoint,
                        "total": usage.total,
                        "used": usage.used,
                        "free": usage.free,
                        "percent": usage.percent,
                    }
                )
            except OSError:
                continue
        sample = {
            "timestamp": datetime.now(UTC).isoformat(),
            "monotonic": now,
            "cpu": {
                "percent": cpu if self._primed else None,
                "physical": psutil.cpu_count(logical=False),
                "logical": logical,
            },
            "memory": {
                "total": memory.total,
                "used": memory.total - memory.available,
                "available": memory.available,
                "percent": memory.percent,
            },
            "disks": disks,
            "processes": processes,
            "process_count": len(pids),
            "uptime_seconds": max(0, time.time() - psutil.boot_time()),
        }
        sample["system_info"] = self.system_info
        own = next((p for p in processes if p["pid"] == os.getpid()), None)
        sample["nexus"] = {
            "cpu_percent": own["cpu_percent"] if own else None,
            "memory_bytes": own["memory_bytes"] if own else None,
            "collection_ms": round((time.monotonic() - now) * 1000, 2),
        }
        self._primed = True
        with self._lock:
            self._samples.append(sample)
        return deepcopy(sample)

    def history(self):
        with self._lock:
            return deepcopy(list(self._samples))

    def chart_history(self):
        with self._lock:
            return [
                {"timestamp": s["timestamp"], "cpu": s["cpu"]["percent"], "memory": s["memory"]["percent"]}
                for s in self._samples
            ]

    def latest(self):
        with self._lock:
            return deepcopy(self._samples[-1]) if self._samples else None

    def _run(self):
        while not self._stop.is_set():
            start = time.monotonic()
            try:
                self.collect()
                self.error = False
            except (OSError, psutil.Error):
                self.error = True
            self._stop.wait(max(0.1, self.interval - (time.monotonic() - start)))

    def start(self):
        self._thread = threading.Thread(target=self._run, name="nexus-monitor", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
