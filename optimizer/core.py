"""Read-only system inventory and small, user-scoped reversible optimizations."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time

APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SKOptimizer"
STATE_PATH = APP_DIR / "state.json"
HISTORY_PATH = APP_DIR / "activity.json"
SUPPORTED = os.name == "nt"
DAY_SECONDS = 24 * 60 * 60

TWEAKS = {
    "game_mode": {
        "title": "Modo de Jogo",
        "description": "Ativa as duas preferências do Modo de Jogo para este usuário do Windows.",
        "values": [
            (r"Software\Microsoft\GameBar", "AllowAutoGameMode", 1),
            (r"Software\Microsoft\GameBar", "AutoGameModeEnabled", 1),
        ],
    },
    "transparency": {
        "title": "Transparência do Windows",
        "description": "Desativa efeitos de transparência na interface do Windows para este usuário.",
        "values": [
            (r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", 0),
        ],
    },
}


def _ensure_windows() -> None:
    if not SUPPORTED:
        raise RuntimeError("O SK Optimizer foi feito para Windows 10 e 11.")


def _load_json(path: Path, default):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError, TypeError):
        return default


def _save_json(path: Path, value) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def _state() -> dict:
    if not STATE_PATH.exists():
        return {}
    try:
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if not isinstance(state, dict) or any(not isinstance(state.get(k, {}), dict)
                                              for k in ("registry", "power", "startup_disabled", "batches")):
            raise ValueError
        return state
    except (OSError, ValueError) as error:
        raise RuntimeError("Backup ilegível. Preserve state.json e recupere uma cópia válida antes de alterar ajustes.") from error


def _record(title: str, action: str, result: str) -> None:
    entries = _load_json(HISTORY_PATH, [])
    entries.insert(0, {
        "time": datetime.now().astimezone().isoformat(timespec="minutes"),
        "title": title[:100],
        "action": action[:40],
        "result": result[:220],
    })
    _save_json(HISTORY_PATH, entries[:200])


def history(limit: int = 12) -> list[dict]:
    return _load_json(HISTORY_PATH, [])[:limit]


def _memory_status() -> dict:
    class MemoryStatus(ctypes.Structure):
        _fields_ = [
            ("dwLength", wintypes.DWORD),
            ("dwMemoryLoad", wintypes.DWORD),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MemoryStatus()
    status.dwLength = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError("Não foi possível ler o estado da memória.")
    return {
        "used_percent": int(status.dwMemoryLoad),
        "total_bytes": int(status.ullTotalPhys),
        "available_bytes": int(status.ullAvailPhys),
    }


def _filetime_value(filetime) -> int:
    return (int(filetime.dwHighDateTime) << 32) | int(filetime.dwLowDateTime)


def cpu_percent(interval: float = 0.25) -> float:
    _ensure_windows()
    idle_a, kernel_a, user_a = (wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME())
    idle_b, kernel_b, user_b = (wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME())
    get_times = ctypes.windll.kernel32.GetSystemTimes
    if not get_times(ctypes.byref(idle_a), ctypes.byref(kernel_a), ctypes.byref(user_a)):
        raise OSError("Não foi possível ler o uso do processador.")
    time.sleep(max(0.05, min(interval, 1.0)))
    if not get_times(ctypes.byref(idle_b), ctypes.byref(kernel_b), ctypes.byref(user_b)):
        raise OSError("Não foi possível ler o uso do processador.")
    idle = _filetime_value(idle_b) - _filetime_value(idle_a)
    total = (_filetime_value(kernel_b) - _filetime_value(kernel_a)
             + _filetime_value(user_b) - _filetime_value(user_a))
    return round(max(0.0, min(100.0, (1 - idle / total) * 100)), 1) if total else 0.0


def _run_powercfg(*arguments: str) -> str:
    _ensure_windows()
    completed = subprocess.run(
        ["powercfg.exe", *arguments], capture_output=True, text=True,
        encoding="mbcs", errors="replace", timeout=8, check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if completed.returncode:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError(detail or "O Windows recusou a solicitação de energia.")
    return completed.stdout


def _windows_name() -> str:
    version = sys.getwindowsversion()
    if version.major == 10 and version.build >= 22000:
        return "Windows 11"
    if version.major == 10:
        return "Windows 10"
    return f"Windows {version.major}"


def power_plans() -> tuple[list[dict], str | None]:
    output = _run_powercfg("/list")
    plans = []
    pattern = re.compile(r"([0-9a-fA-F-]{36})\s+\(([^\r\n)]+)\)\s*(\*)?")
    for match in pattern.finditer(output):
        plans.append({"guid": match.group(1), "name": match.group(2).strip(), "active": bool(match.group(3))})
    active = next((item["guid"] for item in plans if item["active"]), None)
    if not plans:
        raise RuntimeError("O Windows não retornou planos de energia.")
    return plans, active


def system_snapshot() -> dict:
    _ensure_windows()
    memory = _memory_status()
    drive = os.environ.get("SystemDrive", "C:") + "\\"
    disk = shutil.disk_usage(drive)
    plans, active = power_plans()
    current = next((item["name"] for item in plans if item["guid"] == active), "Não identificado")
    ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_ulonglong
    uptime_seconds = int(ctypes.windll.kernel32.GetTickCount64() / 1000)
    return {
        "os": _windows_name(),
        "version": platform.version(),
        "computer": platform.node() or "Este computador",
        "cpu_percent": cpu_percent(),
        "memory": memory,
        "disk": {
            "drive": drive,
            "total_bytes": disk.total,
            "free_bytes": disk.free,
            "used_percent": round((disk.total - disk.free) / disk.total * 100, 1) if disk.total else 0,
        },
        "plans": plans,
        "active_plan_guid": active,
        "active_plan_name": current,
        "uptime_seconds": uptime_seconds,
    }


def diagnostics(snapshot: dict | None = None) -> list[dict]:
    _ensure_windows()
    snapshot = snapshot or system_snapshot()
    mem = snapshot["memory"]
    disk = snapshot["disk"]
    free_gb = disk["free_bytes"] / (1024 ** 3)
    total_gb = mem["total_bytes"] / (1024 ** 3)
    checks = [
        {
            "title": "Versão do Windows",
            "state": "ok" if snapshot["os"] in ("Windows 10", "Windows 11") else "attention",
            "detail": f"{snapshot['os']} · compilação {snapshot['version']}",
            "action": "",
        },
        {
            "title": "Memória instalada",
            "state": "ok" if total_gb >= 8 else "attention",
            "detail": f"{total_gb:.1f} GB instalados · {mem['used_percent']}% em uso",
            "action": "Feche aplicativos que não estiver usando para liberar memória." if total_gb < 8 else "",
        },
        {
            "title": "Espaço livre em " + disk["drive"],
            "state": "failed" if free_gb < 2 else "attention" if free_gb < 10 else "ok",
            "detail": f"{free_gb:.1f} GB livres de {disk['total_bytes'] / (1024 ** 3):.1f} GB",
            "action": "Revise arquivos grandes e a Lixeira antes de instalar atualizações." if free_gb < 10 else "",
        },
        {
            "title": "Plano de energia",
            "state": "ok" if snapshot["active_plan_guid"] else "attention",
            "detail": snapshot["active_plan_name"],
            "action": "Selecione um plano instalado na página Otimização." if not snapshot["active_plan_guid"] else "",
        },
    ]
    return checks


def tweak_status() -> dict:
    _ensure_windows()
    import winreg

    stored = _state().get("registry", {})
    result = {}
    for key, tweak in TWEAKS.items():
        applied = key in stored
        current_values = []
        for subkey, value_name, _target in tweak["values"]:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_READ) as handle:
                    value, _kind = winreg.QueryValueEx(handle, value_name)
            except FileNotFoundError:
                value = None
            current_values.append(value)
        result[key] = {
            "title": tweak["title"], "description": tweak["description"],
            "applied": applied, "current_values": current_values,
        }
    return result


def apply_tweak(key: str, *, batch=None) -> str:
    _ensure_windows()
    import winreg

    if key not in TWEAKS:
        raise ValueError("Esse ajuste não existe.")
    state = _state()
    registry = state.setdefault("registry", {})
    if key in registry:
        return "Esse ajuste já está aplicado e pode ser restaurado."
    tweak = TWEAKS[key]
    original = []
    for subkey, value_name, target in tweak["values"]:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_READ) as handle:
                value, kind = winreg.QueryValueEx(handle, value_name)
                original.append({"key": subkey, "name": value_name, "exists": True,
                                 "value": value, "type": int(kind)})
        except FileNotFoundError:
            original.append({"key": subkey, "name": value_name, "exists": False})
    # Persist the recovery values before touching the Registry. If a later write
    # fails midway, the user can still use the restore page to roll back.
    registry[key] = original
    if batch:
        state.setdefault("batches", {})[key] = batch
    _save_json(STATE_PATH, state)
    for subkey, value_name, target in tweak["values"]:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_SET_VALUE) as handle:
            winreg.SetValueEx(handle, value_name, 0, winreg.REG_SZ if isinstance(target, str) else winreg.REG_DWORD, target)
    title = tweak["title"]
    _record(title, "Aplicado", "Preferências deste usuário atualizadas.")
    return f"{title} foi aplicado para este usuário."


def restore_tweak(key: str) -> str:
    _ensure_windows()
    import winreg

    state = _state()
    original = state.get("registry", {}).get(key)
    if not original:
        return "Nenhum estado anterior salvo para esse ajuste."
    restored = []
    for item in original:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, item["key"], 0, winreg.KEY_SET_VALUE) as handle:
            if item.get("exists"):
                winreg.SetValueEx(handle, item["name"], 0, item["type"], item["value"])
            else:
                try:
                    winreg.DeleteValue(handle, item["name"])
                except FileNotFoundError:
                    pass
        restored.append(item["name"])
    del state["registry"][key]
    state.get("batches", {}).pop(key, None)
    if not state["registry"]:
        state.pop("registry", None)
    _save_json(STATE_PATH, state)
    title = TWEAKS[key]["title"]
    _record(title, "Restaurado", "Valores anteriores reaplicados.")
    return f"O estado anterior de {title} foi restaurado."


def set_power_plan(guid: str) -> str:
    plans, current = power_plans()
    if guid not in {item["guid"] for item in plans}:
        raise ValueError("Escolha um plano de energia listado pelo Windows.")
    state = _state()
    power = state.setdefault("power", {})
    if "original_guid" not in power:
        if not current:
            raise RuntimeError("Não foi possível identificar o plano atual para criar a restauração.")
        power["original_guid"] = current
    _save_json(STATE_PATH, state)
    _run_powercfg("/setactive", guid)
    name = next(item["name"] for item in plans if item["guid"] == guid)
    _record("Plano de energia", "Alterado", name)
    return f"Plano alterado para {name}."


def restore_power_plan() -> str:
    state = _state()
    original = state.get("power", {}).get("original_guid")
    if not original:
        return "Nenhum plano anterior foi salvo."
    plans, _current = power_plans()
    if original not in {item["guid"] for item in plans}:
        raise RuntimeError("O plano anterior não está mais instalado no Windows.")
    _run_powercfg("/setactive", original)
    state.pop("power", None)
    _save_json(STATE_PATH, state)
    name = next(item["name"] for item in plans if item["guid"] == original)
    _record("Plano de energia", "Restaurado", name)
    return f"Plano anterior restaurado: {name}."


def saved_changes() -> list[dict]:
    state = _state()
    registry = state.get("registry", {})
    changes = [
        {"id": key, "title": TWEAKS[key]["title"], "kind": "registry"}
        for key in registry if key in TWEAKS
    ]
    if state.get("power", {}).get("original_guid"):
        changes.append({"id": "power", "title": "Plano de energia", "kind": "power"})
    changes.extend(
        {"id": entry_id, "title": str(saved.get("name", entry_id)), "kind": "startup"}
        for entry_id, saved in state.get("startup_disabled", {}).items()
        if entry_id.startswith("hkcu_run:")
    )
    return changes


def restore_all() -> list[str]:
    restored = []
    for item in saved_changes():
        try:
            if item["kind"] == "power":
                message = restore_power_plan()
            elif item["kind"] == "startup":
                message = restore_startup_entry(item["id"])
            else:
                message = restore_tweak(item["id"])
            restored.append(message)
        except Exception as error:
            restored.append(f"Falha em {item['title']}: {error}")
    return restored


def startup_entries() -> list[dict]:
    _ensure_windows()
    import winreg

    entries = []
    disabled = _state().get("startup_disabled", {})
    locations = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "Usuário", "hkcu_run:"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "Computador", "hklm_run:"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "Computador 32 bits", "hklm32_run:"),
    ]
    for root, key, scope, prefix in locations:
        try:
            with winreg.OpenKey(root, key, 0, winreg.KEY_READ) as handle:
                for index in range(winreg.QueryInfoKey(handle)[1]):
                    name, value, _kind = winreg.EnumValue(handle, index)
                    entries.append({"id": prefix + str(name), "name": str(name),
                                    "command": str(value), "scope": scope,
                                    "enabled": True, "manageable": root == winreg.HKEY_CURRENT_USER})
        except OSError:
            continue
    startup = Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs\Startup"
    try:
        for item in startup.iterdir():
            entries.append({"id": "user_startup_file:" + item.name, "name": item.name,
                            "command": str(item), "scope": "Pasta do usuário",
                            "enabled": True, "manageable": False})
    except OSError:
        pass
    for entry_id, saved in disabled.items():
        if entry_id.startswith("hkcu_run:"):
            entries.append({"id": entry_id, "name": str(saved.get("name", entry_id[9:])),
                            "command": str(saved.get("value", "")), "scope": "Usuário",
                            "enabled": False, "manageable": True})
    return entries[:300]


def disable_startup_entry(entry_id: str) -> str:
    _ensure_windows()
    import winreg

    prefix = "hkcu_run:"
    if not entry_id.startswith(prefix) or len(entry_id) <= len(prefix):
        raise ValueError("Por segurança, só é possível alterar itens da inicialização do usuário atual.")
    name = entry_id[len(prefix):]
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    state = _state()
    disabled = state.setdefault("startup_disabled", {})
    if entry_id in disabled:
        return "Esse item já está desativado e pode ser reativado."
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as handle:
        value, value_type = winreg.QueryValueEx(handle, name)
        if value_type not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
            raise RuntimeError("O tipo de entrada não é compatível com restauração segura.")
        disabled[entry_id] = {"name": name, "value": value, "type": int(value_type)}
        _save_json(STATE_PATH, state)
        try:
            winreg.DeleteValue(handle, name)
        except Exception:
            del disabled[entry_id]
            _save_json(STATE_PATH, state)
            raise
    _record(name, "Desativado na inicialização", "Valor original salvo para restauração.")
    return f"{name} foi desativado da inicialização deste usuário."


def restore_startup_entry(entry_id: str) -> str:
    _ensure_windows()
    import winreg

    state = _state()
    disabled = state.get("startup_disabled", {})
    saved = disabled.get(entry_id)
    if not saved or not entry_id.startswith("hkcu_run:"):
        return "Nenhum estado salvo para restaurar esse item de inicialização."
    name = str(saved["name"])
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as handle:
        try:
            current, _kind = winreg.QueryValueEx(handle, name)
        except FileNotFoundError:
            current = None
        if current is not None and current != saved["value"]:
            raise RuntimeError(f"A entrada {name} foi alterada por outro programa; o backup foi mantido.")
        winreg.SetValueEx(handle, name, 0, int(saved["type"]), saved["value"])
    del disabled[entry_id]
    if not disabled:
        state.pop("startup_disabled", None)
    _save_json(STATE_PATH, state)
    _record(name, "Reativado na inicialização", "Valor salvo reaplicado.")
    return f"{name} foi reativado na inicialização."


def scan_temp_files(min_age_days: int = 7, cancel=None) -> list[dict]:
    _ensure_windows()
    root = Path(os.environ.get("TEMP", "")).resolve()
    if not root.is_dir() or not os.environ.get("TEMP"):
        return []
    cutoff = time.time() - max(7, min_age_days) * DAY_SECONDS
    found = []
    for directory, subdirs, files in os.walk(root, followlinks=False):
        if cancel is not None and cancel.is_set():
            return []
        base = Path(directory)
        subdirs[:] = [name for name in subdirs if not (base / name).is_symlink() and not getattr(base / name, "is_junction", lambda: False)()]
        for filename in files:
            if cancel is not None and cancel.is_set():
                return []
            candidate = base / filename
            try:
                if candidate.is_symlink() or not candidate.is_file():
                    continue
                stat = candidate.stat(follow_symlinks=False)
                if stat.st_mtime < cutoff:
                    found.append({"path": str(candidate), "size": stat.st_size, "mtime": stat.st_mtime_ns, "inode": stat.st_ino,
                                  "modified": datetime.fromtimestamp(stat.st_mtime).astimezone().strftime("%d/%m/%Y %H:%M")})
            except OSError:
                continue
    return sorted(found, key=lambda item: item["size"], reverse=True)[:2000]


def clean_temp_files(paths: list[dict], min_age_days: int = 7) -> tuple[int, int, list[str]]:
    _ensure_windows()
    root = Path(os.environ.get("TEMP", "")).resolve()
    if not root.is_dir() or not os.environ.get("TEMP"):
        raise RuntimeError("A pasta temporária do usuário não foi encontrada.")
    removed = 0
    freed = 0
    failures = []
    for raw in paths:
        candidate = Path(raw["path"])
        try:
            resolved_parent = candidate.parent.resolve(strict=True)
            resolved = resolved_parent / candidate.name
            if os.path.commonpath((str(root), str(resolved))) != str(root):
                failures.append(f"Fora da pasta temporária: {candidate.name}")
                continue
            if candidate.is_symlink() or not candidate.is_file():
                failures.append(f"Arquivo indisponível: {candidate.name}")
                continue
            stat = candidate.stat(follow_symlinks=False)
            if (stat.st_mtime_ns, stat.st_size, stat.st_ino) != (raw["mtime"], raw["size"], raw["inode"]):
                failures.append(f"Arquivo alterado após a prévia: {candidate.name}")
                continue
            if stat.st_mtime >= time.time() - max(7, min_age_days) * DAY_SECONDS:
                failures.append(f"Arquivo recente ignorado: {candidate.name}")
                continue
            size = stat.st_size
            candidate.unlink()
            removed += 1
            freed += size
        except (OSError, ValueError) as error:
            failures.append(f"{candidate.name}: {error}")
    _record("Temporários", "Limpeza", f"{removed} arquivos · {freed} bytes liberados")
    return removed, freed, failures[:20]


def format_bytes(value: int | float) -> str:
    amount = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024 or unit == "TB":
            return f"{amount:.0f} {unit}" if unit == "B" else f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} TB"


def uptime_label(seconds: int) -> str:
    days, remainder = divmod(max(0, seconds), DAY_SECONDS)
    hours = remainder // 3600
    minutes = (remainder % 3600) // 60
    return f"{days} d · {hours} h" if days else f"{hours} h · {minutes} min"
