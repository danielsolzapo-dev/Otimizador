"""Local dashboard host and native actions for SK Optimizer."""
import json
import os
from collections import Counter
from pathlib import Path
from threading import Event, Lock

from . import core, studio, updater, boost
from .version import VERSION


def memory_rows():
    import psutil
    usage = Counter()
    for p in psutil.process_iter(["name", "memory_info"]):
        info = p.info["memory_info"]
        if info and p.info["name"]:
            usage[p.info["name"]] += info.rss
    return [(name, core.format_bytes(size)) for name, size in usage.most_common(15)]


class Desktop:
    def __init__(self):
        self._lock = Lock()
        self._cancel = Event()
        self._files = []
        self._review = {}
        self._base = {}
        self._current = {}
        self._release = None
        self._window = None

    def cancel(self):
        self._cancel.set()

    def request(self, action, data=None):
        if not self._lock.acquire(blocking=False):
            return {"error": "Aguarde a operação atual e tente novamente."}
        try:
            return {"result": self._handle(action, data)}
        except Exception as exc:
            return {"error": str(exc) or "Operação indisponível."}
        finally:
            self._lock.release()

    def _save(self, name, obj):
        from webview import FileDialog
        dest = self._window.create_file_dialog(FileDialog.SAVE, save_filename=name,
                                               file_types=("JSON (*.json)",))
        if not dest:
            return "Exportação cancelada."
        path = Path(dest if isinstance(dest, str) else dest[0])
        if path.suffix.lower() != ".json":
            raise ValueError("Salve como .json.")
        if path.resolve() in (core.STATE_PATH.resolve(), core.HISTORY_PATH.resolve(), boost.location().resolve()):
            raise ValueError("Este arquivo está reservado para recuperação.")
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        return "Arquivo exportado."

    def _handle(self, action, data):
        if action == "quick":
            return boost.run()
        if action == "quick_preview":
            return boost.preview()
        if action == "quick_undo":
            return boost.undo()
        if action == "monitor":
            return boost.monitor()
        if action == "journal":
            return core.history(200)
        if action == "export_log":
            return self._save("atividade-sk.json", core.history(200))
        if action == "quick_export":
            return self._save("one-click-sk.json", boost.last())
        if action == "home":
            return dict(snapshot=core.system_snapshot(), changes=len(core.saved_changes()),
                        history=core.history(1), version=VERSION)
        if action == "diagnostic":
            return dict(checks=core.diagnostics(), usage=memory_rows())
        if action in ("profiles", "tweaks"):
            self._review = studio.preview()
            plans, active = core.power_plans()
            return dict(rows=self._review, specs=core.TWEAKS, groups=studio.GROUPS, categories=studio.CATEGORIES,
                        plans=plans, active=active)
        if action == "apply":
            return "\n".join(studio.apply_reviewed({k: self._review[k] for k in data}))
        if action == "plan":
            return core.set_power_plan(data)
        if action == "load":
            from webview import FileDialog
            paths = self._window.create_file_dialog(FileDialog.OPEN, file_types=("JSON (*.json)",))
            return studio.read_profile(paths[0]) if paths else None
        if action == "export":
            if not data or not all(k in core.TWEAKS for k in data):
                raise ValueError("Escolha preferências para exportar.")
            return self._save("perfil-sk.json", dict(schema=1, items=data))
        if action in ("compare", "pin"):
            if action == "pin" and self._current:
                self._base = self._current.copy()
            else:
                self._current = studio.measurement()
            return list(studio.comparison(self._base, self._current))
        if action == "report":
            return self._save("diagnostico-sk.json", {**studio.report(), "referência": self._base})
        if action == "inventory_export":
            return self._save("programas-sk.json", [dict(zip(("nome", "editor", "versão", "escopo"), row))
                                                   for row in studio.programs()])
        if action == "startup_export":
            return self._save("inicializacao-sk.json", [{k: e[k] for k in ("name", "scope", "enabled")}
                                                        for e in core.startup_entries()])
        if action == "clean_export":
            groups = Counter()
            for item in self._files:
                groups[studio.temp_group(item["path"])] += item["size"]
            return self._save("temporarios-sk.json", dict(arquivos=len(self._files), bytes_por_tipo=groups))
        if action == "programs":
            return studio.programs()
        if action == "settings":
            os.startfile("ms-settings:appsfeatures")
            return "Configurações abertas."
        if action == "updates":
            return VERSION
        if action == "check":
            self._release = updater.check_latest()
            return self._release
        if action == "install" and self._release and self._release["available"]:
            message = updater.download_and_schedule(self._release)
            self._window.destroy()
            return message
        if action == "startup":
            return core.startup_entries()
        if action == "disable":
            return core.disable_startup_entry(data)
        if action == "enable":
            return core.restore_startup_entry(data)
        if action == "scan":
            if data not in (7, 14, 30, 60, 90):
                raise ValueError("Período inválido.")
            self._cancel.clear()
            self._days = data
            self._files = core.scan_temp_files(data, self._cancel)
            if self._cancel.is_set():
                raise ValueError("Análise cancelada.")
            return [dict(index=i, path=f["path"], group=studio.temp_group(f["path"]),
                         size=f["size"], modified=f["modified"]) for i, f in enumerate(self._files)]
        if action == "remove":
            selected = [self._files[i] for i in set(data) if 0 <= i < len(self._files)]
            if not selected:
                raise ValueError("Faça uma nova análise e selecione arquivos.")
            self._files = []
            count, size, errors = core.clean_temp_files(selected, self._days)
            return f"{count} removidos · {core.format_bytes(size)}\n" + "\n".join(errors[:5])
        if action == "restore":
            return core.saved_changes()
        if action == "undo":
            if data is None:
                return "\n".join(core.restore_all())
            item = next((r for r in core.saved_changes() if r["id"] == data), None)
            if not item:
                raise ValueError("Backup indisponível.")
            if item["kind"] == "power":
                return core.restore_power_plan()
            if item["kind"] == "startup":
                return core.restore_startup_entry(data)
            return core.restore_tweak(data)
        raise ValueError("Ação indisponível.")


def page():
    folder = Path(__file__).parent
    return (folder / "dashboard.html").read_text(encoding="utf-8").replace(
        "/*APP*/", (folder / "dashboard.js").read_text(encoding="utf-8"))


def run(test=None):
    import webview
    api = Desktop()
    api._window = webview.create_window("SK Optimizer", html=page(), js_api=api, width=1280,
                                        height=880, min_size=(520, 510), background_color="#0b0c12",
                                        hidden=test is not None, text_select=True)
    webview.start(test, args=(api._window,) if test else (), gui="edgechromium")


def check_ui():
    """Exercise the packaged renderer and read-only views without changing preferences."""
    import time
    passed = []

    def verify(window):
        def wait(expression):
            until = time.monotonic() + 25
            while time.monotonic() < until:
                if window.evaluate_js(expression):
                    return
                time.sleep(.08)
            raise RuntimeError("A interface não respondeu.")

        try:
            window.events.loaded.wait(20)
            wait("document.querySelectorAll('.metric').length===4 && document.querySelectorAll('nav button').length===10")
            wait("document.documentElement.scrollWidth<=innerWidth && document.querySelector('canvas').width>0")
            for index in range(1, 10):
                window.evaluate_js(f"show({index})")
                wait("!body.textContent.includes('Carregando') && !document.querySelector('#cancel')")
                if window.evaluate_js("!!document.querySelector('#retry') || !body.childElementCount"):
                    return
                if index == 3:
                    wait("body.querySelectorAll('input[type=checkbox]').length===52")
                window.evaluate_js("modal.close()")
                time.sleep(.2)
            for key in ("quick_preview", "monitor", "journal"):
                window.evaluate_js(f"extra('{key}')")
                wait("!document.querySelector('.reading') && body.childElementCount > 0")
                if key == "quick_preview":
                    wait("document.querySelectorAll('dialog .list .row').length===12")
                if key == "monitor":
                    wait("document.querySelector('#tab').options.length===4")
                window.evaluate_js("modal.close()")
                time.sleep(.2)
            passed.append(True)
        finally:
            window.destroy()

    run(verify)
    return 0 if passed else 1
