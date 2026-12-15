# SK Optimizer

Otimizador nativo para Windows, independente do SK Rejoin. A versão inicial oferece diagnóstico local, ajustes reversíveis por usuário, inspeção da inicialização e prévia de arquivos temporários antigos.

## Requisitos

- Windows 10 ou 11
- Python 3.11 ou mais recente, com Tcl/Tk
- Não precisa ser executado como administrador

## Executar

```powershell
python main.py
```

## Baixar ou gerar o executável

O release do GitHub inclui `SKOptimizer.exe`, um aplicativo portátil para Windows que não exige Python instalado. Para gerar novamente o executável em Windows, instale Python 3.11+ e execute:

```powershell
python -m pip install -r requirements-build.txt
.\build_windows.ps1
```

O build cria `dist\SKOptimizer.exe` e uma cópia versionada pronta para anexar ao release.

## Escopo da versão inicial

- **Painel:** uso de CPU, memória, armazenamento, plano de energia e atividade recente.
- **Diagnóstico:** verificações somente de leitura para Windows, memória, espaço em disco e plano de energia.
- **Otimização:** ativa o Modo de Jogo, desativa transparência e permite selecionar um plano de energia já instalado. As alterações de Registro ficam em `HKCU`; o plano anterior é salvo para restauração.
- **Inicialização:** permite desativar e reativar entradas `Run` do usuário atual, com backup local; entradas do computador e pastas de inicialização ficam somente para consulta.
- **Limpeza:** mostra arquivos com mais de sete dias apenas na pasta temporária do usuário. A exclusão exige seleção e confirmação; pastas, links simbólicos e a pasta Windows não são tocados.
- **Restauração:** desfaz os ajustes de Registro e energia registrados pelo aplicativo.
- **Atualizações:** consulta o release estável do repositório fixo, baixa o executável correspondente e confere o SHA-256 informado pelo GitHub antes de substituir e reabrir o app.

Estado, histórico e arquivos temporários do atualizador ficam em `%LOCALAPPDATA%\SKOptimizer`. Ajustes são aplicados somente depois de uma ação explícita. O atualizador baixa somente o executável do release fixo e confere o tamanho e SHA-256 antes de substituir o arquivo atual. O app não desativa antivírus, Windows Update ou serviços de segurança e não usa limpador de RAM.

## Estrutura

- `main.py`: inicialização da interface.
- `optimizer/core.py`: coleta de informações, diagnóstico, ações locais, limpeza limitada e restauração.
- `optimizer/ui.py`: interface Tk nativa em português.

## Observação

Esta versão inicial não promete aumento de FPS. Ela mostra o que pode ser verificado localmente e mantém cada ajuste visível e reversível. Faça os primeiros testes em uma máquina virtual e crie um snapshot antes de testar mudanças no sistema.
