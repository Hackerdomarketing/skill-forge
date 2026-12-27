# Skill Forge
<a name="english"></a>

[Leia em português (Brasil)](#pt-br) · [Installation](#installation) · [First use](#first-use) · [Download the package](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill)

**Turn a task you repeat in Claude Code into a skill you can hand to someone else.** Give Skill Forge a few real requests and one result you would approve. It drafts the instructions, tests them in fresh sessions and packages the skill for distribution.

One reason to test the handoff is easy to miss. In a [trial with three skills](#what-the-trial-shows-and-what-it-leaves-open), all nine decisions were right. Only five responses went straight into the receiving program. The other four needed formatting fixes.

## Installation

For a new installation, choose the package or Git. Both put the Forge in the [personal Claude Code catalog](https://code.claude.com/docs/en/skills). If you already have a copy, back it up and review local edits before updating.

- **Package** — [Download the ZIP-format .skill file](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill). Extract it in a temporary folder. Copy the enclosed `skill-forge` directory into `.claude/skills` in your home folder. Create the parent directories if needed. Skip the `git clone` line below.
- **Git** — With Git installed, run the entire block for your system.

Use Claude Code and Python 3.10 or later. The commands install [PyYAML](requirements.txt) for validation and packaging. Session comparisons require an authenticated Claude Code CLI and consume model usage.

**macOS and Linux**

```bash
git clone https://github.com/Hackerdomarketing/skill-forge.git "$HOME/.claude/skills/skill-forge"
cd "$HOME/.claude/skills/skill-forge"
python3 -m venv "$HOME/.claude/forge-python"
"$HOME/.claude/forge-python/bin/python" -m pip install -r requirements.txt
"$HOME/.claude/forge-python/bin/python" scripts/forge_validate.py .
```

**Windows PowerShell**

```powershell
git clone https://github.com/Hackerdomarketing/skill-forge.git "$HOME/.claude/skills/skill-forge"
Set-Location "$HOME/.claude/skills/skill-forge"
py -3 -m venv "$HOME/.claude/forge-python"
& "$HOME/.claude/forge-python/Scripts/python.exe" -m pip install -r requirements.txt
& "$HOME/.claude/forge-python/Scripts/python.exe" scripts/forge_validate.py .
```

The last command should exit successfully. The validator reports in Portuguese. A Git checkout can produce a warning about `.git`. Check that `SKILL.md` is directly inside `skill-forge`.

## First use

Open Claude Code and try this example with fictional support tickets.

> /skill-forge Create a support routing skill for my team. Credit the Support Team. “Card charged twice” goes to Billing, “Can't sign in” to Access, and “Page fails to load” to Engineering. Return just the team name. Test it on new examples before packaging.

Expect a draft named after the skill under **Documents → Skill Forge → rascunhos**. Ask to see the test input, the exact reply and which checks passed. For example, the approved reply to “Card charged twice” is just `Billing`. The final deliverable is a `.skill` file. The draft stays outside your active catalog.

## Skills that install hooks or code

> Adapt this reporting skill for a team on Windows, macOS and Linux. Show where each installation would write files and how you would prevent duplicate hooks.

The installer checks the operating system **on the destination machine** before making changes. User files go to the selected folder or the profile's Documents folder. Technical files stay where the host application expects them.

| System | Where the Forge looks for Documents |
|---|---|
| Windows | The current known folder, including OneDrive redirection |
| macOS | The user's Documents directory |
| Linux | The XDG configuration, with a local fallback if unconfigured |

The [portable installation guide](references/instalacao-portatil.md) covers existing installations, unsupported systems and testing. For developers, `--with-installer` adds a self-contained platform check and an installer template to a draft. The template can preview paths. You must implement and test the skill's actions before packaging it. A text-only skill needs no installer.

<details>
<summary>Optional installation with Estudador and Criador de Projetos</summary>

From a separate checkout, run `python3 scripts/instalar_skills.py --dry-run` or `py -3 scripts/instalar_skills.py --dry-run` in Windows PowerShell. This previews the paths without downloading anything. Remove `--dry-run` to install all three tools. This option requires Git and access to all three repositories. It uses the GitHub CLI if available.

The installer preserves the Forge workspace, backs up replaced versions and adds missing instructions to `~/.claude/CLAUDE.md`. A new Criador de Projetos checkout goes into `CRIADOR-DE-PROJETOS` under Documents. An existing checkout under `VSCODE` there can stay in place. A successful run ends with `Instalação concluída.`

</details>

## What using it looks like

Bring your own method or delegate the research. If you supply a conversation with several revisions, the Forge traces which decisions still apply. To update a skill, it saves the approved copy and checks the affected behavior. For new work it chooses a path based on complexity.

| Path | Work before the draft |
|---|---|
| Fast | Build directly from clear examples |
| Intermediate | Research the subject and prepare three study documents |
| Deep | Prepare nine study documents and extract a reusable process |

The [operating manual](SKILL.md) explains each path. The [evaluation guide](references/avaliacao.md) shows how to compare versions and separate sessions that ran from results that were graded.

## What the trial shows and what it leaves open

![First round of the transfer trial. Nine correct decisions, five outputs ready for the receiving program.](docs/ensaio-transferencia.png)

*The original chart shows correct decisions on top and directly usable outputs below. [Individual responses](examples/transferencia/respostas.json) · [Packages and trial design](examples/transferencia/README.md)*

Three skills built with revision `feb5882` were extracted and passed to fresh sessions. The receiving program required a single JSON value.

| Practice task | Correct decisions | Usable in round one | Usable without the skill |
|---|---:|---:|---:|
| Route support tickets | 3/3 | 3/3 | 0/3 |
| Reconcile inventory | 3/3 | 1/3 | 0/3 |
| Apply ticketing rules | 3/3 | 1/3 | 0/3 |

The four failures included extra formatting or explanations. On three new cases per revised skill, inventory reconciliation improved from 0/3 to 3/3 and ticketing from 2/3 to 3/3. This small trial used different tasks and fictional policies. It cannot rank the paths or establish the performance of today's installer.

## Documentation

| Included | What it does |
|---|---|
| [SKILL.md](SKILL.md) and [references](references/) | Instructions, [triage](references/guia-triage.md) and the [quality checklist](references/checklist-qualidade.md) |
| [Scripts](scripts/) and [templates](assets/) | Create drafts, inspect contents, validate and package the result |
| [Agents](agents/) and [test cases](evals/evals.json) | Support the grading, comparison and analysis of individual replies |
| [Repository examples](examples/transferencia/) | Earlier trial packages and responses, kept outside the distributed skill |

Your drafts, private workspaces and evaluation reports are separate from the [downloadable package](skill-forge.skill).

## License

[MIT](LICENSE) © 2026 Rafa Marks.

---

<a name="pt-br"></a>
# Skill Forge

[Read in English](#english) · [Instalação](#instalação) · [Primeiro uso](#primeiro-uso) · [Baixar o pacote](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill)

**Transforme uma tarefa que você repete no Claude Code em uma skill que outra pessoa pode usar.** Mostre à Skill Forge alguns pedidos reais e um resultado que você aprovaria. Ela prepara as instruções, testa a skill em novas conversas e gera o pacote para distribuição.

Um [ensaio com três skills](#o-que-o-ensaio-mostra-e-o-que-deixa-em-aberto) mostra por que vale a pena testar a entrega. As nove decisões estavam certas. Só cinco respostas entraram direto no programa que ia usá-las. As outras quatro precisaram de ajustes no formato.

## Instalação

Para uma instalação nova, escolha o pacote ou o Git. Os dois caminhos colocam a Forge no [catálogo pessoal do Claude Code](https://code.claude.com/docs/en/skills). Se já tiver uma cópia, faça um backup e confira as alterações locais antes de atualizar.

- **Pacote** — [Baixe o arquivo .skill em formato ZIP](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill). Extraia o conteúdo em uma pasta temporária. Copie a pasta `skill-forge` extraída para `.claude/skills` dentro da sua pasta de usuário. Se necessário, crie as pastas intermediárias. Pule a linha que começa com `git clone` abaixo.
- **Git** — Com o Git instalado, execute o bloco inteiro do seu sistema.

Use o Claude Code e o Python 3.10 ou superior. Os comandos instalam o [PyYAML](requirements.txt) para validar e empacotar skills. A comparação entre conversas exige login no Claude Code pelo terminal e consome a cota do modelo.

**macOS e Linux**

```bash
git clone https://github.com/Hackerdomarketing/skill-forge.git "$HOME/.claude/skills/skill-forge"
cd "$HOME/.claude/skills/skill-forge"
python3 -m venv "$HOME/.claude/forge-python"
"$HOME/.claude/forge-python/bin/python" -m pip install -r requirements.txt
"$HOME/.claude/forge-python/bin/python" scripts/forge_validate.py .
```

**Windows PowerShell**

```powershell
git clone https://github.com/Hackerdomarketing/skill-forge.git "$HOME/.claude/skills/skill-forge"
Set-Location "$HOME/.claude/skills/skill-forge"
py -3 -m venv "$HOME/.claude/forge-python"
& "$HOME/.claude/forge-python/Scripts/python.exe" -m pip install -r requirements.txt
& "$HOME/.claude/forge-python/Scripts/python.exe" scripts/forge_validate.py .
```

O último comando deve confirmar que a skill é válida. Se usou Git, pode aparecer um aviso sobre a pasta `.git`. Confira se o arquivo `SKILL.md` está diretamente dentro de `skill-forge`.

## Primeiro uso

Abra o Claude Code e experimente este pedido com chamados fictícios.

> /skill-forge Crie uma skill para encaminhar chamados. Assine como Equipe de Suporte. “Cobrança em dobro” vai para Financeiro, “Não consigo entrar” para Acesso e “Página não carrega” para Engenharia. Responda só com o nome da equipe. Teste com novos exemplos antes de empacotar.

Procure uma pasta com o nome da skill em **Documentos → Skill Forge → rascunhos**. Peça para ver a entrada de cada teste, a resposta exata e os critérios que passaram. Para “Cobrança em dobro”, por exemplo, a resposta aprovada é apenas `Financeiro`. A entrega final é um arquivo `.skill`. O rascunho fica fora do catálogo de skills ativas.

## Skills que instalam hooks ou código

> Adapte esta skill de relatórios para uma equipe que usa Windows, macOS e Linux. Mostre onde cada instalação vai gravar arquivos e como evitar hooks duplicados.

O instalador identifica o sistema operacional **no computador de destino** antes de fazer alterações. Os arquivos do usuário vão para a pasta escolhida ou para a pasta Documentos do perfil. Os arquivos técnicos ficam no local exigido pelo aplicativo.

| Sistema | Onde a Forge procura Documentos |
|---|---|
| Windows | Na pasta registrada pelo sistema, inclusive quando está no OneDrive |
| macOS | Na pasta Documents do usuário |
| Linux | Na configuração XDG ou em uma pasta local se essa configuração estiver ausente |

O [guia de instalação portátil](references/instalacao-portatil.md) cobre instalações anteriores, sistemas sem suporte e testes. Para quem desenvolve, a opção `--with-installer` inclui no rascunho um detector independente e um modelo de instalador. O modelo já simula os destinos. É preciso implementar e testar as ações da skill antes de empacotar. Uma skill só de texto dispensa instalador.

<details>
<summary>Instalação opcional com Estudador e Criador de Projetos</summary>

Em uma cópia separada do repositório, execute `python3 scripts/instalar_skills.py --dry-run` ou `py -3 scripts/instalar_skills.py --dry-run` no PowerShell do Windows. A simulação mostra os destinos sem baixar arquivos. Remova `--dry-run` para instalar as três ferramentas. Essa opção exige Git e acesso aos três repositórios. Se a ferramenta de terminal do GitHub estiver disponível, o instalador usa o comando `gh`.

O instalador preserva a pasta de trabalho da Forge, guarda cópias das versões substituídas e acrescenta as instruções ausentes ao `~/.claude/CLAUDE.md`. Uma nova cópia do Criador de Projetos vai para `CRIADOR-DE-PROJETOS` dentro de Documentos. Uma cópia que já esteja na subpasta `VSCODE` pode continuar lá. No fim, o instalador imprime `Instalação concluída.`

</details>

## Como é usar

Traga seu método ou delegue a pesquisa. Se você fornecer uma conversa com várias revisões, a Forge identifica quais decisões continuam valendo. Para editar uma skill, ela preserva a cópia aprovada e confere o que mudou. Para criar, escolhe o caminho pela complexidade.

| Caminho | Trabalho antes do rascunho |
|---|---|
| Rápido | Construção direta com exemplos claros |
| Intermediário | Pesquisa do assunto e preparação de três documentos de estudo |
| Profundo | Preparação de nove documentos de estudo e extração de um processo reutilizável |

O [manual da skill](SKILL.md) explica cada caminho. O [guia de avaliação](references/avaliacao.md) mostra como comparar versões e distinguir os testes que rodaram dos que já receberam nota.

## O que o ensaio mostra e o que deixa em aberto

![Primeira rodada do ensaio de transferência. Nove decisões corretas e cinco entregas prontas para uso.](docs/ensaio-transferencia.png)

*O gráfico original mostra as decisões corretas em cima e as entregas prontas para uso embaixo. [Respostas individuais](examples/transferencia/respostas.json) · [Pacotes e método do ensaio](examples/transferencia/README.md)*

Três skills criadas com a revisão `feb5882` foram extraídas dos pacotes e entregues a novas sessões. O programa de destino exigia um único valor em JSON.

| Tarefa de exercício | Decisões corretas | Entregas válidas na primeira rodada | Entregas válidas sem a skill |
|---|---:|---:|---:|
| Encaminhar chamados de suporte | 3/3 | 3/3 | 0/3 |
| Conciliar estoque | 3/3 | 1/3 | 0/3 |
| Aplicar regras de ingressos | 3/3 | 1/3 | 0/3 |

As quatro falhas incluíam marcações ou explicações extras. Em três novos casos por skill revisada, a conciliação de estoque passou de 0/3 para 3/3 e a aplicação das regras de ingressos passou de 2/3 para 3/3. O ensaio usou poucos casos, tarefas diferentes e regras fictícias. Ele não permite classificar os caminhos nem medir o instalador atual.

## Documentação

| O que vem no projeto | Para que serve |
|---|---|
| [SKILL.md](SKILL.md) e [referências](references/) | Instruções, [triagem](references/guia-triage.md) e [lista de conferência](references/checklist-qualidade.md) |
| [Programas](scripts/) e [modelos](assets/) | Criar rascunhos, conferir o conteúdo, validar e empacotar o resultado |
| [Agentes](agents/) e [casos de teste](evals/evals.json) | Apoiar a avaliação, a comparação e a análise de cada resposta |
| [Exemplos do repositório](examples/transferencia/) | Pacotes e respostas do ensaio anterior, mantidos fora da skill distribuída |

Os rascunhos, as pastas de trabalho privadas e os relatórios de avaliação ficam fora do [pacote para download](skill-forge.skill).

## Licença

[MIT](LICENSE) © 2026 Rafa Marks.
