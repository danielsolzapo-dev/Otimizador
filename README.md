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

## Novidades da versão 0.2.0

[Notas da versão](docs/RELEASE-0.2.0.md) • [Referências e adaptações](docs/REFERENCIAS.md)

Em **Perfis**, carregue Jogos, Explorador, Privacidade, Minimalista ou Essencial. Use a coluna Usar ou a barra de espaço para editar a seleção. Só itens disponíveis entram no lote. Se outra aplicação mudar uma preferência salva, o estado é exibido como Divergente. Revise o backup antes de restaurar. A restauração recupera o valor anterior ao primeiro ajuste salvo pelo SK. Os perfis são listas de preferências permitidas e não contêm comandos.

Em **Comparar**, fixe uma referência, repita a medição com carga semelhante e exporte o diagnóstico se quiser. A referência fica na memória até fechar o app. Os relatórios incluem informações do sistema e o nome do plano de energia. Revise antes de compartilhar. A lista **Programas** consulta entradas registradas de desinstalação e não remove software.

A limpeza permite escolher a idade mínima. A lista apresenta até 2.000 arquivos elegíveis maiores. Os filtros são aplicados sobre essa lista. Excluir é permanente. Ajustes do Explorador podem exigir novo login e dependem da versão e das políticas do Windows.

### Diagnóstico sem interface

Em uma pasta com permissão de escrita, use um nome de saída novo. Os comandos só consultam o sistema.

```powershell
python main.py --report diagnostico.json
python main.py --preview perfil-sk.json --report previa.json
python -m unittest discover -s tests -v
```

O executável aceita os mesmos argumentos. O backup é local por usuário e não substitui um ponto de restauração completo.
