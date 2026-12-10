from app.config import Thresholds
from app.services.diagnostic_engine import build_report


def sample(t, cpu=95, memory=90):
    return {
        "timestamp": f"t{t}",
        "monotonic": t,
        "cpu": {"percent": cpu},
        "memory": {"percent": memory, "total": 1000},
        "disks": [{"mount": "C:", "percent": 95}],
        "processes": [{"pid": 123, "name": "work.exe", "cpu_percent": 40, "memory_bytes": 300}],
    }


def test_sustained_cpu_and_real_statistics():
    report = build_report([sample(t) for t in range(0, 12, 2)], Thresholds())
    assert report["duration_seconds"] == 10
    assert report["cpu"]["average"] == 95
    assert report["cpu"]["maximum"] == 95
    assert {"cpu", "memory", "disk", "process"} <= {a["code"] for a in report["alerts"]}
    assert report["top_processes"][0]["name"] == "work.exe"
    assert report["limitations"]


def test_spikes_are_not_sustained_cpu_and_warmup_ignored():
    samples = [sample(0, None), sample(2, 95, 20), sample(4, 20, 20), sample(6, 95, 20)]
    report = build_report(samples, Thresholds())
    assert "cpu" not in {a["code"] for a in report["alerts"]}
    assert report["cpu"]["average"] == 70
