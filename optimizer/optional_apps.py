"""Review a fixed list of optional Microsoft Store apps for this user only."""
import json
import os
from pathlib import Path
import subprocess
from . import core

APPS = {
    "Microsoft.BingNews": "Notícias",
    "Microsoft.BingWeather": "Clima",
    "Microsoft.BingSports": "Esportes",
    "Microsoft.BingFinance": "Finanças",
    "Microsoft.MicrosoftSolitaireCollection": "Solitaire Collection",
    "Microsoft.WindowsFeedbackHub": "Hub de Feedback",
    "Microsoft.MicrosoftOfficeHub": "Microsoft 365 (aplicativo central)",
    "Microsoft.Getstarted": "Dicas",
    "Microsoft.YourPhone": "Vincular ao Celular",
    "Microsoft.People": "Pessoas",
    "Microsoft.SkypeApp": "Skype",
    "Microsoft.Microsoft3DViewer": "Visualizador 3D",
    "Microsoft.MSPaint": "Paint 3D",
    "Microsoft.WindowsMaps": "Mapas",
    "Microsoft.PowerAutomateDesktop": "Power Automate Desktop",
    "Microsoft.Todos": "Microsoft To Do",
    "Microsoft.ZuneMusic": "Media Player",
    "Microsoft.ZuneVideo": "Filmes e TV",
    "Microsoft.GamingApp": "Xbox (aplicativo de jogos e Game Pass)",
    "Clipchamp.Clipchamp": "Clipchamp",
    "MSTeams": "Microsoft Teams",
    "Microsoft.BingTranslator": "Tradutor",
    "Microsoft.BingFoodAndDrink": "Gastronomia",
    "Microsoft.BingHealthAndFitness": "Saúde e Bem-estar",
    "Microsoft.BingTravel": "Viagens",
    "Microsoft.GetHelp": "Obter Ajuda",
    "Microsoft.Messaging": "Mensagens",
    "Microsoft.NetworkSpeedTest": "Teste de velocidade",
    "Microsoft.News": "Microsoft News",
    "Microsoft.Office.Lens": "Office Lens",
    "Microsoft.Office.Sway": "Office Sway",
    "Microsoft.Office.OneNote": "OneNote para Windows",
    "Microsoft.OneConnect": "Planos de dados móveis",
    "Microsoft.Print3D": "Print 3D",
    "Microsoft.Whiteboard": "Whiteboard",
    "Microsoft.WindowsAlarms": "Relógio e Alarmes",
    "Microsoft.WindowsCommunicationsApps": "Email e Calendário",
    "Microsoft.WindowsSoundRecorder": "Gravador de Som",
    "Microsoft.ScreenSketch": "Ferramenta de Captura",
    "Microsoft.MixedReality.Portal": "Portal de Realidade Misturada",
    "Microsoft.MinecraftUWP": "Minecraft para Windows (pode apagar mundos locais)",
    "Microsoft.Copilot": "Microsoft Copilot",
    "Microsoft.LinkedIn": "LinkedIn",
    "Netflix": "Netflix",
    "AdobeSystemsIncorporated.AdobePhotoshopExpress": "Adobe Photoshop Express",
    "Duolingo-LearnLanguagesforFree": "Duolingo",
    "PandoraMediaInc.29680B314EFC2": "Pandora",
    "king.com.CandyCrushSaga": "Candy Crush Saga",
    "king.com.CandyCrushSodaSaga": "Candy Crush Soda Saga",
    "SpotifyAB.SpotifyMusic": "Spotify",
    "Facebook.Facebook": "Facebook",
    "Twitter.Twitter": "Twitter",
}

# Use inbox Windows PowerShell for Appx. Package IDs are passed as data, never as code.
_HEADER = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
function Eligible {
    param($pkg)
    return ($pkg.NonRemovable -eq $false -and $pkg.IsFramework -eq $false -and
        -not $pkg.IsResourcePackage -and -not $pkg.IsDevelopmentMode -and
        -not $pkg.IsPartiallyStaged -and $pkg.SignatureKind -eq 'Store')
}
"""
_LIST = r"""
$names = $env:SK_OPTIONAL_NAMES | ConvertFrom-Json
$rows = @(Get-AppxPackage -PackageTypeFilter Main | Where-Object {
    $names -contains $_.Name -and (Eligible $_)
} | Select-Object Name,PackageFullName)
ConvertTo-Json -InputObject $rows -Compress
"""
_REMOVE = r"""
$name = $env:SK_OPTIONAL_NAME
$full = $env:SK_OPTIONAL_FULL
$matchesNow = @(Get-AppxPackage -PackageTypeFilter Main -Name $name | Where-Object {
    $_.Name -eq $name -and $_.PackageFullName -eq $full -and (Eligible $_)
})
if ($matchesNow.Count -ne 1) { throw 'O pacote mudou. Atualize a lista.' }
Remove-AppxPackage -Package $matchesNow[0].PackageFullName -ErrorAction Stop
if (Get-AppxPackage -PackageTypeFilter Main -Name $name) { throw 'O aplicativo ainda esta instalado.' }
"""


def _powershell(script, **params):
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    proc = subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-Command", _HEADER + script],
                          env={**os.environ, **params}, capture_output=True, encoding="utf-8",
                          errors="replace", timeout=90, creationflags=subprocess.CREATE_NO_WINDOW)
    if proc.returncode:
        raise RuntimeError((proc.stderr.strip() or "Operação recusada pelo Windows.").splitlines()[0][:230])
    return proc.stdout.strip()


def inventory():
    rows = json.loads(_powershell(_LIST, SK_OPTIONAL_NAMES=json.dumps(list(APPS))))
    return {row["Name"]: row["PackageFullName"] for row in rows if row["Name"] in APPS
            and row["PackageFullName"].startswith(row["Name"] + "_")}


def remove(requested, reviewed):
    if (not isinstance(requested, list) or not requested or
            any(not isinstance(k, str) or k not in APPS or k not in reviewed for k in requested)
            or len(set(requested)) != len(requested)):
        raise ValueError("Seleção inválida. Revise os aplicativos instalados.")
    current = inventory()
    if any(current.get(k) != reviewed[k] for k in requested):
        raise ValueError("A lista mudou. Consulte os aplicativos novamente.")
    results = []
    for key in requested:
        try:
            _powershell(_REMOVE, SK_OPTIONAL_NAME=key, SK_OPTIONAL_FULL=reviewed[key])
            status = "Removido"
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            status = "Não confirmado. Atualize a lista." if isinstance(exc, subprocess.TimeoutExpired) else str(exc)
        results.append([APPS[key], status])
        try:
            core._record(APPS[key], "Remoção de app", status)
        except OSError:
            results.append(["Histórico", "Não foi possível gravar o resultado."])
    return results
