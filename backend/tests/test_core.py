import time

from app.services.system_monitor import Monitor


def test_real_metrics_and_process_baseline():
    monitor = Monitor()
    first = monitor.collect()
    assert first["cpu"]["percent"] is None
    assert first["memory"]["total"] > 0
    assert first["process_count"] > 0
    time.sleep(0.15)
    second = monitor.collect()
    assert 0 <= second["cpu"]["percent"] <= 100
    assert second["cpu"]["logical"] >= 1
    assert any(p["cpu_percent"] is not None for p in second["processes"])
    assert all(p["cpu_percent"] is None or 0 <= p["cpu_percent"] <= 100 for p in second["processes"])
    assert len(monitor.history()) == 2
