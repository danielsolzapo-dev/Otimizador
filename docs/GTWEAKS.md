# Central GTweaks • mapa da versão 0.4.0

Comparação dos 103 controles de ajustes, configuração e gerenciamento de aplicativos. São 42 funções diretas, 30 adaptações, 18 atalhos e 13 controles ausentes. A lista indica o que foi implementado. A disponibilidade de cada função depende da edição do Windows, das permissões e dos componentes instalados.

| Controle de origem | Tipo | Como funciona no SK |
|---|---|---|
| Disable Activity History | Adaptada | Histórico de atividades em Manutenção e histórico de documentos em Perfis. Não apaga histórico existente. |
| Disable Hibernation | Direta | Ativar ou desativar hibernação em Manutenção. |
| Set Hibernation as default (good for laptops) | Adaptada | Hibernar ao fechar a tampa na bateria. Não altera todos os tempos de espera. |
| Disable Location Tracking | Atalho | Windows → Privacidade e localização. |
| Set Services to Manual | Adaptada | Inspeção → Serviços. Consulta os 275 nomes e abre o gerenciador. Não aplica o lote global. |
| Brave Debloat | Adaptada | Perfil de políticas do Brave por usuário, conforme suporte do navegador. |
| Edge Debloat | Adaptada | Perfil de ofertas e sugestões do Edge. Não altera atualizações do navegador. |
| Disable ConsumerFeatures | Direta | Manutenção → Reduzir experiências de consumidor. |
| Disable Telemetry | Adaptada | Ajustes de feedback e sugestões, inspeção de tarefas e painel de diagnóstico. |
| Disable Wi-Fi Sense | Atalho | Abre preferências da rede sem fio. Não força políticas de Wi-Fi. |
| Disable Edge | Ausente | Não bloqueia a execução do Edge. O painel de aplicativos padrão permanece disponível. |
| Set Time to UTC (Dual Boot) | Direta | Manutenção → Usar UTC ou voltar ao horário local. |
| Remove Home from Explorer | Adaptada | Ocultar Início e abrir em Este Computador por usuário, sem excluir chaves globais. |
| Remove Gallery from explorer | Direta | Ocultar Galeria em versões compatíveis do Explorador. |
| Set Display for Performance | Adaptada | Ajustes visuais, jogos, barra, teclado e Desempenho máximo. |
| Remove ALL MS Store Apps - NOT RECOMMENDED | Adaptada | Seleção explícita de apps da Store em vez de apagar todos os pacotes. |
| Create Restore Point | Direta | Manutenção → Criar ponto de restauração, sujeito à proteção do sistema. |
| Enable End Task With Right Click | Direta | Perfis → Encerrar tarefa pela barra. |
| Change Windows Terminal default: PowerShell 5 -> PowerShell 7 | Adaptada | PowerShell disponível no catálogo. A troca do perfil padrão do Terminal não é automática. |
| Disable Powershell 7 Telemetry | Direta | Perfis → Recusar telemetria do PowerShell 7. |
| Disable Storage Sense | Direta | Perfis → Desligar Sensor de Armazenamento. |
| Disable Microsoft Copilot | Adaptada | Ocultar o botão e remover o aplicativo opcional quando instalado separadamente. |
| Disable Recall | Direta | Manutenção → Desligar gravação de instantâneos do Recall. Preserva as proteções do Windows. |
| Disable Intel MM (vPro LMS) | Ausente | Sem remoção ou bloqueio de componentes de gestão de firmware Intel. |
| Disable Windows Platform Binary Table (WPBT) | Ausente | Sem alterações de inicialização do firmware WPBT. |
| Remove OneDrive | Adaptada | Ocultar atalho. A desinstalação depende do gerenciador de pacotes ou da tela de aplicativos. |
| Block Razer Software Installs | Ausente | Não bloqueia drivers nem a instalação global de software de periféricos. |
| Disable Notification Tray/Calendar | Adaptada | Silenciar notificações e abrir o painel nativo. Não remove a central de calendário. |
| Adobe Debloat | Atalho | Link para o utilitário oficial da Adobe. Sem encerramento automático de serviços. |
| Adobe Network Block | Ausente | Sem bloqueio de rede dos aplicativos Adobe. |
| Set Classic Right-Click Menu  | Direta | Perfis → Menu de contexto clássico em versões compatíveis. |
| Run Disk Cleanup | Atalho | Windows → Limpeza de disco. |
| Delete Temporary Files | Direta | Limpeza permite escolher idade, tipo e arquivos. |
| Disable GameDVR | Direta | Perfis → DVR e captura de jogos. |
| Prefer IPv4 over IPv6 | Ausente | Sem mudança da prioridade IPv4/IPv6. |
| Disable Teredo | Ausente | Sem alteração global de Teredo. |
| Disable IPv6 | Ausente | Sem desligar a pilha IPv6. |
| Disable Background Apps | Direta | Perfis → Limitar apps em segundo plano, conforme suporte do Windows. |
| Disable Fullscreen Optimizations | Adaptada | Preferências de tela cheia e DVR. O efeito depende do jogo. |
| Dark Theme for Windows | Direta | Modo escuro do Windows em Perfis e tema do SK em Aparência. |
| Bing Search in Start Menu | Adaptada | Pesquisa local por política do usuário e retorno ao valor anterior. |
| NumLock on Startup | Direta | Num Lock ao entrar na conta atual. |
| Verbose Messages During Logon | Direta | Mensagens detalhadas de entrada em Manutenção. |
| Recommendations in Start Menu | Adaptada | Ajustes de recomendações, promoções e disposição dos fixados. |
| Remove Settings Home Page | Direta | Ocultar página inicial de Configurações em versões compatíveis. |
| Snap Window | Direta | Encaixe de janelas. |
| Snap Assist Flyout | Direta | Layouts ao maximizar. |
| Snap Assist Suggestion | Direta | Sugestões de encaixe. |
| Mouse Acceleration | Direta | Ponteiro sem aceleração e restauração anterior. |
| Sticky Keys | Adaptada | Controle do atalho de Teclas de Aderência. |
| New Outlook | Adaptada | Preferências para manter o Outlook clássico. Não instala outro cliente. |
| Disable Multiplane Overlay | Direta | Manutenção → Desativar sobreposição MPO e restaurar valor anterior. |
| Show Hidden Files | Direta | Mostrar arquivos ocultos sem revelar arquivos protegidos. |
| Show File Extensions | Direta | Mostrar extensões. |
| Search Button in Taskbar | Adaptada | Recolher pesquisa e restaurar configuração anterior. |
| Task View Button in Taskbar | Adaptada | Ocultar Visão de Tarefas e restaurar. |
| Widgets Button in Taskbar | Adaptada | Ocultar Widgets e restaurar. |
| Center Taskbar Items | Adaptada | Alinhar à esquerda e restaurar o alinhamento anterior. |
| Detailed BSoD | Direta | Manutenção → Detalhes da tela azul. |
| S3 Sleep | Ausente | Sem alteração forçada do estado S3 em hardware incompatível. |
| Run OO Shutup 10 | Atalho | Abre o site oficial do fabricante. Não executa binários externos. |
| DNS | Atalho | Abre Conexões de rede. Não aplica automaticamente os oito provedores DNS. |
| Add and Activate Ultimate Performance Profile | Adaptada | Criação do plano Supremo. Ativação separada em Otimização. |
| Remove Ultimate Performance Profile | Direta | Remoção exclusiva do plano criado pelo SK quando inativo. |
| Disable Explorer Automatic Folder Discovery | Adaptada | Modelo genérico de pasta sem apagar preferências salvas do Explorador. |
| Cross-Device Resume | Direta | Desativar retomada entre dispositivos e restaurar. |
| All .Net Framework (2,3,4) | Direta | Manutenção → .NET Framework 3.5 e 4.x. |
| HyperV Virtualization | Direta | Manutenção → Hyper-V e plataforma do hipervisor em edições compatíveis. |
| Legacy Media (WMP, DirectPlay) | Direta | Manutenção → Componentes multimídia legados. |
| Windows Subsystem for Linux | Direta | Manutenção → WSL e plataforma de máquina virtual. |
| NFS - Network File System | Adaptada | Recursos de cliente NFS sem scripts adicionais. |
| Enable Daily Registry Backup Task 12.30am | Adaptada | Backup periódico do Registro. Sem agendamento fixo às 00h30. |
| Enable Legacy F8 Boot Recovery | Direta | Ativar menu de recuperação clássico. |
| Disable Legacy F8 Boot Recovery | Direta | Voltar ao menu de recuperação padrão. |
| Windows Sandbox | Direta | Ativar Windows Sandbox quando a edição permitir. |
| Install Features | Adaptada | Recursos instalados por grupo, com confirmação individual. |
| Set Up Autologin | Ausente | Sem login automático nem armazenamento de senha. |
| Reset Windows Update | Adaptada | Reparo de cache de downloads com preservação da pasta antiga. |
| Reset Network | Atalho | Tela de status e redefinição de rede do Windows. |
| System Corruption Scan | Direta | Verificação e reparo com DISM e SFC. |
| WinGet Reinstall | Adaptada | Novo registro do instalador e acesso à Microsoft Store. |
| Remove Adobe Creative Cloud | Atalho | Página oficial do Adobe Creative Cloud Cleaner. |
| Control Panel | Atalho | Painel de Controle. |
| Computer Management | Atalho | Gerenciamento do computador. |
| Network Connections | Atalho | Conexões de rede. |
| Power Panel | Atalho | Opções de energia. |
| Printer Panel | Atalho | Impressoras. |
| Region | Atalho | Região. |
| Windows Restore | Atalho | Proteção do sistema. |
| Sound Settings | Atalho | Som. |
| System Properties | Atalho | Propriedades do sistema. |
| Time and Date | Atalho | Data e hora. |
| Install GTweaks PowerShell Profile | Ausente | Não instala código de inicialização no perfil do PowerShell. |
| Uninstall GTweaks PowerShell Profile | Ausente | Não altera perfis preexistentes do PowerShell. |
| Enable OpenSSH Server | Ausente | Não habilita acesso remoto SSH. |
| Install/Upgrade Applications | Direta | Instalar ou atualizar a seleção pelo gerenciador escolhido. |
| Uninstall Applications | Direta | Desinstalar por identificador de pacote com confirmação. |
| Upgrade all Applications | Adaptada | Atualiza aplicativos instalados reconhecidos no catálogo, após revisão. |
| Winget | Direta | WinGet quando disponível. |
| Chocolatey | Direta | Chocolatey quando instalado. |
| Clear Selection | Direta | Limpar seleção. |
| Get Installed | Direta | Detectar instalados pelo gerenciador. |
| Selected Apps: 0 | Direta | Filtrar e contar selecionados. |

A contagem não inclui aparência nem mídia ISO. A ferramenta de mídia permite calcular o SHA-256, montar e extrair a imagem, adicionar uma pasta de drivers, gerar uma ISO com o ADK instalado e copiar arquivos para uma unidade vazia. Não inclui o fluxo completo do MicroWin. Não formata unidades nem cria contas.

Os dados adaptados do catálogo seguem a [licença MIT original](../optimizer/gtdata/LICENSE.txt).
