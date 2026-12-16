"""Per-user Windows settings. Never execute commands from a profile."""
CURRENT = r"Software\Microsoft\Windows\CurrentVersion"
SHELL = CURRENT + r"\Explorer"
ADV = SHELL + r"\Advanced"
DESK = r"Control Panel\Desktop"
CONTENT = CURRENT + r"\ContentDeliveryManager"
CAPTURE = CURRENT + r"\GameDVR"
TASK = CURRENT + r"\Search"
GAME = r"Software\Microsoft\GameBar"

# title, effect, registry subkey, value name, target, minimum build (when applicable)
PACKS = {
    "Efeitos leves": {
        "minimize": ("Minimizar sem animação", "Reduz transições de janelas.", DESK+r"\WindowMetrics", "MinAnimate", "0"),
        "drag": ("Mover pelo contorno", "Mostra somente o contorno ao arrastar janelas.", DESK, "DragFullWindows", "0"),
        "menus": ("Menus mais rápidos", "Reduz a espera dos submenus clássicos para 150 ms.", DESK, "MenuShowDelay", "150"),
        "selection": ("Seleção sem transparência", "Simplifica o retângulo de seleção do Explorador.", ADV, "ListviewAlphaSelect", 0),
        "shadow": ("Remover sombras dos ícones", "Retira sombras de texto na área de trabalho. Pode reduzir o contraste.", ADV, "ListviewShadow", 0),
        "icons": ("Ícones em vez de miniaturas", "Evita gerar prévias de fotos e vídeos nas pastas.", ADV, "IconsOnly", 1),
        "peek": ("Desativar Aero Peek", "Desliga a visualização temporária da área de trabalho em sistemas compatíveis.", r"Software\Microsoft\Windows\DWM", "EnableAeroPeek", 0),
        "preview_handlers": ("Limitar prévias de documentos", "Desativa os manipuladores no painel de visualização do Explorador.", ADV, "ShowPreviewHandlers", 0),
    },
    "Captura leve": {
        "history_capture": ("Parar gravação retroativa", "Dispensa a gravação contínua de momentos anteriores do jogo.", CAPTURE, "HistoricalCaptureEnabled", 0),
        "capture": ("Desativar captura da Game Bar", "Desliga a gravação integrada de jogos. Afeta clipes manuais.", CAPTURE, "AppCaptureEnabled", 0),
        "capture_audio": ("Clipes sem áudio", "Dispensa a faixa de áudio nas gravações da Game Bar.", CAPTURE, "AudioCaptureEnabled", 0),
        "capture_cursor": ("Omitir cursor nos clipes", "Oculta o ponteiro nas gravações compatíveis.", CAPTURE, "CursorCaptureEnabled", 0),
        "game_audio": ("Capturar só o áudio do jogo", "Restringe a origem de áudio quando a gravação de som está habilitada.", CAPTURE, "AudioCaptureGameOnly", 1),
        "controller": ("Evitar abertura pelo controle", "O botão Xbox deixa de abrir a Game Bar.", GAME, "UseNexusForGameBarEnabled", 0),
    },
    "Explorador ágil": {
        "tips": ("Ocultar dicas de arquivos", "Evita gerar detalhes ao passar o mouse.", ADV, "ShowInfoTip", 0),
        "folder_size": ("Pular cálculo de tamanho nas dicas", "Reduz consultas em pastas volumosas.", ADV, "FolderContentsInfoTip", 0),
        "nav": ("Sincronizar árvore de pastas", "Expande o painel lateral até a pasta atual.", ADV, "NavPaneExpandToCurrentFolder", 1),
        "nav_clean": ("Simplificar árvore lateral", "Oculta a opção de mostrar todas as pastas na navegação.", ADV, "NavPaneShowAllFolders", 0),
        "drives": ("Ocultar unidades vazias", "Remove leitores sem mídia da lista de unidades.", ADV, "HideDrivesWithNoMedia", 1),
        "restart": ("Evitar reabrir pastas no login", "Não restaura as janelas anteriores do Explorador ao entrar.", ADV, "PersistBrowsers", 0),
        "status": ("Mostrar barra de status", "Exibe contagem e detalhes da seleção no Explorador.", ADV, "ShowStatusBar", 1),
        "launch": ("Separar processos de pastas", "Pode isolar falhas do Explorador, com maior consumo de RAM.", ADV, "SeparateProcess", 1),
        "compression": ("Identificar arquivos compactados", "Usa cores para arquivos NTFS compactados ou criptografados.", ADV, "ShowCompColor", 1),
        "conflicts": ("Avisar ao mesclar pastas", "Exibe conflitos ao copiar pastas com nomes iguais.", ADV, "HideMergeConflicts", 0),
    },
    "Foco na barra": {
        "badges": ("Ocultar contadores", "Reduz distrações nos ícones da barra.", ADV, "TaskbarBadges", 0),
        "flashing": ("Evitar ícones piscando", "Desativa o destaque intermitente na barra do Windows 11.", ADV, "TaskbarFlashing", 0, 22000),
        "search": ("Recolher a pesquisa", "Libera espaço na barra. Win+S continua acessível.", TASK, "SearchboxTaskbarMode", 0),
        "align": ("Alinhar à esquerda", "Fixa a posição inicial dos ícones no Windows 11.", ADV, "TaskbarAl", 0, 22000),
        "multibar": ("Barra só na tela principal", "Oculta barras em monitores secundários.", ADV, "MMTaskbarEnabled", 0),
        "seconds": ("Relógio sem segundos", "Reduz atualizações visuais do relógio.", ADV, "ShowSecondsInSystemClock", 0),
        "pins": ("Mais espaço para fixados", "Prioriza atalhos no Iniciar compatível com Windows 11 22H2.", ADV, "Start_Layout", 1, 22621),
        "start_ads": ("Menos recomendações no Iniciar", "Reduz sugestões promocionais nas versões compatíveis.", ADV, "Start_IrisRecommendations", 0, 22621),
    },
    "Menos conteúdo sugerido": {
        "silent": ("Evitar aplicativos sugeridos", "Recusa instalações silenciosas de conteúdo sugerido na conta.", CONTENT, "SilentInstalledAppsEnabled", 0),
        "welcome": ("Pular boas-vindas promocionais", "Reduz sugestões após atualizações.", CONTENT, "SubscribedContent-310093Enabled", 0),
        "tricks": ("Limitar dicas do Windows", "Desativa sugestões contextuais de uso.", CONTENT, "SubscribedContent-338389Enabled", 0),
        "settings_tips": ("Menos ofertas em Configurações", "Reduz conteúdo sugerido no aplicativo Configurações.", CONTENT, "SubscribedContent-338393Enabled", 0),
        "lock_tips": ("Tela de bloqueio sem dicas", "Oculta curiosidades e dicas na tela de bloqueio compatível.", CONTENT, "RotatingLockScreenOverlayEnabled", 0),
        "tracking": ("Não classificar apps por uso", "Limita o rastreamento de inicializações para personalizar o Iniciar.", ADV, "Start_TrackProgs", 0),
        "tailored": ("Recusar experiências personalizadas", "Desliga ofertas baseadas nos dados de diagnóstico.", r"Software\Microsoft\Windows\CurrentVersion\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", 0),
        "setup": ("Pular sugestões de configuração", "Desativa lembretes para concluir a configuração da conta.", CURRENT+r"\UserProfileEngagement", "ScoobeSystemSettingEnabled", 0),
    },
}

QUICK = ("game_mode", "transparency", "animations", "minimize", "selection",
         "folder_size", "restart", "suggestions", "tricks", "welcome", "settings_tips", "setup")

# Additional visual and recording tradeoffs belong only to the opt-in performance profile.
MAXIMUM = QUICK + ("drag", "menus", "icons", "peek", "preview_handlers", "history_capture",
                   "capture", "tips", "badges", "flashing", "seconds", "silent", "start_ads")
