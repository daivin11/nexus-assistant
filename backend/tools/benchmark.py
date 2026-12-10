"""A short repeatable sampler-cost experiment; never includes process names."""

import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.system_monitor import Monitor

monitor = Monitor()
monitor.start()
try:
    time.sleep(20)
    samples = [s for s in monitor.history() if s["nexus"]["cpu_percent"] is not None]
    output = {
        "scope": "Sampler-only Python process, no API/browser; 20-second observation, not a long-term benchmark",
        "samples": len(samples),
        "started": samples[0]["timestamp"],
        "cpu_normalized_average_percent": statistics.mean(s["nexus"]["cpu_percent"] for s in samples),
        "cpu_normalized_peak_percent": max(s["nexus"]["cpu_percent"] for s in samples),
        "rss_peak_bytes": max(s["nexus"]["memory_bytes"] for s in samples),
        "collection_average_ms": statistics.mean(s["nexus"]["collection_ms"] for s in samples),
        "collection_max_ms": max(s["nexus"]["collection_ms"] for s in samples),
    }
    destination = Path(__file__).resolve().parents[2] / "docs" / "performance-sample.json"
    destination.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output))
finally:
    monitor.stop()
