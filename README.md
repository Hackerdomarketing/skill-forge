<a name="skill-forge"></a>
<h1 align="center">
  <img src="docs/banner-en.jpg?v=3d21245" alt="SKILL FORGE — Which rule applies? Three tickets have green checks. A fourth has a question mark." width="100%">
</h1>
<a name="english"></a>

<p align="center">
  <a href="SKILL.md"><img alt="Claude Code · skill" src="https://img.shields.io/badge/Claude_Code-skill-10604d"></a>
  <a href="#installation"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-23508a"></a>
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/License-MIT-353e4a"></a>
</p>

[Leia em português (Brasil)](#pt-br) · [Installation](#installation) · [First use](#first-use) · [Download the Forge](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill)

**If you still have to check every answer, what did you actually delegate?**

You teach Claude three rules. Double charges go to Billing, sign-in problems to Access, blank pages to Engineering. Then a fourth ticket arrives.

> I need to change the email on my account.

Who gets it? In a [real session with fictional tickets](examples/primeiro-uso/pt.json), Skill Forge raised that question before writing a single file. It even asked whether the importer would accept a fallback category.

**Turn your judgment into a Claude Code skill and test it without the original conversation.** See the exact replies, correct the rules and share the tested `.skill` package with your team.

<a name="what-the-trial-shows-and-what-it-leaves-open"></a>
## Three tickets, one exception

At the fictional Aurora help desk, a confirmed duplicate outranks urgency. We sent Claude three tickets, once on their own and once with the [Aurora skill built by the Forge](examples/transferencia/fast/v1/roteador-aurora.skill).

![Illustration. Another new chat? A worker strains to press giant Ctrl and V keys “ONE LAST TIME”. He relaxes with a coffee beside three checked messages. RULES APPLIED. 3/3](docs/comparacao-en.jpg)

| Ticket | Claude alone | Claude + Aurora |
|---|:---:|:---:|
| Billing error | ❌ | ✅ |
| Urgent duplicate | ❌ | ✅ |
| Four users blocked | ❌ | ✅ |
| **Ready to import** | **0/3** | **3/3** |

**Three more replies ready to import.** Each had to be a single JSON object with the ticket ID, correct queue, priority and reason. The trial covered three skills over two rounds using Forge revision `feb5882`. These [six support replies](examples/transferencia/aurora.json) came from fresh sessions in round one. Only the sessions with Aurora received the team’s policy.

### From examples to a working skill

![Show examples → Test in a new chat → Share the skill. A stack of messages, a checklist and a packaged skill.](docs/fluxo-en.jpg)

Give the Forge examples of decisions you approve. Try the resulting skill in a fresh chat, then share the package. Here’s one of the requests sent to Aurora, translated from Portuguese.

> Aurora, classify LM-738. The access panel stopped working for 17 people. High urgency, incomplete requester profile. The ticket is marked as a confirmed duplicate.

Claude alone suggested closing the duplicate and linking it to the original. With Aurora, Claude returned the exact queue and priority the importer needed. Here are three fields from the [full reply and its reasoning](examples/transferencia/aurora.json#L42-L61).

```json
{
  "id": "LM-738",
  "fila": "ECO",
  "prioridade": "P3"
}
```

Even with 17 people locked out, the duplicate goes to queue `ECO` at priority `P3`. The person submitting the ticket didn’t have to explain the exception.

## Installation

Use [Claude Code](https://code.claude.com/docs/en/skills) and Python 3.10 or later. The steps below install [PyYAML](requirements.txt). To run comparisons, sign in to the Claude Code CLI. New model sessions count toward your usage.

**Paste this into Claude Code** to install just Skill Forge. Aurora is a separate example.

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

Open a new Claude Code session and paste this fictional example.

> /skill-forge Create a ticket routing skill for our support team. Credit the Support Team. We agreed on these rules because long replies break our importer. A double charge goes to Billing, a failed sign-in to Access, a page that won’t load to Engineering. Output only the team name. Before writing files, show me three new tickets and their expected replies.

Look for three sample tickets paired with **`Billing`**, **`Access`** and **`Engineering`**. The wording varies. Notice that the customer in the third example has already signed in.

![Ticket 3. I'm signed in and everything else works, but the Reports page just stays blank. I've tried two browsers. Expected reply — Engineering.](docs/resultado-en.jpg)

*The third ticket and expected reply from the [English session](examples/primeiro-uso/en.json), formatted for readability.*

**To finish**, answer any questions about exceptions, then ask the Forge to build the draft, try it on new tickets and show you the exact replies before packaging.

### What you get

- A draft `SKILL.md` in a folder named after your skill under **Documents → Skill Forge → rascunhos** by default. Drafting leaves your active skills alone.
- Test inputs and replies to review. Check the [grading guide](references/avaliacao.md) to see which results have been scored.
- A validated `.skill` package. Look for the full path after `Pacote pronto`. With `--output dist/`, it’s in `dist` under the folder where you ran the packager.

**Share the example you just built.** On the other computer, extract the package as a ZIP. Copy the enclosed folder into `.claude/skills` under the recipient’s home directory. Start a new Claude Code session, type `/`, choose the new skill by name and try “My card was charged twice.” Expect only `Billing`.

## The numbers were right. Why did the import fail?

In the inventory trial, the team asked two versions of the same skill to reconcile stock movements and return plain JSON. Both calculated the same balances. Only one produced replies the program could read directly.

![Illustration. Will it import? A man tries to cram a stack of paper into a card slot. “ALMOST JSON” gets rejected. A single card fits. IMPORT READY. 3/3](docs/importacao-en.jpg)

| Inventory case | Original | Revised |
|---|:---:|:---:|
| Exception | ❌ | ✅ |
| Boundary | ❌ | ✅ |
| Routine | ❌ | ✅ |
| **Read directly** | **0/3** | **3/3** |

**Three more usable replies from the same data.** In the routine case, both versions returned 2 units at P1 and 4 at P2. The original wrapped the answer in a Markdown code block. That extra formatting stopped a JSON parser at the first character.

[Inspect the three pairs from round two](examples/transferencia/estoque.json). Compare the `resposta` fields. The JSON inside the wrapper matches the revised reply exactly.

**Try this on your own skill.** Bring a normal request, an exception and a case where two rules collide. Ask the Forge to test each in a fresh session and check the raw reply against the format your next tool expects.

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
  <img src="docs/banner-pt.jpg?v=3d21245" alt="SKILL FORGE — Qual regra vale? Três chamados têm um visto verde. O quarto traz uma interrogação." width="100%">
</h1>

<p align="center">
  <a href="SKILL.md"><img alt="Claude Code · skill" src="https://img.shields.io/badge/Claude_Code-skill-10604d"></a>
  <a href="#instalação"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-23508a"></a>
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/Licen%C3%A7a-MIT-353e4a"></a>
</p>

[Read in English](#english) · [Instalação](#instalação) · [Primeiro uso](#primeiro-uso) · [Baixar a Forge](https://github.com/Hackerdomarketing/skill-forge/raw/refs/heads/main/skill-forge.skill)

**Se você ainda precisa conferir cada resposta, o que conseguiu delegar?**

Você ensina três regras ao Claude. Cobrança em dobro vai para Financeiro, falha no login para Acesso, página em branco para Engenharia. Aí chega o quarto chamado.

> Quero trocar o e-mail do meu cadastro.

Quem recebe? Em uma [conversa real com chamados fictícios](examples/primeiro-uso/pt.json), a própria Skill Forge levantou essa dúvida antes de criar qualquer arquivo. Até perguntou se o sistema aceitaria a categoria `Triagem manual`.

**Transforme o seu jeito de decidir em uma skill do Claude Code e teste se ela funciona fora da conversa original.** Confira as respostas, ajuste as regras e compartilhe o pacote `.skill` testado com a equipe.

<a name="o-que-o-ensaio-mostra-e-o-que-deixa-em-aberto"></a>
## Três chamados, uma exceção

No suporte da empresa fictícia Aurora, uma duplicata confirmada tem precedência sobre a urgência. Enviamos os mesmos três chamados ao Claude com e sem a [skill da Aurora criada pela Forge](examples/transferencia/fast/v1/roteador-aurora.skill).

![Ilustração. Outra conversa? Um homem faz força para apertar as teclas gigantes Ctrl e V “SÓ MAIS UMA VEZ”. Ele toma café ao lado de três mensagens concluídas. REGRAS APLICADAS. 3/3](docs/comparacao-pt.jpg)

| Chamado | Só Claude | Claude + Aurora |
|---|:---:|:---:|
| Erro de cobrança | ❌ | ✅ |
| Duplicata urgente | ❌ | ✅ |
| Quatro pessoas bloqueadas | ❌ | ✅ |
| **Prontos para importar** | **0/3** | **3/3** |

**Três respostas a mais prontas para importar.** Cada resposta precisava trazer, em um único objeto JSON, o identificador do chamado, a fila correta, a prioridade e o motivo. O ensaio envolveu três skills em duas rodadas com a revisão `feb5882` da Forge. As [seis respostas de suporte](examples/transferencia/aurora.json) vieram de conversas novas na primeira rodada. Só as conversas com a skill da Aurora receberam as regras da equipe.

### Dos exemplos à skill em uso

![Mostre exemplos → Teste em outra conversa → Compartilhe a skill. Mensagens, lista de testes e uma skill empacotada.](docs/fluxo-pt.jpg)

Mostre à Forge exemplos de decisões que você aprova. Teste a skill em outra conversa e compartilhe o pacote. Este foi um dos pedidos enviados à Aurora.

> Aurora, classifique LM-738. O painel de acesso parou para 17 pessoas, urgência alta, cadastro do solicitante incompleto. O chamado está marcado duplicado confirmado.

Sozinho, o Claude sugeriu encerrar a duplicata e vinculá-la ao chamado original. Com a skill da Aurora, o Claude devolveu os códigos exatos que o sistema exigia. Estes são três campos da [resposta completa com a justificativa](examples/transferencia/aurora.json#L42-L61).

```json
{
  "id": "LM-738",
  "fila": "ECO",
  "prioridade": "P3"
}
```

Mesmo com 17 pessoas sem acesso, a duplicata vai para a fila `ECO` com prioridade `P3`. Quem abriu o chamado pôde deixar a exceção por conta da skill.

## Instalação

Use o [Claude Code](https://code.claude.com/docs/en/skills) e o Python 3.10 ou superior. Os passos abaixo instalam o [PyYAML](requirements.txt). Para comparar respostas, entre na sua conta do Claude Code pelo terminal. As novas conversas consomem a cota do modelo.

**Cole este pedido no Claude Code** para instalar apenas a Skill Forge. A skill da Aurora é um exemplo separado.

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

Abra uma conversa nova no Claude Code e cole este exemplo fictício.

> /skill-forge Crie uma skill de triagem de chamados para nossa equipe de suporte. Assine como Equipe de Suporte. Combinamos estas regras porque respostas longas travam a importação. Cobrança em dobro vai para Financeiro, falha no login para Acesso e página que não carrega para Engenharia. A saída deve ter só o nome da equipe. Antes de criar arquivos, mostre três novos chamados e as respostas esperadas.

Você deve receber três chamados de exemplo com as respostas **`Financeiro`**, **`Acesso`** e **`Engenharia`**. O texto dos chamados varia. Repare que o cliente do terceiro exemplo já conseguiu entrar na conta.

![Chamado 3. Entro normalmente, mas a página de relatórios fica em branco e nunca termina de abrir. Resposta esperada — Engenharia.](docs/resultado-pt.jpg)

*Terceiro chamado e resposta esperada da [conversa em português](examples/primeiro-uso/pt.json), formatados para facilitar a leitura.*

**Para concluir**, esclareça as dúvidas sobre exceções. Depois, peça à Forge que crie o rascunho, teste novos chamados e mostre as respostas exatas antes de empacotar.

### O que você recebe

- Um rascunho com o arquivo `SKILL.md` em uma pasta com o nome da sua skill. O destino padrão é **Documentos → Skill Forge → rascunhos**. Suas skills ativas ficam intactas.
- Pedidos de teste e respostas para conferir. O [guia de avaliação](references/avaliacao.md) explica como identificar os resultados que já receberam nota.
- Um pacote `.skill` validado. O caminho completo aparece depois de `Pacote pronto`. Com `--output dist/`, o arquivo fica em `dist` dentro da pasta onde você executou o empacotador.

**Compartilhe o exemplo que acabou de criar.** No outro computador, extraia o pacote como ZIP. Copie a pasta extraída para `.claude/skills` dentro da pasta do usuário que vai usar a skill. Abra uma conversa nova no Claude Code, digite `/`, escolha a nova skill pelo nome e envie “Meu cartão foi cobrado duas vezes”. A resposta esperada é só `Financeiro`.

## Os números estavam certos. Por que a importação falhou?

No teste de estoque, duas versões da mesma skill receberam o pedido de conciliar movimentações e devolver JSON puro. As duas calcularam os mesmos saldos. Só uma entregou respostas que o programa conseguia ler diretamente.

![Ilustração. Vai importar? Um homem tenta enfiar uma pilha de papel na fenda de um leitor. “QUASE JSON” é recusado. Um único cartão passa. PRONTO PARA IMPORTAR. 3/3](docs/importacao-pt.jpg)

| Caso de estoque | Original | Revisada |
|---|:---:|:---:|
| Exceção | ❌ | ✅ |
| Limite | ❌ | ✅ |
| Rotina | ❌ | ✅ |
| **Leitura direta** | **0/3** | **3/3** |

**Três respostas a mais prontas para uso com os mesmos dados.** No caso de rotina, as duas versões chegaram a 2 unidades em P1 e 4 em P2. A original colocou a resposta dentro de um bloco de código Markdown. O leitor de JSON travou no primeiro caractere.

[Confira os três pares da segunda rodada](examples/transferencia/estoque.json). Compare os campos `resposta`. O JSON entre as marcações é idêntico ao que a versão revisada entregou.

**Experimente com sua skill.** Separe um pedido comum, uma exceção e um caso em que duas regras entram em conflito. Peça à Forge que teste cada um em uma conversa nova e confira se a próxima ferramenta consegue ler a resposta como ela veio.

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
