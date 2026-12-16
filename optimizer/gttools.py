"""Local, explicit operations. No script from the archive is evaluated."""
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from . import core

DATA = Path(__file__).parent / "gtdata"
SYSTEM = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
PS = SYSTEM / "WindowsPowerShell/v1.0/powershell.exe"


@lru_cache
def catalog():
    return json.loads((DATA/"apps.json").read_text(encoding="utf8"))


def manager(name):
    if name == "winget":
        candidate = Path(os.environ["LOCALAPPDATA"])/"Microsoft/WindowsApps/winget.exe"
    elif name == "choco":
        candidate = Path(os.getenv("ChocolateyInstall", r"C:\ProgramData\chocolatey"))/"bin/choco.exe"
    else:
        raise ValueError("Gerenciador inválido.")
    return str(candidate) if candidate.is_file() else None


def command(engine, operation, key):
    if engine not in ("winget", "choco") or operation not in ("install", "upgrade", "uninstall", "list") or key not in catalog():
        raise ValueError("Operação ou aplicativo desconhecido.")
    exe = manager(engine)
    package = catalog()[key][engine]
    if not exe or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.+_-]*", package):
        raise ValueError("Gerenciador ou identificador indisponível.")
    if engine == "winget":
        source = "msstore" if re.fullmatch("9[A-Z0-9]{11}", package) else "winget"
        return [exe, operation, "--id", package, "--exact", "--source", source,
                "--disable-interactivity"]
    if operation == "list":
        return [exe, "list", package, "--exact", "--limit-output"]
    return [exe, operation, package, "--yes", "--no-progress"]


def execute(args, timeout=900):
    p = subprocess.run(args, capture_output=True, encoding="utf-8", errors="replace",
                       creationflags=subprocess.CREATE_NO_WINDOW, timeout=timeout, stdin=subprocess.DEVNULL)
    text = (p.stderr or p.stdout or "").strip().splitlines()
    return p.returncode, " ".join(text[-3:])[-380:]


def packages(data):
    keys = data["keys"]
    limit = len(catalog()) if data["op"] == "upgrade" else 40
    if not isinstance(keys, list) or not 1 <= len(keys) <= limit or len(set(keys)) != len(keys):
        raise ValueError("Selecione de 1 a 40 apps diferentes por lote.")
    cmds = [(catalog()[k]["content"], command(data["engine"], data["op"], k)) for k in keys]
    results = []
    for name, args in cmds:
        try:
            code, msg = execute(args)
            status = "Concluído" if not code else f"Código {code} • {msg}"
        except (OSError, subprocess.TimeoutExpired) as exc:
            status = f"Não confirmado • {exc}"
        results.append([name, status])
        try:
            core._record(name, data["op"], status)
        except OSError:
            pass
    return results


def installed(engine):
    exe = manager(engine)
    if not exe:
        raise ValueError("Gerenciador não encontrado.")
    if engine == "winget":
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)/"inventory.json"
            code, msg = execute([exe, "export", "-o", str(output), "--disable-interactivity"], 120)
            if not output.exists():
                raise ValueError(msg or "WinGet indisponível. Confira as fontes e os termos no Windows.")
            raw = json.loads(output.read_text(encoding="utf-8-sig"))
            ids = {p["PackageIdentifier"].lower() for s in raw["Sources"] for p in s["Packages"]}
    else:
        p = subprocess.run([exe, "list", "--limit-output"], capture_output=True, text=True,
                           errors="replace", timeout=60, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        ids = {r.partition("|")[0].lower() for r in p.stdout.splitlines() if "|" in r}
    return [k for k,v in catalog().items() if v[engine] and v[engine].lower() in ids]


PANELS = {
    "Painel de Controle": "control.exe", "Gerenciamento do computador": "compmgmt.msc",
    "Conexões de rede e DNS": "ncpa.cpl", "Opções de energia": "powercfg.cpl",
    "Impressoras": "ms-settings:printers", "Região": "intl.cpl",
    "Proteção do sistema": "SystemPropertiesProtection.exe", "Som": "mmsys.cpl",
    "Propriedades do sistema": "sysdm.cpl", "Data e hora": "timedate.cpl",
    "Recursos opcionais": "OptionalFeatures.exe", "Limpeza de disco": "cleanmgr.exe",
    "Windows Update": "ms-settings:windowsupdate", "Histórico de atualizações": "ms-settings:windowsupdate-history",
    "Opções de atualização": "ms-settings:windowsupdate-options", "Solucionar problemas": "ms-settings:troubleshoot",
    "Redefinição de rede": "ms-settings:network-status", "Serviços": "services.msc",
    "Agendador de tarefas": "taskschd.msc", "Privacidade e localização": "ms-settings:privacy-location",
    "Diagnóstico e comentários": "ms-settings:privacy-feedback", "Aplicativos padrão": "ms-settings:defaultapps",
    "Recuperação": "ms-settings:recovery", "Notificações": "ms-settings:notifications",
    "Armazenamento": "ms-settings:storagesense", "Rede sem fio": "ms-settings:network-wifi",
    "Configurações de jogos": "ms-settings:gaming-gamemode", "Área de trabalho": "ms-settings:personalization",
    "Apps instalados": "ms-settings:appsfeatures", "Memória e desempenho": "SystemPropertiesPerformance.exe",
    "Histórico de atividades": "ms-settings:privacy-activityhistory",
    "WinGet na Store": "ms-windows-store://pdp/?ProductId=9NBLGGH4NNS1",
    "O&O ShutUp10++ oficial": "https://www.oo-software.com/en/shutup10",
    "PowerShell 7 oficial": "https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows",
    "Windows 11 oficial": "https://www.microsoft.com/software-download/windows11",
    "Instalação do ADK": "https://learn.microsoft.com/windows-hardware/get-started/adk-install",
    "Chocolatey oficial": "https://chocolatey.org/install",
    "Apps de inicialização": "ms-settings:startupapps",
    "Reparo do Adobe Creative Cloud": "https://helpx.adobe.com/creative-cloud/kb/cc-cleaner-tool-installation-problems.html",
}


def open_panel(name):
    target = PANELS[name]
    os.startfile(target if ":" in target else str(SYSTEM / target))
    return "Solicitação enviada ao Windows."


FEATURES = {
    ".NET Framework 3.5 e 4.x": ["NetFx3", "NetFx4-AdvSrvs"],
    "Hyper-V": ["Microsoft-Hyper-V-All", "HypervisorPlatform"],
    "Componentes multimídia legados": ["WindowsMediaPlayer", "MediaPlayback", "LegacyComponents", "DirectPlay"],
    "WSL e plataforma virtual": ["Microsoft-Windows-Subsystem-Linux", "VirtualMachinePlatform"],
    "Cliente NFS": ["ServicesForNFS-ClientOnly", "ClientForNFS-Infrastructure", "NFS-Administration"],
    "Windows Sandbox": ["Containers-DisposableClientVM"],
}
ADMIN = {
    "Hibernar ao fechar a tampa na bateria": "powercfg.exe /hibernate on; if ($LASTEXITCODE -eq 0) { powercfg.exe /setdcvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 2 }; if ($LASTEXITCODE -eq 0) { powercfg.exe /setactive SCHEME_CURRENT }",
    "Suspender ao fechar a tampa na bateria": "powercfg.exe /setdcvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 1; if ($LASTEXITCODE -eq 0) { powercfg.exe /setactive SCHEME_CURRENT }",
    "Criar ponto de restauração": "Checkpoint-Computer -Description 'SK Optimizer' -RestorePointType MODIFY_SETTINGS -WarningAction Stop",
    "Verificar integridade do Windows": "dism.exe /Online /Cleanup-Image /ScanHealth",
    "Reparar Windows com DISM e SFC": "dism.exe /Online /Cleanup-Image /RestoreHealth; if ($LASTEXITCODE -eq 0) { sfc.exe /scannow }",
    "Verificar arquivos com SFC": "sfc.exe /verifyonly",
    "Limpar cache DNS": "ipconfig.exe /flushdns",
    "Reparar cache do Windows Update": r"""$names='wuauserv','bits'
$running=@(Get-Service -Name $names | Where-Object Status -eq 'Running')
try {
    Stop-Service -Name $names -ErrorAction Stop
    $cache=Join-Path $env:SystemRoot 'SoftwareDistribution\Download'
    if(Test-Path -LiteralPath $cache){Rename-Item -LiteralPath $cache -NewName ('Download.SK-'+[guid]::NewGuid().ToString('N'))}
} finally {foreach($svc in $running){Start-Service -Name $svc.Name}}""",
    "Ativar hibernação completa": "powercfg.exe /hibernate on; if ($LASTEXITCODE -eq 0) { powercfg.exe /hibernate /type full }",
    "Desativar hibernação": "powercfg.exe /hibernate off",
    "Ativar backup periódico do Registro": r"New-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Configuration Manager' -Name EnablePeriodicBackup -PropertyType DWord -Value 1 -Force | Out-Null",
    "Ativar menu de recuperação clássico": "bcdedit.exe /set '{current}' bootmenupolicy legacy",
    "Voltar ao menu de recuperação padrão": "bcdedit.exe /set '{current}' bootmenupolicy standard",
    "Usar UTC no relógio do hardware": r"New-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\TimeZoneInformation' -Name RealTimeIsUniversal -PropertyType DWord -Value 1 -Force | Out-Null",
    "Usar horário local no hardware": r"Remove-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\TimeZoneInformation' -Name RealTimeIsUniversal -ErrorAction SilentlyContinue",
}
# Static pairs only. Save each original DWORD or its absence before modifying it.
MACHINE = {
    "Mensagens detalhadas de entrada": (r"HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", {"VerboseStatus": 1}),
    "Detalhes da tela azul": (r"HKLM:\SYSTEM\CurrentControlSet\Control\CrashControl", {"DisplayParameters": 1, "DisableEmoticon": 1}),
    "Desativar sobreposição MPO": (r"HKLM:\SOFTWARE\Microsoft\Windows\Dwm", {"OverlayTestMode": 5}),
    "Limitar histórico de atividades": (r"HKLM:\SOFTWARE\Policies\Microsoft\Windows\System", {"EnableActivityFeed": 0, "PublishUserActivities": 0, "UploadUserActivities": 0}),
    "Desligar gravação de instantâneos do Recall": (r"HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsAI", {"DisableAIDataAnalysis": 1}),
    "Reduzir experiências de consumidor": (r"HKLM:\SOFTWARE\Policies\Microsoft\Windows\CloudContent", {"DisableWindowsConsumerFeatures": 1}),
}
for title, (subkey, values) in MACHINE.items():
    backup = r"HKLM:\SOFTWARE\SKOptimizer\Backup"
    setup = f"$path='{subkey}';$bak='{backup}';"
    apply = setup + "if(!(Test-Path $path)){New-Item $path -Force | Out-Null};if(!(Test-Path $bak)){New-Item $bak -Force | Out-Null};"
    restore = setup
    for name, value in values.items():
        apply += (f"$name='{name}';"
                  "if($null -eq (Get-ItemPropertyValue $bak -Name $name -ErrorAction SilentlyContinue)){"
                  "$old=Get-ItemPropertyValue $path -Name $name -ErrorAction SilentlyContinue;"
                  "if($null -eq $old){$old='absent'}elseif((Get-Item $path).GetValueKind($name) -ne 'DWord'){throw 'Tipo inesperado'};"
                  "New-ItemProperty $bak -Name $name -Value ([string]$old) -PropertyType String | Out-Null};"
                  f"New-ItemProperty $path -Name $name -Value {value} -PropertyType DWord -Force | Out-Null;")
        restore += (f"$name='{name}';$old=Get-ItemPropertyValue $bak -Name $name;"
                    "if($old -eq 'absent'){if($name -in (Get-Item $path).Property){Remove-ItemProperty $path -Name $name}}"
                    "else{New-ItemProperty $path -Name $name -Value ([int]$old) -PropertyType DWord -Force | Out-Null};"
                    "Remove-ItemProperty $bak -Name $name;")
    ADMIN[title] = apply
    ADMIN["Restaurar • " + title] = restore
for title, names in FEATURES.items():
    ADMIN["Ativar " + title] = ("Enable-WindowsOptionalFeature -Online -FeatureName " +
                               ",".join(names) + " -All -NoRestart | Out-Null")


def admin(name):
    import base64
    script = "$ErrorActionPreference='Stop';$global:LASTEXITCODE=0;\n" + ADMIN[name] + "\nexit $LASTEXITCODE"
    encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    launch = ("$ErrorActionPreference='Stop';$p=Start-Process -FilePath "
              "\"$PSHOME\\powershell.exe\" -ArgumentList '-NoProfile','-NonInteractive','-EncodedCommand','" +
              encoded + "' -Verb RunAs -Wait -PassThru;exit $p.ExitCode")
    code, detail = execute([str(PS), "-NoProfile", "-NonInteractive", "-Command", launch], 3600)
    if code not in (0, 3010):
        raise RuntimeError(f"Operação não concluída ({code}). {detail or 'Verifique sua edição e permissões do Windows.'}")
    core._record(name, "Windows", "Comando concluído")
    return "O Windows concluiu o comando. Verifique o resultado. Pode ser preciso reiniciar."


def ultimate(remove=False):
    path = core.APP_DIR / "power-sk.json"
    key = core._load_json(path, {}).get("guid")
    plans, current = core.power_plans()
    if remove:
        if not key or key not in {p["guid"] for p in plans}:
            raise ValueError("Nenhum plano criado pelo SK encontrado.")
        if current == key:
            raise ValueError("Selecione outro plano em Otimização antes de remover.")
        core._run_powercfg("/delete", key)
        core._save_json(path, {})
        return "Plano criado pelo SK removido."
    if key and key in {p["guid"] for p in plans}:
        return "O plano já existe. Selecione-o em Otimização."
    from uuid import uuid4
    guid = str(uuid4())
    core._run_powercfg("/duplicatescheme", "e9a42b02-d5df-448d-aa00-03f14749eb61", guid)
    core._save_json(path, {"guid": guid})
    core._run_powercfg("/changename", guid, "SK • Desempenho Supremo")
    return "Plano criado. Ative em Otimização se desejar. Pode aumentar o consumo e o calor."



def query_windows(script, params=None, timeout=90):
    p = subprocess.run([str(PS), "-NoProfile", "-NonInteractive", "-Command",
        "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);\n" + script],
        env={**os.environ, **(params or {})}, capture_output=True, encoding="utf8", errors="replace",
        timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW)
    if p.returncode:
        raise RuntimeError((p.stderr.strip() or "Consulta indisponível.").splitlines()[0][:240])
    return json.loads(p.stdout)


def inspect_windows(section):
    source = json.loads((DATA/"system.json").read_text(encoding="utf8"))
    if section == "services":
        import psutil
        observed = {}
        for svc in psutil.win_service_iter():
            try:
                observed[svc.name().lower()] = (svc.status(), svc.start_type())
            except (psutil.Error, OSError):
                continue
        return [[name, *observed.get(name.lower(), ("Não localizado", "—"))] for name in source["services"]]
    if section == "tasks":
        found = query_windows(r"""
$tasks = @{}
Get-ScheduledTask | ForEach-Object { $tasks[($_.TaskPath+$_.TaskName).TrimStart('\')] = [string]$_.State }
ConvertTo-Json -InputObject $tasks -Compress
""")
        return [[k, found.get(k, "Não localizada")] for k in source["tasks"]]
    if section == "updates":
        return query_windows(r"""
$search = (New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher()
$count = [Math]::Min(60,$search.GetTotalHistoryCount())
$rows = @()
if ($count -gt 0) {
  $rows = @($search.QueryHistory(0,$count) | ForEach-Object {
    [pscustomobject]@{ title=$_.Title; date=$_.Date.ToString('dd/MM/yyyy'); result=[int]$_.ResultCode }
  })
}
ConvertTo-Json -InputObject $rows -Compress
""")
    if section == "pending":
        return query_windows(r"""
$search = (New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher()
$search.Online=$false
$available=$search.Search("IsInstalled=0 and IsHidden=0 and Type='Software'")
$rows=@($available.Updates | ForEach-Object {
  [pscustomobject]@{title=$_.Title; severity=$_.MsrcSeverity; security=[bool](@($_.Categories | Where-Object {$_.CategoryID -eq '0fa1201d-4330-4fa8-8ae9-b877473b6441'}).Count)}
})
ConvertTo-Json -InputObject $rows -Compress
""", timeout=180)
    raise ValueError("Consulta desconhecida.")


def register_winget():
    code, msg = execute([str(PS), "-NoProfile", "-NonInteractive", "-Command",
        "$ErrorActionPreference='Stop'; Add-AppxPackage -RegisterByFamilyName -MainPackage Microsoft.DesktopAppInstaller_8wekyb3d8bbwe"])
    if code:
        raise RuntimeError(msg or "Abra o Instalador de Aplicativos na Store.")
    return "Registro solicitado. Verifique o WinGet ao reabrir a Central."
