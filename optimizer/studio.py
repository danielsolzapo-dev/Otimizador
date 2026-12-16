"""Curated, data-only profiles and read-only inspection tools."""
import json
import platform
import sys
from datetime import datetime
from pathlib import Path
from . import core, catalog, gtprefs
from .version import VERSION

EXPLORER = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
PREFERENCES = {
    "extensions": ("Mostrar extensões", "Exibe o tipo real no nome dos arquivos.", EXPLORER, "HideFileExt", 0),
    "full_path": ("Caminho completo", "Mostra o caminho na barra de título do Explorador.",
                  r"Software\Microsoft\Windows\CurrentVersion\Explorer\CabinetState", "FullPath", 1),
    "this_pc": ("Abrir em Este Computador", "Muda a página inicial do Explorador.", EXPLORER, "LaunchTo", 1),
    "compact": ("Explorador compacto", "Reduz o espaço entre itens no Windows 11.", EXPLORER, "UseCompactMode", 1),
    "checkbox": ("Caixas de seleção", "Permite marcar arquivos sem segurar Ctrl.", EXPLORER, "AutoCheckSelect", 1),
    "task_view": ("Ocultar Visão de Tarefas", "Remove o botão da barra. Win+Tab continua disponível.", EXPLORER, "ShowTaskViewButton", 0),
    "animations": ("Reduzir animações", "Desliga animações na barra de tarefas.", EXPLORER, "TaskbarAnimations", 0),
    "recent": ("Ocultar recentes", "Oculta arquivos recentes na página inicial, sem apagar arquivos.",
               r"Software\Microsoft\Windows\CurrentVersion\Explorer", "ShowRecent", 0),
    "frequent": ("Ocultar frequentes", "Oculta pastas frequentes na página inicial.",
                 r"Software\Microsoft\Windows\CurrentVersion\Explorer", "ShowFrequent", 0),
    "suggestions": ("Reduzir sugestões", "Oculta avisos de provedores de sincronização no Explorador.", EXPLORER, "ShowSyncProviderNotifications", 0),
}
for key, (title, description, path, name, target) in PREFERENCES.items():
    core.TWEAKS[key] = dict(title=title, description=description, values=[(path, name, target)])

GROUPS = {"Jogos": ["game_mode", "transparency", "animations"],
          "Explorador": ["extensions", "full_path", "this_pc", "compact", "checkbox"],
          "Privacidade": ["recent", "frequent", "suggestions"],
          "Minimalista": ["task_view", "transparency", "animations", "compact"],
          "Essencial": ["extensions", "game_mode"]}
for group, items in catalog.PACKS.items():
    GROUPS[group] = list(items)
    for key, (title, description, path, name, value, *build) in items.items():
        core.TWEAKS[key] = dict(title=title, description=description, values=[(path, name, value)],
                                minimum=build[0] if build else 10240)
GROUPS["One Click"] = list(catalog.QUICK)
gtprefs.add(core.TWEAKS, GROUPS)
CATEGORIES = {k: next(g for g, keys in GROUPS.items() if k in keys) for k in core.TWEAKS}


def supported(key):
    spec = core.TWEAKS[key]
    return core.SUPPORTED and spec.get("minimum", 22000 if key == "compact" else 10240) <= sys.getwindowsversion().build <= spec.get("maximum", 999999)


def read_profile(path):
    if Path(path).stat().st_size > 16384:
        raise ValueError("Perfil maior que 16 KB.")
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or set(data) != {"schema", "items"} or data["schema"] != 1:
        raise ValueError("Formato incompatível. Use um perfil do SK Optimizer.")
    keys = data["items"]
    if not isinstance(keys, list) or not keys or any(not isinstance(k, str) or k not in core.TWEAKS for k in keys):
        raise ValueError("Seleção vazia ou ajuste desconhecido.")
    if len(set(keys)) != len(keys) or not all(map(supported, keys)):
        raise ValueError("Itens repetidos ou incompatíveis com seu Windows.")
    return keys


def write_profile(path, keys):
    Path(path).write_text(json.dumps(dict(schema=1, items=list(keys)), indent=2), encoding="utf-8")


def preview():
    rows = {}
    for key, status in core.tweak_status().items():
        spec = core.TWEAKS[key]
        targets = [v for _, _, v in spec["values"]]
        current = status["current_values"]
        state = ("Incompatível" if not supported(key) else
                 "Salvo" if status["applied"] and current == targets else
                 "Divergente" if status["applied"] else
                 "Já configurado" if current == targets else "Disponível")
        rows[key] = (state, ", ".join("padrão" if v is None else str(v) for v in current),
                     ", ".join(map(str, targets)))
    return rows


def apply_reviewed(selection):
    results = []
    for key, previous in selection.items():
        name = core.TWEAKS[key]["title"]
        try:
            now = preview()[key]
            if now != previous or now[0] != "Disponível":
                results.append(f"Ignorado • {name} • estado alterado ou indisponível")
                continue
            core.apply_tweak(key)
            if preview()[key][0] != "Salvo":
                raise RuntimeError("Não confirmado. Revise Restauração.")
            results.append("Aplicado • " + name)
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            results.append(f"Falha • {name} • {exc}")
    return results


def measurement():
    s = core.system_snapshot()
    return {"Data": datetime.now().isoformat(timespec="seconds"), "Windows": s["os"],
            "Versão": s["version"], "Arquitetura": platform.machine(),
            "CPU (%)": round(s["cpu_percent"], 1), "RAM (%)": s["memory"]["used_percent"],
            "RAM total (GiB)": round(s["memory"]["total_bytes"] / 2**30, 2),
            "Livre (GiB)": round(s["disk"]["free_bytes"] / 2**30, 3),
            "Energia": s["active_plan_name"], "Tempo ligado": core.uptime_label(s["uptime_seconds"]),
            "Entradas ativas": sum(e.get("enabled", True) for e in core.startup_entries()),
            "Backups do SK": len(core.saved_changes())}


def comparison(before, after):
    for name, value in after.items():
        old = before.get(name)
        delta = "—"
        if isinstance(value, (float, int)) and isinstance(old, (float, int)):
            delta = f"{round(value - old, 3):+g}" + (" p.p." if "(%)" in name else "")
        yield name, old if old is not None else "—", value, delta


def programs():
    import winreg as reg
    rows = set()
    path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    for hive, scope in [(reg.HKEY_CURRENT_USER, "Usuário"), (reg.HKEY_LOCAL_MACHINE, "PC")]:
        for view in (reg.KEY_WOW64_64KEY, reg.KEY_WOW64_32KEY):
            try:
                with reg.OpenKey(hive, path, 0, reg.KEY_READ | view) as parent:
                    for i in range(reg.QueryInfoKey(parent)[0]):
                        try:
                            with reg.OpenKey(parent, reg.EnumKey(parent, i)) as item:
                                def field(name):
                                    try:
                                        return str(reg.QueryValueEx(item, name)[0]).strip()
                                    except OSError:
                                        return ""
                                title = field("DisplayName")
                                if title and field("SystemComponent") != "1":
                                    rows.add((title, field("Publisher"), field("DisplayVersion"), scope))
                        except OSError:
                            continue
            except OSError:
                continue
    return sorted(rows, key=lambda r: r[0].casefold())


def report():
    return {"SK Optimizer": VERSION, "medição": measurement(),
            "preferências": {k: list(v) for k, v in preview().items()},
            "diagnóstico": core.diagnostics()}


def temp_group(path):
    suffix = Path(path).suffix.lower()
    return {".tmp": "Temporários", ".log": "Logs", ".dmp": "Despejos",
            ".bak": "Cópias", ".cache": "Caches"}.get(suffix, "Outros")
