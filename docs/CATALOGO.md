# SK Optimizer 0.3.0

## Pesquisa de interface e recuperação

Foram estudados os READMEs dos projetos abaixo. A adaptação usa preferências do usuário e cópias locais. Nenhum script desses projetos é executado pelo aplicativo.

- [TheRealJesusTheHacker/NitroCore](https://github.com/TheRealJesusTheHacker/NitroCore) — prévia do conjunto antes da execução.
- [Grokeador/SIGAME](https://github.com/Grokeador/SIGAME) — cópia por alteração e reversão agrupada.
- [dor2500/WinFlexSetupModern](https://github.com/dor2500/WinFlexSetupModern) — relatório de itens aplicados e ignorados.
- [NexAiTechCreator/windows-speedup-skill](https://github.com/NexAiTechCreator/windows-speedup-skill) — medição local com contexto de uso.
- [broisnees/fastwin](https://github.com/broisnees/fastwin) — recuperação mantida entre sessões.
- [marksong0917/win-setup-kit](https://github.com/marksong0917/win-setup-kit) — interrupção diante de falha ao salvar a recuperação.
- [hrishikeshdoom/Doom-Optimizer](https://github.com/hrishikeshdoom/Doom-Optimizer) — escolha manual por ajuste além do perfil rápido.

A [referência de configurações do Windows 11 da Microsoft](https://learn.microsoft.com/en-us/windows/apps/develop/settings/settings-windows-11) também foi consultada para as preferências de jogos, barra de tarefas e Iniciar. A presença de um valor no Registro não garante que a edição atual do Windows o utilize. A validação após escrita confirma os valores salvos. Para avaliar desempenho, compare medições sob a mesma carga.

## One Click

O botão aplica somente as preferências disponíveis da lista abaixo. Antes de escrever cada uma, salva o valor original e o identificador do lote. A operação interrompe em caso de erro e tenta recuperar o lote atual. Se houver interrupção ou bloqueio, confira a página Restauração. Repetir a operação não substitui cópias anteriores. Não use duas instâncias simultâneas.

- **Modo de Jogo** — Ativa as duas preferências do Modo de Jogo para este usuário do Windows.
- **Transparência do Windows** — Desativa efeitos de transparência na interface do Windows para este usuário.
- **Reduzir animações** — Desliga animações na barra de tarefas.
- **Minimizar sem animação** — Reduz transições de janelas.
- **Seleção sem transparência** — Simplifica o retângulo de seleção do Explorador.
- **Pular cálculo de tamanho nas dicas** — Reduz consultas em pastas volumosas.
- **Evitar reabrir pastas no login** — Não restaura as janelas anteriores do Explorador ao entrar.
- **Reduzir sugestões** — Oculta avisos de provedores de sincronização no Explorador.
- **Limitar dicas do Windows** — Desativa sugestões contextuais de uso.
- **Pular boas-vindas promocionais** — Reduz sugestões após atualizações.
- **Menos ofertas em Configurações** — Reduz conteúdo sugerido no aplicativo Configurações.
- **Pular sugestões de configuração** — Desativa lembretes para concluir a configuração da conta.

## 40 novas opções

As preferências de captura podem se sobrepor. Escolha ajustes individuais quando quiser continuar gravando clipes. O estado salvo permite voltar à escolha anterior.

### Efeitos leves

- **Minimizar sem animação** — Reduz transições de janelas. `MinAnimate` → `0`
- **Mover pelo contorno** — Mostra somente o contorno ao arrastar janelas. `DragFullWindows` → `0`
- **Menus mais rápidos** — Reduz a espera dos submenus clássicos para 150 ms. `MenuShowDelay` → `150`
- **Seleção sem transparência** — Simplifica o retângulo de seleção do Explorador. `ListviewAlphaSelect` → `0`
- **Remover sombras dos ícones** — Retira sombras de texto na área de trabalho. Pode reduzir o contraste. `ListviewShadow` → `0`
- **Ícones em vez de miniaturas** — Evita gerar prévias de fotos e vídeos nas pastas. `IconsOnly` → `1`
- **Desativar Aero Peek** — Desliga a visualização temporária da área de trabalho em sistemas compatíveis. `EnableAeroPeek` → `0`
- **Limitar prévias de documentos** — Desativa os manipuladores no painel de visualização do Explorador. `ShowPreviewHandlers` → `0`

### Captura leve

- **Parar gravação retroativa** — Dispensa a gravação contínua de momentos anteriores do jogo. `HistoricalCaptureEnabled` → `0`
- **Desativar captura da Game Bar** — Desliga a gravação integrada de jogos. Afeta clipes manuais. `AppCaptureEnabled` → `0`
- **Clipes sem áudio** — Dispensa a faixa de áudio nas gravações da Game Bar. `AudioCaptureEnabled` → `0`
- **Omitir cursor nos clipes** — Oculta o ponteiro nas gravações compatíveis. `CursorCaptureEnabled` → `0`
- **Capturar só o áudio do jogo** — Restringe a origem de áudio quando a gravação de som está habilitada. `AudioCaptureGameOnly` → `1`
- **Evitar abertura pelo controle** — O botão Xbox deixa de abrir a Game Bar. `UseNexusForGameBarEnabled` → `0`

### Explorador ágil

- **Ocultar dicas de arquivos** — Evita gerar detalhes ao passar o mouse. `ShowInfoTip` → `0`
- **Pular cálculo de tamanho nas dicas** — Reduz consultas em pastas volumosas. `FolderContentsInfoTip` → `0`
- **Sincronizar árvore de pastas** — Expande o painel lateral até a pasta atual. `NavPaneExpandToCurrentFolder` → `1`
- **Simplificar árvore lateral** — Oculta a opção de mostrar todas as pastas na navegação. `NavPaneShowAllFolders` → `0`
- **Ocultar unidades vazias** — Remove leitores sem mídia da lista de unidades. `HideDrivesWithNoMedia` → `1`
- **Evitar reabrir pastas no login** — Não restaura as janelas anteriores do Explorador ao entrar. `PersistBrowsers` → `0`
- **Mostrar barra de status** — Exibe contagem e detalhes da seleção no Explorador. `ShowStatusBar` → `1`
- **Separar processos de pastas** — Pode isolar falhas do Explorador, com maior consumo de RAM. `SeparateProcess` → `1`
- **Identificar arquivos compactados** — Usa cores para arquivos NTFS compactados ou criptografados. `ShowCompColor` → `1`
- **Avisar ao mesclar pastas** — Exibe conflitos ao copiar pastas com nomes iguais. `HideMergeConflicts` → `0`

### Foco na barra

- **Ocultar contadores** — Reduz distrações nos ícones da barra. `TaskbarBadges` → `0`
- **Evitar ícones piscando** — Desativa o destaque intermitente na barra do Windows 11. `TaskbarFlashing` → `0`
- **Recolher a pesquisa** — Libera espaço na barra. Win+S continua acessível. `SearchboxTaskbarMode` → `0`
- **Alinhar à esquerda** — Fixa a posição inicial dos ícones no Windows 11. `TaskbarAl` → `0`
- **Barra só na tela principal** — Oculta barras em monitores secundários. `MMTaskbarEnabled` → `0`
- **Relógio sem segundos** — Reduz atualizações visuais do relógio. `ShowSecondsInSystemClock` → `0`
- **Mais espaço para fixados** — Prioriza atalhos no Iniciar compatível com Windows 11 22H2. `Start_Layout` → `1`
- **Menos recomendações no Iniciar** — Reduz sugestões promocionais nas versões compatíveis. `Start_IrisRecommendations` → `0`

### Menos conteúdo sugerido

- **Evitar aplicativos sugeridos** — Recusa instalações silenciosas de conteúdo sugerido na conta. `SilentInstalledAppsEnabled` → `0`
- **Pular boas-vindas promocionais** — Reduz sugestões após atualizações. `SubscribedContent-310093Enabled` → `0`
- **Limitar dicas do Windows** — Desativa sugestões contextuais de uso. `SubscribedContent-338389Enabled` → `0`
- **Menos ofertas em Configurações** — Reduz conteúdo sugerido no aplicativo Configurações. `SubscribedContent-338393Enabled` → `0`
- **Tela de bloqueio sem dicas** — Oculta curiosidades e dicas na tela de bloqueio compatível. `RotatingLockScreenOverlayEnabled` → `0`
- **Não classificar apps por uso** — Limita o rastreamento de inicializações para personalizar o Iniciar. `Start_TrackProgs` → `0`
- **Recusar experiências personalizadas** — Desliga ofertas baseadas nos dados de diagnóstico. `TailoredExperiencesWithDiagnosticDataEnabled` → `0`
- **Pular sugestões de configuração** — Desativa lembretes para concluir a configuração da conta. `ScoobeSystemSettingEnabled` → `0`
