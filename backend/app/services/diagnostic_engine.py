from collections import defaultdict
from statistics import mean

from app.config import Thresholds


def build_report(samples: list[dict], thresholds: Thresholds):
    valid = [s for s in samples if s["cpu"]["percent"] is not None]
    if len(valid) < 2:
        raise ValueError("Amostras insuficientes. Aguarde o monitor e tente novamente.")
    alerts = []
    start = None
    longest = 0
    previous = None
    for sample in valid:
        at = sample["monotonic"]
        if sample["cpu"]["percent"] >= thresholds.cpu:
            if start is None or (previous is not None and at - previous > 3.5):
                start = at
            longest = max(longest, at - start)
        else:
            start = None
        previous = at
    cpu = [s["cpu"]["percent"] for s in valid]
    memory = [s["memory"]["percent"] for s in valid]
    if longest >= thresholds.sustained_seconds:
        alerts.append(
            {
                "code": "cpu",
                "evidence": {
                    "metric": "cpu_percent",
                    "threshold": thresholds.cpu,
                    "sustained_seconds": longest,
                },
                "title": "Uso elevado de CPU sustentado",
                "detail": f"CPU acima de {thresholds.cpu}% por pelo menos {longest:.1f}s entre amostras. Compare os processos e repita a análise após concluir a tarefa atual.",
            }
        )
    if max(memory) >= thresholds.memory:
        alerts.append(
            {
                "code": "memory",
                "evidence": {
                    "metric": "memory_percent",
                    "observed": max(memory),
                    "threshold": thresholds.memory,
                },
                "title": "Utilização elevada de memória RAM",
                "detail": f"Pico de {max(memory):.1f}%. Avalie os aplicativos abertos e a necessidade da carga atual antes de encerrá-los.",
            }
        )
    for disk in valid[-1]["disks"]:
        if 100 - disk["percent"] < thresholds.disk_free:
            alerts.append(
                {
                    "code": "disk",
                    "evidence": {
                        "metric": "disk_free_percent",
                        "observed": round(100 - disk["percent"], 1),
                        "threshold": thresholds.disk_free,
                    },
                    "title": f"Pouco espaço em {disk['mount']}",
                    "detail": f"{100 - disk['percent']:.1f}% livre. Analise pastas autorizadas e revise arquivos manualmente.",
                }
            )
    grouped = defaultdict(list)
    for s in valid:
        for p in s["processes"]:
            grouped[(p["pid"], p["name"])].append(p)
    processes = []
    for (pid, name), readings in grouped.items():
        cpu_values = [p["cpu_percent"] for p in readings if p["cpu_percent"] is not None]
        processes.append(
            {
                "pid": pid,
                "name": name,
                "cpu_average": round(mean(cpu_values), 2) if cpu_values else None,
                "memory_maximum": max(p["memory_bytes"] for p in readings),
                "samples": len(readings),
            }
        )
    top_cpu = sorted(processes, key=lambda p: p["cpu_average"] or 0, reverse=True)[:5]
    top_memory = sorted(processes, key=lambda p: p["memory_maximum"], reverse=True)[:5]
    if any(
        (p["cpu_average"] or 0) >= 25 or p["memory_maximum"] >= valid[-1]["memory"]["total"] * 0.2
        for p in processes
    ):
        alerts.append(
            {
                "code": "process",
                "evidence": {
                    "metric": "process_cpu_or_ram",
                    "cpu_threshold": 25,
                    "memory_fraction_threshold": 0.2,
                    "processes": [
                        p
                        for p in processes
                        if (p["cpu_average"] or 0) >= 25
                        or p["memory_maximum"] >= valid[-1]["memory"]["total"] * 0.2
                    ][:10],
                },
                "title": "Processos com consumo expressivo",
                "detail": "Há processos com média de CPU ≥25% ou pico de RAM ≥20% da capacidade. Consumo elevado pode ser esperado; isso não indica software prejudicial ou desnecessário.",
            }
        )
    return {
        "started": valid[0]["timestamp"],
        "finished": valid[-1]["timestamp"],
        "duration_seconds": round(valid[-1]["monotonic"] - valid[0]["monotonic"], 2),
        "sample_count": len(valid),
        "cpu": {"average": round(mean(cpu), 2), "maximum": max(cpu)},
        "memory": {"average": round(mean(memory), 2), "maximum": max(memory)},
        "alerts": alerts,
        "top_processes": top_cpu,
        "top_memory": top_memory,
        "thresholds": thresholds.model_dump(),
        "limitations": "Análise de uma janela curta com amostras a cada 2s. Picos entre amostras e processos protegidos podem não aparecer. CPU por processo normalizada pelo total de núcleos. Não identifica defeitos de hardware, malware ou saúde física do disco. Ausência de alertas não garante ausência de problemas.",
    }
