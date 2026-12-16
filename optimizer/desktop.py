"""Local dashboard host and native actions for SK Optimizer."""
import json
import os
from collections import Counter
from pathlib import Path
from threading import Event, Lock

from . import core, studio, updater, boost, optional_apps
from .version import VERSION
from . import gttools, media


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
        self._apps = {}
        self._review = {}
        self._base = {}
        self._current = {}
        self._release = None
        self._window = None
        self._media = None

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
        if path.resolve().is_relative_to(core.APP_DIR.resolve()):
            raise ValueError("Este arquivo está reservado para recuperação.")
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        return "Arquivo exportado."

    def _handle(self, action, data):
        if action == "suite":
            prefs = core._load_json(core.APP_DIR/"appearance.json", {})
            return dict(apps=gttools.catalog(), panels=list(gttools.PANELS), admin=list(gttools.ADMIN),
                        managers={k: bool(gttools.manager(k)) for k in ("winget", "choco")},
                        license=(gttools.DATA/"LICENSE.txt").read_text(encoding="utf8"), prefs=prefs)
        if action == "appearance":
            if data["theme"] not in ("auto", "light", "dark") or data["size"] not in range(85, 126):
                raise ValueError("Preferência inválida.")
            core._save_json(core.APP_DIR/"appearance.json", {"theme": data["theme"], "size": data["size"]})
            return "Aparência salva."
        if action == "pkg":
            return gttools.packages(data)
        if action == "pkg_installed":
            return gttools.installed(data)
        if action == "pkg_save":
            if not data or not all(k in gttools.catalog() for k in data):
                raise ValueError("Selecione aplicativos válidos.")
            return self._save("apps-sk.json", {"schema": "sk-apps-1", "apps": data})
        if action == "pkg_load":
            from webview import FileDialog
            chosen = self._window.create_file_dialog(FileDialog.OPEN, file_types=("JSON (*.json)",))
            if not chosen:
                return None
            path = Path(chosen[0])
            if path.stat().st_size > 65536:
                raise ValueError("Arquivo de seleção muito grande.")
            contents = json.loads(path.read_text(encoding="utf-8-sig"))
            keys = contents.get("apps") if isinstance(contents,dict) else contents
            if not isinstance(keys, list) or not keys or not all(isinstance(k,str) and k in gttools.catalog() for k in keys):
                raise ValueError("Lista incompatível ou com identificador desconhecido.")
            return list(dict.fromkeys(keys))
        if action == "wincheck":
            return gttools.inspect_windows(data)
        if action == "wingetfix":
            return gttools.register_winget()
        if action == "winpanel":
            return gttools.open_panel(data)
        if action == "maintenance":
            if data in ("add_plan", "del_plan"):
                return gttools.ultimate(data == "del_plan")
            return gttools.admin(data)
        if action == "media":
            if not self._media:
                self._media = media.Media(self._window)
            return self._media.command(data)
        if action == "maximum":
            data = boost.preview(maximum=True)
            data["effects"] = [core.TWEAKS[k]["description"] for k in studio.catalog.MAXIMUM]
            return data
        if action == "max_apply":
            return boost.run(maximum=True)
        if action == "max_undo":
            return boost.undo(maximum=True)
        if action == "max_export":
            return self._save("desempenho-maximo.json", boost.last(maximum=True))
        if action == "optional":
            self._apps = {}
            self._apps = optional_apps.inventory()
            return [[k, optional_apps.APPS[k]] for k in self._apps]
        if action == "remove_optional":
            reviewed, self._apps = self._apps, {}
            return optional_apps.remove(data, reviewed)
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
                        history=core.history(1), version=VERSION, prefs=core._load_json(core.APP_DIR/"appearance.json", {}))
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
        "/*APP*/", (folder / "dashboard.js").read_text(encoding="utf-8") + "\n" +
        (folder/"suite.js").read_text(encoding="utf-8"))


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
                    wait("body.querySelectorAll('input[type=checkbox]').length==="+str(len(core.TWEAKS)))
                window.evaluate_js("modal.close()")
                time.sleep(.2)
            for key in ("quick_preview", "monitor", "journal", "maximum", "optional", "suite"):
                window.evaluate_js(f"extra('{key}')")
                wait("!document.querySelector('.reading') && body.childElementCount > 0")
                if key == "quick_preview":
                    wait("document.querySelectorAll('dialog .list .row').length===12")
                if key == "suite":
                    wait("document.querySelectorAll('.package-row').length>300")
                    window.evaluate_js("document.getElementById('gq').value='7zip';document.getElementById('gq').oninput()")
                    wait("document.querySelectorAll('.package-row').length>0 && document.querySelectorAll('.package-row').length<100")
                    window.evaluate_js("document.querySelector('.package-row input').click(); document.getElementById('gSelected').click()")
                    wait("document.querySelectorAll('.package-row').length===1")
                    window.evaluate_js("document.getElementById('gClear').click()")
                    for tab in ("tools", "repair", "audit", "media", "appearance"):
                        window.evaluate_js(f"document.querySelector('#gt_{tab}').click()")
                        wait("document.querySelector('#gtView').childElementCount>0")
                if key == "maximum":
                    wait("document.querySelectorAll('.maxItems .row').length===25")
                if key == "optional":
                    wait("!!document.querySelector('#returnMax') && !document.querySelector('.optionalItem:checked')")
                if key == "monitor":
                    wait("document.querySelector('#tab').options.length===4")
                window.evaluate_js("modal.close()")
                time.sleep(.2)
            passed.append(True)
        finally:
            window.destroy()

    run(verify)
    return 0 if passed else 1
