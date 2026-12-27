<a name="skill-forge"></a>
<h1 align="center">
  <img src="docs/forja-en.jpg" alt="SKILL FORGE — YOUR ENTIRE WORKFLOW. ONE SKILL. A press forges several steel plates into one .skill file." width="100%">
</h1>
<a name="english"></a>

<p align="center">
  <a href="SKILL.md"><img alt="Claude Code · skill" src="https://img.shields.io/badge/Claude_Code-skill-ba171a"></a>
  <a href="#installation"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-651115"></a>
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/License-MIT-353e4a"></a>
</p>

[Leia em português (Brasil)](#pt-br) · [Installation](#installation) · [First use](#first-use) · [Download the Forge](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill)

**Your entire workflow. One skill.**

“Publish this project on GitHub” sounds like one task. Someone still has to inspect the files, test the installation, write two versions of the README, check every image, get approval and verify the live page. Who keeps track of all that when you step away?

**Skill Forge turns the way your team works into a reusable Claude Code skill.** Give it a process and an example of a finished job. It maps the steps, defines what each one must deliver and tests the handoff in a fresh session.

![Illustration. PUBLISH THIS PROJECT. A developer tangled in cables between screens says “JUST ONE MORE STEP”. A single finished project page appears on the right. ONE WORKFLOW.](docs/coordenacao-en.jpg)

| Responsibility | Step by step | In the skill |
|---|:---:|:---:|
| Keeps the sequence between runs | ❌ | ✅ |
| Carries the team’s release criteria | ❌ | ✅ |
| Specifies where to resume after a fix | ❌ | ✅ |

*The illustration compares giving each instruction as you go with putting the whole procedure in the skill. [Try the example](#first-use) to see the plan before any files are created.*

## How the Forge builds a skill

![STUDY → BUILD → TEST → PACKAGE. A return arrow sends failed checks back to the build step. The final steel block reads .skill.](docs/metodo-en.jpg)

1. **Study the work.** Bring your notes, an approved result or a conversation full of corrections. The Forge identifies which decisions still apply.
2. **Build the procedure.** It writes a draft with the inputs, tools, dependencies and conditions for moving forward.
3. **Test the handoff.** A fresh session gets the skill and a new case. Inspect the actual output. If a step fails, revise the instructions and repeat the check.
4. **Package the skill.** Validate it, extract the `.skill` file in a separate folder and check the copy a teammate will receive.

**What would this look like for a release?** We asked the Forge to design a publishing skill. Its [recorded answer](examples/publicacao/en.json) proposed six stages. At the fourth, a missing image stops publication. The team fixes the omission and repeats the check before requesting approval.

[Install Skill Forge](#installation) · [See a real check on this repository](#release-check)

## Installation

Use [Claude Code](https://code.claude.com/docs/en/skills) and Python 3.10 or later. The steps below install [PyYAML](requirements.txt). To run comparisons, sign in to the Claude Code CLI. New model sessions count toward your usage.

**Paste this into Claude Code** to install just Skill Forge. The example publishing skill is a project you can build with it.

> Detect my OS first. Install Skill Forge from https://github.com/Hackerdomarketing/skill-forge in my home directory under `.claude/skills/skill-forge`. Preserve existing files. Use Python 3.10+ to create a virtual environment at `.claude/forge-python` under my home directory. Install the dependencies from requirements.txt there, then run scripts/forge_validate.py from the Forge folder with `.` as the argument. Show me the result.

<details>
<summary>Manual installation from the package or Git</summary>

Choose one method for a fresh install. If you already use the Forge, back it up and review your local edits before updating.

- **Package** · [Download skill-forge.skill](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill). Extract it as a ZIP in a temporary folder. Rename the extension to `.zip` if needed. Copy the enclosed `skill-forge` folder into `.claude/skills` in your home directory. Create the parent folders if necessary. **Skip the `git clone` line** in the block for your system.
- **Git** · With Git installed, run the entire block for your system.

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

</details>

The validator should print **`Habilidade válida!`** (“Valid skill”). Check that `SKILL.md` sits directly inside `skill-forge`.

## First use

Open a new Claude Code session. Try this request with your own process or paste the example.

> /skill-forge Turn our GitHub publishing process into a skill for the documentation team. Credit the Documentation Team. We once published pages with missing images. Now we inspect the project, test installation, write the README in English and Portuguese, check four images per language and publish only with permission. Before creating files, show the steps and what happens if two Portuguese images are missing.

Look for a sequence of tasks and a decision about the missing images. In the [English test](examples/publicacao/en.json), the Forge stopped the proposed release at the image check and asked how to handle exceptions. No files were created.

To continue, specify which images are required. Ask the Forge to build a draft and test it against a complete page, a page with missing images and a page awaiting permission. Review the replies before packaging.

After reviewing the tests, send this follow-up.

> Package the approved draft with Skill Forge. Validate it, extract the package in a temporary folder and check the extracted copy. Show me the path to the .skill file. Leave the repository unpublished.

### What you get

- A draft `SKILL.md` in a folder named after your skill under **Documents → Skill Forge → rascunhos** by default. Drafting leaves your active skills alone.
- Test inputs and replies to review. Check the [grading guide](references/avaliacao.md) to see which results have been scored.
- A validated `.skill` package. Look for the full path after `Pacote pronto`. With `--output dist/`, it’s in `dist` under the folder where you ran the packager.

**Check the handoff.** On another computer, extract the package as a ZIP. Copy the enclosed folder into `.claude/skills` under the recipient’s home directory. Open a new Claude Code session, select the skill with `/` and ask for a preview of a project with missing images. Check that it identifies the gap and stops before publishing.

<a name="release-check"></a>
<a name="what-the-trial-shows-and-what-it-leaves-open"></a>
## Would this page pass its own checks?

We ran the [README checker](https://github.com/Hackerdomarketing/skill-readme-de-github) on two actual revisions of this repository using the same four-image plan per language.

![Illustration. READY TO PUBLISH? A blindfolded editor signs off with two empty frames. “LOOKS DONE”. The four frames are filled on the right. ALL FOUR VERIFIED. 4/4](docs/conferencia-en.jpg)

| Per language | [98a27fa](examples/publicacao/98a27fa.txt) | [63f8246](examples/publicacao/63f8246.txt) |
|---|:---:|:---:|
| Cover and comparison | ✅ | ✅ |
| Workflow | ❌ | ✅ |
| Result | ❌ | ✅ |
| **Images present** | **2/4** | **4/4** |

The check identified exactly what to add. After the workflow and result images were added, the same check found all four images in both languages.

![README verification, revision 63f8246. EN and PT-BR each have 4/4 images and 3/3 badges. 44 local references.](docs/evidencia-en.jpg)

*Formatted from the [checker’s output](examples/publicacao/63f8246.txt). This is a real documentation check, separate from the Forge’s proposed workflow. The current page includes a fifth image per language.*

The Forge builds the procedure. The publishing skill follows it when you give it a project. You decide who can approve the release.

## What using it looks like

| What the Forge does | When to use it |
|---|---|
| Extracts rules from examples or a conversation | Your team refined a process over several messages. |
| Researches a method with Estudador | You know the outcome and want help designing the process. |
| Revises an existing skill | A new rule changes one decision. The Forge saves the approved copy before editing. |
| Compares versions | You want to check the same cases against each version. |
| Checks activation | The right skill exists but Claude misses requests that should trigger it. |

The [triage guide](references/guia-triage.md) explains the three paths. Clear examples can go straight to a draft. Intermediate work uses three study documents. Deep work uses nine and extracts a reusable method.

## Skills that install hooks or code

The installer detects the OS **on the destination computer before making changes**. It respects the folder you choose. Otherwise, user files go under the profile’s Documents folder. Hooks, settings and active skills stay where their application expects them.

| System | How it finds Documents |
|---|---|
| Windows | The registered folder, including OneDrive redirection |
| macOS | The user’s Documents directory |
| Linux | The XDG setting, with a local fallback if unset |

[See the checks on all three systems](https://github.com/Hackerdomarketing/skill-forge/actions/runs/52047450631). For developers, the `--with-installer` option in `forge_init.py` adds a detector and a template that previews paths. Implement and test your skill’s actions before packaging. The [portable installation guide](references/instalacao-portatil.md) covers this step. Text-only skills need no installer.

<details>
<summary>Optional setup with Estudador and Criador de Projetos</summary>

From a separate repository checkout, preview the destinations with `python3 scripts/instalar_skills.py --dry-run` or `py -3 scripts/instalar_skills.py --dry-run` in Windows PowerShell. To install all three tools, remove `--dry-run`. This requires Git and access to all three repositories.

The installer backs up replaced versions, preserves the Forge workspace and adds missing instructions to `~/.claude/CLAUDE.md`. New Criador de Projetos checkouts go into `CRIADOR-DE-PROJETOS` under Documents. A successful run ends with `Instalação concluída.`

</details>

## Documentation

The [manual](SKILL.md) and [references](references/) explain the workflow and [quality checks](references/checklist-qualidade.md). The [scripts](scripts/) and [templates](assets/) create, validate and package drafts. The [agents](agents/) and [test cases](evals/evals.json) help assess replies.

**Can I work in a web chat?** With your files attached, you can plan the skill and write instructions. Use Claude Code on a computer for the local scripts and session tests.

**What stays out of the download?** The Forge package excludes private workspaces, drafts, evaluation reports and the repository’s example packages. Use fictional or anonymized data when testing with a model.

### Feedback and contributions

[Report a case](https://github.com/Hackerdomarketing/skill-forge/issues) with the request, expected output and actual reply. To contribute code, run `python3 -m unittest discover -s tests` from the repository root in the prepared Python environment and include the result with your pull request.

## License

[MIT](LICENSE) © 2026 Rafa Marks.

---

<a name="pt-br"></a>
<a name="skill-forge-1"></a>
<h1 align="center">
  <img src="docs/forja-pt.jpg" alt="SKILL FORGE — SEU PROCESSO INTEIRO. UMA SKILL. Uma prensa transforma várias placas de aço em uma peça .skill." width="100%">
</h1>

<p align="center">
  <a href="SKILL.md"><img alt="Claude Code · skill" src="https://img.shields.io/badge/Claude_Code-skill-ba171a"></a>
  <a href="#instalação"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-651115"></a>
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/Licen%C3%A7a-MIT-353e4a"></a>
</p>

[Read in English](#english) · [Instalação](#instalação) · [Primeiro uso](#primeiro-uso) · [Baixar a Forge](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill)

**Seu processo inteiro. Uma skill.**

“Publique este projeto no GitHub” parece uma tarefa só. Alguém ainda precisa ler os arquivos, testar a instalação, escrever o README em dois idiomas, conferir cada imagem, pedir autorização e abrir a página publicada. Quem acompanha tudo isso quando você sai da conversa?

**A Skill Forge transforma o jeito de trabalhar da sua equipe em uma skill reutilizável do Claude Code.** Mostre como vocês trabalham e dê um exemplo de entrega aprovada. A Forge organiza as etapas, define o que cada uma precisa entregar e testa a skill em uma conversa nova.

![Ilustração. PUBLIQUE ESTE PROJETO. Um desenvolvedor se enrola em cabos entre várias telas. “SÓ MAIS UMA ETAPA”. À direita, a página pronta. UM SÓ PROCESSO.](docs/coordenacao-pt.jpg)

| Responsabilidade | Pedido avulso | Na skill |
|---|:---:|:---:|
| Preserva a sequência para repetir o trabalho | ❌ | ✅ |
| Guarda os critérios de publicação da equipe | ❌ | ✅ |
| Define de onde retomar após uma correção | ❌ | ✅ |

*A cena compara orientar cada tarefa na hora com registrar o procedimento inteiro na skill. [Experimente o exemplo](#primeiro-uso) para ver o plano antes de criar arquivos.*

## Como a Forge constrói uma skill

![ESTUDAR → CRIAR → TESTAR → EMPACOTAR. Uma seta leva de volta à criação quando o teste aponta uma falha. A peça de aço traz a inscrição .skill.](docs/metodo-pt.jpg)

1. **Estudar o trabalho.** Traga suas anotações, um resultado aprovado ou uma conversa cheia de correções. A Forge identifica quais decisões continuam valendo.
2. **Criar o procedimento.** Ela escreve um rascunho com entradas, ferramentas, dependências e condições para avançar.
3. **Testar em outra conversa.** Uma nova sessão recebe a skill e um caso inédito. Confira a saída real. Se uma etapa falhar, ajuste as instruções e repita o teste.
4. **Empacotar a skill.** Valide o pacote, extraia o arquivo `.skill` em uma pasta separada e confira a cópia que outra pessoa vai receber.

**Como isso funciona numa publicação?** Pedimos à Forge que planejasse uma skill para publicar projetos. A [resposta registrada](examples/publicacao/pt.json) propôs seis etapas. Na quarta, a falta de uma imagem interrompe a publicação. A equipe corrige a pendência e repete a conferência antes de pedir autorização.

[Instalar a Skill Forge](#instalação) · [Ver uma conferência real deste repositório](#conferencia-real)

## Instalação

Use o [Claude Code](https://code.claude.com/docs/en/skills) e o Python 3.10 ou superior. Os passos abaixo instalam o [PyYAML](requirements.txt). Para comparar respostas, entre na sua conta do Claude Code pelo terminal. As novas conversas consomem a cota do modelo.

**Cole este pedido no Claude Code** para instalar apenas a Skill Forge. A skill de publicação é um exemplo do que você pode construir com ela.

> Identifique primeiro o sistema operacional. Instale a Skill Forge de https://github.com/Hackerdomarketing/skill-forge em `.claude/skills/skill-forge` dentro da minha pasta de usuário. Preserve os arquivos existentes. Com Python 3.10 ou superior, crie um ambiente virtual em `.claude/forge-python` na minha pasta de usuário. Instale nele as dependências de requirements.txt e execute scripts/forge_validate.py na pasta da Forge com o argumento `.`. Mostre o resultado.

<details>
<summary>Instalação manual por pacote ou Git</summary>

Escolha uma das opções para uma instalação nova. Se já usa a Forge, faça uma cópia de segurança e confira suas mudanças locais antes de atualizar.

- **Pacote** · [Baixe skill-forge.skill](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill). Extraia o arquivo em uma pasta temporária como ZIP. Se necessário, troque a extensão por `.zip`. Copie a pasta `skill-forge` extraída para `.claude/skills` dentro da sua pasta de usuário. Crie as pastas intermediárias se necessário. **Pule a linha do `git clone`** no bloco do seu sistema.
- **Git** · Com o Git instalado, execute o bloco inteiro do seu sistema.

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

</details>

O validador deve mostrar **`Habilidade válida!`**. Confira se o arquivo `SKILL.md` está diretamente dentro de `skill-forge`.

## Primeiro uso

Abra uma conversa nova no Claude Code. Adapte o pedido ao seu processo ou cole o exemplo.

> /skill-forge Transforme nosso processo de publicação no GitHub em uma skill para a equipe de documentação. Assine como Equipe de Documentação. Já publicamos páginas com imagens faltando. Agora lemos o projeto, testamos a instalação, escrevemos o README em português e inglês, conferimos quatro imagens por idioma e só publicamos com autorização. Antes de criar arquivos, mostre as etapas e o que acontece se faltarem duas imagens em português.

Procure a sequência de tarefas e a decisão sobre as imagens ausentes. No [teste em português](examples/publicacao/pt.json), a Forge indicou que a publicação deveria parar na conferência e perguntou se as quatro peças eram sempre as mesmas. Nenhum arquivo foi criado.

Para continuar, diga quais imagens são obrigatórias. Peça à Forge que crie um rascunho e teste três situações. Uma página completa, outra com imagens faltando e uma terceira aguardando autorização. Confira as respostas antes de empacotar.

Depois de aprovar os testes, envie este pedido.

> Empacote o rascunho aprovado com a Skill Forge. Valide a skill, extraia o pacote em uma pasta temporária e confira a cópia extraída. Mostre o caminho do arquivo .skill. Mantenha o repositório sem publicar.

### O que você recebe

- Um rascunho com o arquivo `SKILL.md` em uma pasta com o nome da sua skill. O destino padrão é **Documentos → Skill Forge → rascunhos**. Suas skills ativas ficam intactas.
- Pedidos de teste e respostas para conferir. O [guia de avaliação](references/avaliacao.md) explica como identificar os resultados que já receberam nota.
- Um pacote `.skill` validado. O caminho completo aparece depois de `Pacote pronto`. Com `--output dist/`, o arquivo fica em `dist` dentro da pasta onde você executou o empacotador.

**Confira a entrega.** No outro computador, extraia o pacote como ZIP. Copie a pasta extraída para `.claude/skills` dentro da pasta do usuário. Abra uma conversa nova no Claude Code, selecione a skill com `/` e peça uma prévia de um projeto com imagens faltando. Confira se ela aponta a pendência e para antes de publicar.

<a name="conferencia-real"></a>
<a name="o-que-o-ensaio-mostra-e-o-que-deixa-em-aberto"></a>
## Esta página passaria na própria conferência?

Aplicamos o [verificador da skill de README](https://github.com/Hackerdomarketing/skill-readme-de-github) a duas revisões reais deste repositório. O plano era o mesmo nas duas, com quatro imagens por idioma.

![Ilustração. PRONTO PARA PUBLICAR? Um editor vendado aprova duas molduras vazias. “PARECE PRONTO”. À direita, quatro molduras preenchidas. TUDO CONFERIDO. 4/4](docs/conferencia-pt.jpg)

| Por idioma | [98a27fa](examples/publicacao/98a27fa.txt) | [63f8246](examples/publicacao/63f8246.txt) |
|---|:---:|:---:|
| Capa e comparação | ✅ | ✅ |
| Fluxo | ❌ | ✅ |
| Resultado | ❌ | ✅ |
| **Imagens presentes** | **2/4** | **4/4** |

A conferência apontou exatamente o que faltava produzir. Depois que incluímos as imagens de fluxo e resultado, o mesmo teste encontrou as quatro peças nos dois idiomas.

![Conferência do README, revisão 63f8246. EN e PT-BR têm 4/4 imagens e 3/3 selos cada. 44 referências locais.](docs/evidencia-pt.jpg)

*Dados da [saída original do verificador](examples/publicacao/63f8246.txt), formatados para leitura. Esta conferência real foi feita separadamente do plano proposto pela Forge. A página atual inclui uma quinta imagem por idioma.*

A Forge constrói o procedimento. A skill de publicação segue esse procedimento quando recebe um projeto. Você define quem pode autorizar a entrega.

## Como é usar

| O que a Forge faz | Quando usar |
|---|---|
| Extrai regras de exemplos ou de uma conversa | Sua equipe refinou um processo ao longo de várias mensagens. |
| Pesquisa um método com o Estudador | Você sabe qual resultado quer e precisa de ajuda para definir o processo. |
| Ajusta uma skill existente | Uma regra nova muda uma decisão. A Forge guarda a cópia aprovada antes da edição. |
| Compara versões | Você quer avaliar os mesmos casos em cada versão. |
| Testa a ativação | A skill existe, mas o Claude deixa passar pedidos que deveriam acioná-la. |

O [guia de triagem](references/guia-triage.md) explica os três caminhos. Com exemplos claros, dá para ir direto ao rascunho. O caminho intermediário usa três documentos de estudo. O profundo usa nove e extrai um método reutilizável.

## Skills que instalam hooks ou código

O instalador identifica o sistema operacional **no computador de destino antes de fazer alterações**. Ele respeita a pasta que você escolher. Por padrão, os arquivos do usuário vão para uma subpasta de Documentos. Hooks, configurações e skills ativas ficam nos locais exigidos pelo aplicativo.

| Sistema | Como encontra Documentos |
|---|---|
| Windows | Pela pasta registrada no sistema, inclusive se estiver no OneDrive |
| macOS | Pela pasta Documents do usuário |
| Linux | Pela configuração XDG ou por uma pasta local quando ela estiver ausente |

[Veja os testes nos três sistemas](https://github.com/Hackerdomarketing/skill-forge/actions/runs/52047450631). Para quem desenvolve, a opção `--with-installer` do `forge_init.py` inclui um detector e um modelo que simula os destinos. Implemente e teste as ações da sua skill antes de empacotar. Consulte o [guia de instalação portátil](references/instalacao-portatil.md). Skills só de texto dispensam instalador.

<details>
<summary>Instalação opcional com Estudador e Criador de Projetos</summary>

Em uma cópia separada do repositório, simule os destinos com `python3 scripts/instalar_skills.py --dry-run` ou `py -3 scripts/instalar_skills.py --dry-run` no PowerShell do Windows. Para instalar as três ferramentas, remova `--dry-run`. É preciso ter Git e acesso aos três repositórios.

O instalador guarda cópias das versões substituídas, preserva a pasta de trabalho da Forge e acrescenta as instruções ausentes ao `~/.claude/CLAUDE.md`. Uma nova cópia do Criador de Projetos vai para `CRIADOR-DE-PROJETOS` dentro de Documentos. Ao concluir, o instalador mostra `Instalação concluída.`

</details>

## Documentação

O [manual](SKILL.md) e as [referências](references/) explicam o processo e os [critérios de qualidade](references/checklist-qualidade.md). Os [programas](scripts/) e [modelos](assets/) criam, validam e empacotam rascunhos. Os [agentes](agents/) e [casos de teste](evals/evals.json) ajudam a avaliar respostas.

**Posso trabalhar na conversa pela web?** Com os arquivos anexados, dá para planejar a skill e escrever as instruções. Use o Claude Code no computador para executar os programas locais e testar em novas conversas.

**O que fica fora do pacote?** A distribuição da Forge exclui as pastas de trabalho privadas, os rascunhos, os relatórios de avaliação e os pacotes de exemplo do repositório. Use dados fictícios ou anonimizados ao testar com um modelo.

### Sugestões e contribuições

[Relate um caso](https://github.com/Hackerdomarketing/skill-forge/issues) com o pedido, a saída esperada e a resposta recebida. Para contribuir com código, execute `python3 -m unittest discover -s tests` na raiz do repositório com o ambiente Python preparado e inclua o resultado no seu pedido de alteração.

## Licença

[MIT](LICENSE) © 2026 Rafa Marks.
