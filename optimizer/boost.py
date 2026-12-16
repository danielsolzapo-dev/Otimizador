"""One-click batch, rollback and local resource measurements."""
from datetime import datetime
from time import monotonic
from uuid import uuid4
import os
from . import core, studio, catalog


def location(maximum=False):
    return core.APP_DIR / ("maximum.json" if maximum else "one-click.json")


def last(maximum=False):
    return core._load_json(location(maximum), {})


def latest_batch(maximum=False):
    batches = core._state().get("batches", {})
    return next((batches[k] for k in reversed(batches) if k in catalog.MAXIMUM
                 and str(batches[k]).startswith("max-") == maximum), None)


def preview(maximum=False):
    rows = studio.preview()
    return {"items": [(core.TWEAKS[k]["title"], *rows[k]) for k in (catalog.MAXIMUM if maximum else catalog.QUICK)],
            "undo": bool(latest_batch(maximum)), "last": last(maximum)}


def undo(batch=None, *, partial=False, maximum=False):
    batch = batch or latest_batch(maximum)
    if not batch:
        return ["Nenhum lote pendente."]
    results = []
    for k in reversed(catalog.MAXIMUM if maximum else catalog.QUICK):
        if core._state().get("batches", {}).get(k) != batch:
            continue
        try:
            if not partial and studio.preview()[k][0] != "Salvo":
                results.append("Preservado por alteração externa • " + core.TWEAKS[k]["title"])
                continue
            results.append(core.restore_tweak(k))
        except (RuntimeError, ValueError, OSError) as error:
            results.append(f"Falha • {k} • {error}")
    return results


def run(maximum=False):
    keys = catalog.MAXIMUM if maximum else catalog.QUICK
    start = monotonic()
    token = ("max-" if maximum else "") + uuid4().hex
    rows = studio.preview()
    report = {"time": datetime.now().isoformat(timespec="seconds"), "items": [],
              "status": "Em andamento", "rollback": []}
    core._save_json(location(maximum), report)
    try:
        for k in keys:
            state, previous, target = rows[k]
            item = {"title": core.TWEAKS[k]["title"], "before": previous, "target": target, "state": state}
            report["items"].append(item)
            if state != "Disponível":
                continue
            if studio.preview()[k] != rows[k]:
                item["state"] = "Mudou durante a análise"
                continue
            item["state"] = "Falha ao aplicar"
            core.apply_tweak(k, batch=token)
            if studio.preview()[k][0] != "Salvo" or core._state().get("batches", {}).get(k) != token:
                raise RuntimeError(f"Não foi possível confirmar {item['title']}.")
            item["state"] = "Aplicado"
        count = sum(i["state"] == "Aplicado" for i in report["items"])
        report["status"] = f"{count} ajustes aplicados" if count else "Nenhuma alteração necessária ou disponível"
        core._record("Desempenho máximo" if maximum else "One Click", "Concluído", report["status"])
    except Exception as exc:
        report["rollback"] = undo(token, partial=True, maximum=maximum)
        report["status"] = f"Falha • {exc}"
        remaining = core._state().get("batches", {})
        for k, item in zip(keys, report["items"]):
            if remaining.get(k) == token:
                item["state"] = "Revisar em Restauração"
            elif item["state"] == "Aplicado":
                item["state"] = "Revertido"
    report["seconds"] = round(monotonic() - start, 2)
    core._save_json(location(maximum), report)
    return dict(report, undo=bool(latest_batch(maximum)))


def monitor():
    import psutil
    cpu = psutil.cpu_percent(interval=.25, percpu=True)
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    battery = psutil.sensors_battery()
    io = psutil.disk_io_counters()
    drives = []
    for disk in psutil.disk_partitions():
        if "fixed" not in disk.opts:
            continue
        try:
            usage = psutil.disk_usage(disk.mountpoint)
            drives.append([disk.device, disk.fstype, usage.total, usage.free, usage.percent])
        except OSError:
            continue
    processes = []
    for p in psutil.process_iter(["name", "pid", "memory_info", "num_threads"]):
        info = p.info
        if info["memory_info"] and info["pid"]:
            processes.append([info["name"] or "Processo", info["pid"], info["memory_info"].rss,
                              info["num_threads"] or 0])
    return dict(cpu=cpu, physical=psutil.cpu_count(logical=False), cpu_name=os.getenv("PROCESSOR_IDENTIFIER", ""),
                ram=[mem.available, mem.total], swap=[swap.used, swap.total], drives=drives,
                battery=[battery.percent, battery.power_plugged, battery.secsleft] if battery else None,
                io=[io.read_bytes, io.write_bytes] if io else None,
                boot=datetime.fromtimestamp(psutil.boot_time()).strftime("%d/%m/%Y %H:%M"),
                processes=sorted(processes, key=lambda p: -p[2]))
