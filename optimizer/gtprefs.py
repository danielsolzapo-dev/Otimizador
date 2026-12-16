"""Reviewed user-only equivalents for GTweaks switches."""
from .catalog import ADV, SHELL, CURRENT, DESK, CONTENT

POLICY = r"Software\Policies\Microsoft\Windows"
PERSONAL = CURRENT + r"\Themes\Personalize"
MOUSE = r"Control Panel\Mouse"
GAME = r"System\GameConfigStore"
BRAVE = r"Software\Policies\BraveSoftware\Brave"
EDGE = r"Software\Policies\Microsoft\Edge"
OFFICE = r"Software\Microsoft\Office\16.0\Outlook"


def add(tweaks, groups):
    def option(group, name, title, help_text, *values, build=10240):
        key = "gt_" + name
        groups.setdefault(group, []).append(key)
        tweaks[key] = dict(title=title, description=help_text, values=list(values), minimum=build)

    g = "GT • Área de trabalho"
    option(g, "dark", "Modo escuro do Windows", "Usa tema escuro nos aplicativos e no sistema.",
           (PERSONAL, "AppsUseLightTheme", 0), (PERSONAL, "SystemUsesLightTheme", 0))
    option(g, "taskend", "Encerrar tarefa pela barra", "Mostra a opção no menu do ícone em versões compatíveis.",
           (ADV+r"\TaskbarDeveloperSettings", "TaskbarEndTask", 1), build=22621)
    option(g, "hidden", "Mostrar arquivos ocultos", "Preserva a proteção de arquivos do sistema.", (ADV, "Hidden", 1))
    option(g, "widgets", "Ocultar Widgets", "Libera espaço na barra.", (ADV, "TaskbarDa", 0), build=22000)
    option(g, "chat", "Ocultar Chat", "Afeta edições com o botão Chat na barra.", (ADV, "TaskbarMn", 0), build=22000)
    option(g, "snap", "Encaixe de janelas", "Permite arrastar janelas até as bordas da tela.",
           (DESK, "WindowArrangementActive", "1"))
    option(g, "snapfly", "Layouts ao maximizar", "Mostra layouts no botão de maximizar.",
           (ADV, "EnableSnapAssistFlyout", 1), build=22000)
    option(g, "snaptips", "Sugestões de encaixe", "Oferece outras janelas após encaixar a primeira.", (ADV, "SnapAssist", 1))
    option(g, "oldmenu", "Menu de contexto clássico", "Pode exigir novo login. Dependente da versão do Explorador.",
           (r"Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32", "", ""), build=22000)
    option(g, "notify", "Silenciar notificações de apps", "Pode ocultar avisos importantes dos aplicativos.",
           (CURRENT+r"\PushNotifications", "ToastEnabled", 0))
    option(g, "storage", "Desligar Sensor de Armazenamento", "Interrompe a limpeza automática para esta conta.",
           (CURRENT+r"\StorageSense\Parameters\StoragePolicy", "01", 0))
    option(g, "resume", "Desativar retomada entre dispositivos", "Desliga sugestões para continuar em outro dispositivo.",
           (CURRENT+r"\CrossDeviceResume\Configuration", "IsResumeAllowed", 0), build=26100)
    option(g, "copilot", "Ocultar atalho do Copilot", "Disponível em versões com o botão integrado.",
           (ADV, "ShowCopilotButton", 0), build=22621)
    option(g, "feeds", "Ocultar Notícias e Interesses", "Para a barra do Windows 10.",
           (CURRENT+r"\Feeds", "ShellFeedsTaskbarViewMode", 2))
    tweaks["gt_feeds"]["maximum"] = 21999

    g = "GT • Entrada e jogos"
    option(g, "mouse", "Ponteiro sem aceleração", "Usa movimento linear do mouse.",
           (MOUSE, "MouseSpeed", "0"), (MOUSE, "MouseThreshold1", "0"), (MOUSE, "MouseThreshold2", "0"))
    option(g, "num", "Num Lock ao entrar", "Ativa o teclado numérico para a conta atual.",
           (r"Control Panel\Keyboard", "InitialKeyboardIndicators", "2"))
    option(g, "keyboard", "Menor atraso de repetição", "O teclado repete mais cedo ao segurar uma tecla.",
           (r"Control Panel\Keyboard", "KeyboardDelay", "0"))
    option(g, "sticky", "Desligar atalho de Teclas de Aderência", "Altera a preferência de acessibilidade do Shift repetido.",
           (r"Control Panel\Accessibility\StickyKeys", "Flags", "506"))
    option(g, "dvr", "Desligar DVR do usuário", "Pode impedir a gravação de clipes de jogos.",
           (GAME, "GameDVR_Enabled", 0))
    option(g, "fso", "Preferir tela cheia clássica", "O resultado depende da versão do jogo e do Windows.",
           (GAME, "GameDVR_FSEBehavior", 2), (GAME, "GameDVR_HonorUserFSEBehaviorMode", 1),
           (GAME, "GameDVR_DXGIHonorFSEWindowsCompatible", 1))

    g = "GT • Preferências de conteúdo"
    option(g, "background", "Limitar apps em segundo plano", "Aplicativos da Loja podem perder sincronização e alertas.",
           (CURRENT+r"\BackgroundAccessApplications", "GlobalUserDisabled", 1))
    option(g, "websearch", "Preferir pesquisa local", "Remove sugestões da Web na pesquisa compatível.",
           (POLICY+r"\Explorer", "DisableSearchBoxSuggestions", 1))
    option(g, "psdata", "Recusar telemetria do PowerShell 7", "Vale para novas sessões do PowerShell 7.",
           ("Environment", "POWERSHELL_TELEMETRY_OPTOUT", "1"))
    option(g, "outlook", "Manter Outlook clássico", "Solicita que o Office não migre automaticamente para o novo Outlook.",
           (r"Software\Policies\Microsoft\Office\16.0\Outlook\Options\General", "DoNewOutlookAutoMigration", 0),
           (OFFICE+r"\Preferences", "UseNewOutlook", 0))
    option(g, "content", "Limitar conteúdo patrocinado", "Reduz a entrega de aplicativos recomendados.",
           (CONTENT, "ContentDeliveryAllowed", 0), (CONTENT, "PreInstalledAppsEnabled", 0),
           (CONTENT, "OemPreInstalledAppsEnabled", 0))
    option(g, "start", "Ocultar sugestões no Iniciar", "Reduz sugestões do painel e apps sugeridos.",
           (CONTENT, "SystemPaneSuggestionsEnabled", 0), (CONTENT, "SubscribedContent-338388Enabled", 0))
    option(g, "feedback", "Reduzir pedidos de feedback", "Limita convites de avaliação da experiência do Windows.",
           (r"Software\Microsoft\Siuf\Rules", "NumberOfSIUFInPeriod", 0))
    option(g, "history", "Limitar histórico de documentos", "Evita guardar itens recentes nas listas de atalhos do Iniciar e da barra.",
           (ADV, "Start_TrackDocs", 0))
    option(g, "brave", "Simplificar o Brave", "Políticas por usuário para ocultar Rewards, Wallet, VPN e IA. O navegador pode indicar gerenciamento.",
           *[(BRAVE, k, v) for k,v in (("BraveRewardsDisabled",1),("BraveWalletDisabled",1),
                                      ("BraveVPNDisabled",1),("BraveAIChatEnabled",0))])
    option(g, "edge", "Reduzir promoções do Edge", "Desliga ofertas, compras e sugestões em edições compatíveis. Pode indicar gerenciamento.",
           *[(EDGE, k, 0) for k in ("EdgeShoppingAssistantEnabled", "PersonalizationReportingEnabled",
                                   "ShowRecommendationsEnabled", "ShowMicrosoftRewards",
                                   "MicrosoftEdgeInsiderPromotionEnabled", "WebWidgetAllowed")])
    option(g, "onedrive", "Ocultar OneDrive no Explorador", "Remove o atalho do painel lateral sem excluir dados ou parar a sincronização.",
           (r"Software\Classes\CLSID\{018D5C66-4533-4307-9B53-224DE2ED1FE6}", "System.IsPinnedToNameSpaceTree", 0))
    option(g, "gallery", "Ocultar Galeria", "Oculta o atalho da Galeria no Explorador em versões compatíveis.",
           (r"Software\Classes\CLSID\{e88865ea-0e1c-4e20-9aa6-edcd0212c87c}", "System.IsPinnedToNameSpaceTree", 0), build=22621)
    g = "GT • Área de trabalho"
    option(g, "home", "Ocultar Início do Explorador", "Solicita a remoção do atalho Início no painel lateral do Windows 11.",
           (r"Software\Classes\CLSID\{f874310e-b6b7-47dc-bc84-b9e6b38f5903}", "System.IsPinnedToNameSpaceTree", 0), build=22000)
    option(g, "settings", "Ocultar página inicial de Configurações", "Abre Configurações sem a seção Início em edições compatíveis.",
           (CURRENT+r"\Policies\Explorer", "SettingsPageVisibility", "hide:home"), build=22621)
    option(g, "folder", "Usar modelo genérico nas pastas", "Limita detecção de tipo em pastas novas sem apagar visualizações já salvas.",
           (r"Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\Bags\AllFolders\Shell", "FolderType", "NotSpecified"))
    option(g, "effects", "Efeitos visuais personalizados", "Habilita o modo de personalização em Opções de Desempenho.",
           (SHELL+r"\VisualEffects", "VisualFXSetting", 3))
    groups["GT • Mínimo"] = ["gt_content", "gt_start", "gt_feedback", "suggestions", "gt_folder"]
    groups["GT • Padrão"] = groups["GT • Mínimo"] + [
        "gt_psdata", "gt_taskend", "gt_dvr", "gt_background", "silent", "welcome",
        "tricks", "settings_tips", "tailored", "setup", "history_capture"]
