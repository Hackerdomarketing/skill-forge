---
name: skill-forge
description: "Sistema completo para criar, testar e otimizar skills do Claude Code com pipeline de rigor epistemico. Ativar quando o usuario quer: (1) criar uma nova skill do zero, (2) melhorar ou refatorar uma skill existente, (3) rodar evals e benchmarks para validar uma skill, (4) otimizar a description de ativacao, (5) comparar duas versoes de uma skill, (6) empacotar uma skill para distribuicao, (7) estudar um dominio antes de construir a skill, (8) extrair metodologia de um corpo de conhecimento, (9) validacao profunda com triagem de complexidade. Exemplos: crie uma skill para, melhore essa skill, teste essa skill, otimize o trigger, compare versoes, estude esse dominio, extraia a metodologia."
license: MIT
metadata:
  author: Rafa Marks
  created: "2026-03-08"
---

# Skill Forge v3

## Antes de instalar ou atualizar

Identifique automaticamente o sistema operacional **no computador de destino**, antes de baixar, gravar, executar código de instalação, registrar hooks ou mudar configurações. Aplique esta regra à Forge e a toda skill criada ou revisada que instale componentes. Consulte [Instalação portátil](references/instalacao-portatil.md) ao definir pastas, dependências e testes.

Use a pasta que o usuário escolheu. Quando a escolha for livre, resolva a pasta **Documentos do perfil atual** e crie uma subpasta com o nome da ferramenta. Deixe o catálogo de skills, os hooks, as configurações e os segredos nos locais próprios do aplicativo ou sistema. Preserve instalações existentes.

## Ativação Visual

Somente em macOS ou Linux, se a abertura estiver disponível:
```bash
python3 ~/.claude/skills/ascii-art-terminal/splash.py --skill "Skill Forge" --theme sunset 2>/dev/null || true
```

## Ambiente

No Claude Code, rode os comandos a partir da pasta da Forge com Python 3.10 ou superior. O instalador verifica o PyYAML. Para preparar o ambiente manualmente em macOS ou Linux, execute

```bash
python3 -m venv ~/.claude/forge-python
~/.claude/forge-python/bin/python -m pip install -r requirements.txt
source ~/.claude/forge-python/bin/activate
```

No Windows, use o PowerShell. Nos demais exemplos, substitua `python3` por `& "$HOME/.claude/forge-python/Scripts/python.exe"` depois de criar o ambiente.

```powershell
py -3 -m venv "$HOME/.claude/forge-python"
& "$HOME/.claude/forge-python/Scripts/python.exe" -m pip install -r requirements.txt
```

Na conversa web, conduza a descoberta e a redação com os arquivos disponíveis. Registre quais testes dependem de um computador com Claude Code. Diferencie revisão manual, execução e avaliação medida.

Sistema completo para criar, testar e otimizar skills do Claude Code.
Combina design rigoroso com validacao empirica e pipeline de rigor epistemico.

> Uma skill efetiva e como um guia de integracao para um novo especialista.
> Cada skill responde tres perguntas: quando ativar, o que executar, quais recursos usar.

---

## Escolher a operação

- **Criar.** Escolha a base da construção. Confirme finalidade, público, autor e um exemplo de resultado aprovado. Inicie em uma pasta de rascunhos fora das skills ativas.
- **Ajustar ou melhorar.** Localize a pasta pedida e leia a versão atual. Guarde uma cópia fora das pastas ativas, reproduza o problema com um caso real e edite a mesma skill. Para um ajuste pequeno, limite a alteração ao trecho solicitado e suas dependências. Antes de substituir arquivos, confira se a versão aprovada mudou desde a cópia. Preserve alterações paralelas. Gere uma versão separada quando o usuário pedir comparação.
- **Testar ou comparar.** Use o candidato e o conjunto de casos indicados. Registre as versões, as respostas individuais e a cobertura das notas conforme `references/avaliacao.md`. Mantenha resultados históricos obtidos sem isolamento identificados como inconclusivos.
- **Empacotar.** Valide autoria, data, recursos e critérios de entrega, gere o arquivo e verifique a cópia extraída em outra pasta.

## Escolha a base da construção

Antes de entrevistar ou desenhar a skill, identifique quem vai trazer o conhecimento para construí-la. Siga o que o usuário delegou. Um anexo pode ser o método a desenvolver ou só uma pista para o estudo.

| Pedido | Primeira ação |
|---|---|
| **“Estude e construa por mim.”** | Comece o estudo com o Estudador. Use os anexos como fontes ou pistas, investigue a frustração e examine as alternativas na mesma situação de uso. Conduza a descoberta sem pedir ao usuário que defina um diferencial que delegou a você. Apresente o benefício demonstrável e mantenha qualquer vantagem ainda sem prova como hipótese. |
| **“Construa com o material que eu trouxe.”** | Leia o material antes de perguntar. Extraia como o método foi construído e como ele funciona, o que a pessoa tentava fazer antes, o que a frustrava e o que esta abordagem entrega de diferente. Se faltar algo que mude a construção, faça uma pergunta concreta e espere a resposta antes de desenhar a skill. |

No modo com material, se a origem, a frustração ou a vantagem estiverem abertas, a primeira resposta é uma única pergunta sobre a lacuna mais útil para a construção. Quando frustração e vantagem faltarem juntas, pergunte por um episódio que revele as duas. Reserve detalhes de formato e execução para depois da resposta. Adapte ao caso: **“Me conta uma vez em que você tentou resolver isso do jeito que tinha e se frustrou. O que você precisava que acontecesse, e o que seu método faz diferente hoje?”** Se faltar só como o método foi criado ou só um dos outros pontos, pergunte apenas por essa lacuna. Faça até duas perguntas adicionais nos turnos seguintes se forem necessárias para definir uma regra, decisão ou teste. Se o material já responder, use o que foi fornecido.

Use os achados para decidir o que a skill precisa preservar e como provar isso com um caso de teste. Registre, nas notas de descoberta, a origem ou o método de construção conhecido, a frustração, a capacidade que a resolve, o exemplo que a sustenta e as lacunas. Um relato de comparação sustenta o caso relatado. Qualquer afirmação de exclusividade precisa de evidência comparativa. Esses fatos podem alimentar a apresentação da skill mais tarde.

Em seguida aplique a triagem de profundidade. Pesquisa explicitamente delegada passa pelo Stage A, abreviado ou completo. Se a pontuação indicar Fast, use Medium para executar o estudo pedido; mantenha Deep quando o rigor exigir ou o usuário o pedir. Uma autorização clara para estudar já permite iniciar essa etapa. Material fornecido segue a triagem normal, com estudo complementar quando necessário e dentro do pedido. Use o Stage 0 para conversas e pesquisas brutas conforme o protocolo abaixo.

## Pipeline

```
STAGE 0: Normalizador de Input (opcional — quando input é conversa ou pesquisa bruta)
  → pesquisa: pass-through → Stage A (fluxo original, sem mudanca)
  → conversa: Canonical State Bundle → Triage Gate
  → misto: separa → processa → unifica → Triage Gate

TRIAGE GATE (fast / medium / deep)
  → Stage A: Estudador (study bundle)
  → Stage B: Dissector (dissection package)
  → Stage C: Forge (6 fases de construcao)
```

| Caminho | Score | Stages executados |
|---------|-------|-------------------|
| **Fast** | <= 0 | Triage → Stage C diretamente |
| **Medium** | 1-2 | Triage → Stage A abreviado (niveis 1-3) → Stage C |
| **Deep** | >= 3 | Triage → Stage A completo → Stage B → Stage C |

**Stage 0** é ativado quando o usuario fornece conversa bruta de LLM, pesquisa nao estruturada ou misto. Nao se aplica quando o usuario constrói skill do zero ou já tem Study Bundle.

**Início rápido.** Para criar uma skill, confira a finalidade e faça a triagem. Na rota rápida, siga as seis fases de construção. Para instalar a Forge com Estudador e Criador de Projetos, confira `python3 scripts/instalar_skills.py --dry-run`. A instalação completa, sem `--dry-run`, também acrescenta ao `CLAUDE.md` os gatilhos ausentes das três skills. Para usar apenas a Forge, coloque a pasta do pacote no catálogo de skills do Claude Code.

**Glossario:** Triage Gate = classificador de complexidade. Study Bundle = pacote de pesquisa do Stage A (7 niveis). Dissection Package = output do Stage B (5 arquivos + manifest). Fast/Medium/Deep = os tres caminhos do pipeline. Skill = arquivo SKILL.md + pastas scripts/, references/, assets/.

> ⚠️ **Stage 0 não tem script executável** — é executado pelo agente LLM diretamente, seguindo `references/protocolo-stage0.md`. Output vai para `workspace/stage-0/<data>/<sessao>/`.

---

## Stage 0: Normalizador de Input

Porta de entrada opcional antes do Triage Gate. Agente: `agents/stage0-normalizer.md`. Protocolo completo: `references/protocolo-stage0.md`.

### Quando ativar

- Usuario cola conversa de LLM (ChatGPT, Claude, Gemini, etc.)
- Usuario cola pesquisa nao formatada como Study Bundle
- Input mistura conversa + pesquisa no mesmo documento

### Roteamento por tipo de input

| Tipo detectado | O que faz | Destino |
|---|---|---|
| **Pesquisa** | Pass-through — nao processa o grafo | Stage A diretamente |
| **Conversa** | Constrói grafo de versoes → resolve estado canonico | Triage Gate |
| **Misto** | Separa blocos → processa cada um → unifica | Triage Gate com pesquisa anexa; Stage A quando a rota incluir estudo |

### Os 7 padroes de iteracao que o Stage 0 reconhece

| Padrao | Sinal | Resolucao |
|---|---|---|
| Evolucao linear | Melhorias sequenciais sem rollback | Ultima versao = canonico |
| Regressao deliberada | "volta para", "prefiro como estava", insatisfacao explicita | Versao anterior reativada |
| Fusao seletiva | "quero X da V2 com Y da V1", "combina os dois" | Novo no de merge |
| Ramificacao | Dois caminhos explorados, um escolhido | Branch escolhido = canonico |
| Abandono parcial | Elemento desaparece sem remocao explicita | Manter + warning (confidence: media/baixa) |
| Retorno com modificacao | "como estava mas muda so X" | Versao anterior + delta |
| Invalida premissa | Insight tardio contradiz fundamento anterior | Marcar premissas como INVALIDADA |

### Output: Canonical State Bundle

`canonical-state.json` com estado canonico por objeto + confidence + warnings + handoff recomendado.
`evolution-log.md` com tabela de versoes por objeto para auditoria.

### Regras criticas

1. Para pesquisa: NAO processar grafo — passar direto ao Stage A
2. Abandono parcial nunca tem `confidence: alta` — sempre inferencia
3. Invalida premissa tem prioridade maxima — verificar ANTES de resolver canonico
4. Confidence baixa bloqueia handoff automatico — perguntar ao usuario

---

## Principios Fundamentais

1. **Qualidade embutida, nao parafusada** — rigor em cada fase, nao so no final
2. **Teste antes de refinar** — evals empiricos antes de mudancas subjetivas
3. **Se o Claude ja sabe fazer, nao incluir** — evitar bloat de instrucoes
4. **Explique o porque, nao so o que** — LLMs respondem melhor a raciocinio do que a regras
5. **Generalize, nao sobreajuste** — skills que funcionam para muitos prompts, nao so para os testes
6. **Rigor epistemico** — distinguir fato validado de opiniao popular; classificar certeza por nivel
7. **Extracao de metodologia** — transformar conhecimento em processos replicaveis, nao em resumos

---

## Triage Gate

Classificar a complexidade do dominio ANTES de construir. Executar o Triagista (`agents/triagista.md`) ou `scripts/forge_triage.py`.

### Tabela de Sinais

| Sinal | Score | Como detectar |
|-------|-------|---------------|
| Documentacao oficial acessivel | -1 | Existe docs.X.com, man pages, ou spec oficial publica |
| Usuario diz "skill simples" | -1 | Usuario explicita que e algo simples/rapido |
| APIs recentes/mutaveis | +1 | API mudou nos ultimos 12 meses, deprecations frequentes |
| Contradicoes conhecidas no dominio | +2 | Respostas diferentes em fontes diferentes, debates ativos |
| Claude ja errou nesse dominio | +2 | Usuario reporta que IA errou 2+ vezes nesse topico |
| Conhecimento especializado ausente | +2 | Dominio de nicho, praticas nao-documentadas, conhecimento tacito |
| Output de alto risco | +2 | Seguranca, financeiro, medico, juridico — erro tem consequencia real |

### Arvore de Decisao

```
Somar scores de todos os sinais aplicaveis
├── Score <= 0 → Fast Path (direto pro Stage C)
├── Score 1-2 → Medium Path (Stage A abreviado → Stage C)
└── Score >= 3 → Deep Path (Stage A completo → Stage B → Stage C)
```

**Overrides:**
- Usuario pede "estudo profundo" → Deep Path independente do score
- Usuario pede "rapido, sem estudo" → Fast Path independente do score
- Na duvida entre Fast e Medium → Medium
- Na duvida entre Medium e Deep → Deep

**Por que a escala e assimetrica (-1 vs +2):** Errar para o rigor (Deep desnecessario) custa so tempo. Errar para a simplicidade (Fast quando devia ser Deep) propaga conhecimento incorreto na skill — custo muito maior. O sinal -1 e intencionalmente fraco para que a tendencia seja para cima, nao para baixo.

**Como apresentar ao usuário:** Explique a rota em linguagem natural. Se o usuário já delegou a pesquisa, indique o caminho e comece. Se a triagem sugerir estudo fora do escopo combinado, confirme a ampliação.

Detalhes e exemplos praticos: `references/guia-triage.md`

---

## Stage A: Estudo de Dominio

Executado no Medium Path (abreviado) e Deep Path (completo).

Protocolo completo: `references/protocolo-estudador.md`. Agente: `agents/triagista.md` (triagem) seguido de estudo direto.

### Resumo dos 7 Niveis

1. **Diagnostico de Lacuna** — classificar tipo de erro/incerteza
2. **Hierarquia de Fontes** — Ouro (primaria) > Prata > Bronze > Ferro > Chumbo
3. **Triangulacao** — 3+ fontes independentes; ativar Modo de Contradicao se divergencia
4. **Escavacao Sistemica** — leitura integral de docs, issues, changelogs
5. **Busca por Ausencia** — onde a evidencia DEVERIA estar e nao esta
6. **Sintese** — Mapa de Conhecimento + Manual Operacional + Pacote Especialista
7. **Monitoramento** — fontes a vigiar, gatilhos de reabertura

**Modo Abreviado (Medium):** Executar apenas niveis 1-3. Pular niveis 4-7.

**Output:** Study Bundle em `workspace/stage-a-study/<data>/<tema>/` com `index.json` e 3 arquivos no estudo abreviado ou 9 no completo. Schemas: `references/formatos-intermediarios.md`

---

## Stage B: Dissecacao de Processo

Executado apenas no Deep Path. Requer Study Bundle do Stage A como input.

Protocolo completo: `references/protocolo-dissector.md`. Agente: `agents/dissector.md`.

### Resumo das 8 Fases

1. **Recepcao** — ler index.json, validar completude do Study Bundle
2. **Mapeamento Estrutural** — claims por nivel de certeza, marcos de desenvolvimento
3. **Conhecimento Tacito** — padroes implicitos, regras invisiveis para iniciantes
4. **Arquitetura Conceitual** — hierarquias de ideias e dependencias
5. **Contexto e Continuidade** — fio condutor, evolucao gradual vs saltos
6. **Formalizacao de Tecnica** — praticas validadas em metodos step-by-step
7. **Modelo Replicavel** — process map, principios operacionais, ferramentas
8. **Padroes Metalinguisticos** — terminologia essencial e antipadroes

**Output:** Dissection Package em `workspace/stage-b-dissection/` com 5 arquivos + `dissection-manifest.json`. Schemas: `references/formatos-intermediarios.md`

---

## Stage C: Construcao da Skill (Forge)

Executado diretamente no Fast Path. Enriquecido pelos Stages A/B no Medium e Deep Path.

### Fase 1: Descoberta Profunda

Use as notas da descoberta para preparar exemplos concretos. Aproveite os que já vieram do usuário, do estudo ou da dissecação e esclareça apenas a lacuna que impedir validar o comportamento:

- **Nome do autor** — quando ainda não foi informado, perguntar: "Qual nome ou apelido quer colocar como autor desta skill?" Guardar para o frontmatter.
- Minimo 3 casos de uso reais e validados
- Em que situação alguém pediria esse trabalho? Qual resultado a pessoa precisa receber?
- Que materiais e ferramentas o agente pode usar em cada etapa? Quais decisões cabem ao responsável?
- Qual exemplo foi aprovado e por quê? Qual erro frequente obriga a refazer?
- Como falar com o usuário? Incorpore o tom e o formato autorizados. Registre autoria do método e atribuição de fontes.
- Para um processo recorrente, registre quem recebe a saída, quando ela precisa chegar e como o responsável verifica a qualidade. Inclua indicadores e rotinas que façam parte do pedido.

**Enriquecimento Deep:** O `dissection-manifest.json` preenche parte da descoberta. Use `--from-dissection` no `forge_init.py`. Reaproveite o que o estudo e a entrevista já estabeleceram. Pergunte ao usuário apenas pelas decisões operacionais dele que ainda sejam indispensáveis.

Para transferir o método a outro agente, aplique o teste de entrega independente em `references/delegacao.md`. Se outro sistema consumir a saída, passe a resposta bruta ao leitor real e registre separadamente a conformidade do formato e a decisão de domínio.

### Fase 2: Analise de Recursos

> Se o Claude ja sabe fazer algo naturalmente, NAO incluir na skill.
> So incluir o que e especifico, nao-obvio ou facil de errar.

| O que e? | Onde vai? | Quando incluir? |
|---|---|---|
| Codigo executavel | `scripts/` | Validacao, automacao, calculos |
| Documentacao tecnica | `references/` | Dominio especializado, padroes |
| Templates de output | `assets/` | Formatos fixos, boilerplates |
| Instrucoes de processo | `SKILL.md` corpo | Sempre — e o core |
| Avisos e armadilhas | `SKILL.md` corpo | Erros que o Claude comete sem orientacao |

**Enriquecimento Deep:** Os niveis de certeza do Study Bundle informam a Regra de Ouro. Selecione afirmações pertinentes ao trabalho. Para `verificada_no_escopo` e `provavel_forte`, registre a fonte e o limite de aplicação. Trate práticas populares sem validação como hipóteses e marque lacunas indeterminadas. Um material do autor pode comprovar seu método e ainda exigir evidência independente para alegações sobre resultados.

### Fase 3: Arquitetura

Selecionar padrao arquitetural. Consultar `references/arquiteturas.md`.

```
As etapas sao sequenciais e obrigatorias?
├── Sim → Fluxo de Trabalho
└── Nao → As operacoes sao independentes?
    ├── Sim → Baseado em Tarefas
    └── Nao → E sobre padroes/regras?
        ├── Sim → Referencia e Diretrizes
        └── Nao → Baseado em Capacidades
```

**Enriquecimento Deep:** O `skill_recommendations.architecture_pattern` do manifest pre-seleciona a arquitetura. Validar pela arvore de decisao acima. Se divergir, justificar e escolher o mais adequado.

### Fase 4: Implementacao

Antes de gerar o rascunho, identifique se haverá instalação ou atualização de hooks, scripts, código, bibliotecas, comandos ou integrações. Nesse caso, use `--with-installer` em `forge_init.py` ou `forge_pipeline.py`. Na revisão de uma skill existente, incorpore a mesma verificação ao instalador atual. Aplique [o protocolo de instalação](references/instalacao-portatil.md) também quando outra linguagem de programação for necessário. Uma skill só de instruções dispensa instalador.

Inicializar com `forge_init.py`:

```bash
python3 scripts/forge_init.py nome-da-skill --author "Nome do autor"
python3 scripts/forge_init.py relatorios --with-installer --author "Nome do autor"
python3 scripts/forge_init.py nome --path "./rascunhos" --author "Nome do autor"
python3 scripts/forge_init.py nome --from-dissection dissection-manifest.json --author "Nome do autor"
```

Em uma skill com estudo e dissecação, confira o manifesto e os documentos referenciados antes de criar o rascunho. O destino padrão é `Documentos/Skill Forge/rascunhos/<nome>`, com Documentos resolvido no destino. Use `--path` para outra pasta e `--local` somente para trabalhar diretamente no catálogo do projeto. Preserve rascunhos antigos. Complete o manual e o instalador, quando houver. Registre autor e data em `metadata` e atualize os recursos com `forge_inventory.py`. Consulte `references/frontmatter-exemplos.md`.

**Enriquecimento Deep:** O corpo da skill e escrito a partir de: `01-process-map.md` (esqueleto do workflow), `02-operational-principles.md` (principios), antipadroes do manifest (secao "Nao Faca"). Claims com `claude_knows: false` do manifest DEVEM estar no SKILL.md.

### Fase 5: Avaliacao & Benchmark

Se houver instalação, teste a cópia extraída em um perfil descartável. Confira a detecção antes da primeira alteração, os destinos, a repetição sem duplicar hooks e a interrupção segura em sistema sem suporte. Separe nas evidências os sistemas executados dos simulados. A validação de texto sozinha não comprova uma instalação.

Colete casos representativos como em `evals/evals.json`. Inclua um caso difícil e um pedido que deveria ficar fora da skill. Execute a comparação isolada conforme `references/avaliacao.md`. Confira se a skill certa foi carregada, examine as respostas e compare-as com o exemplo aprovado. Registre evidência por critério. Quando faltar nota, informe o número de casos pendentes. Na prestação de contas, identifique quem avalia e quais evidências essa pessoa ou agente recebe. O Avaliador (`agents/avaliador.md`) recebe o pedido, a resposta preservada de cada execução, os critérios e o resultado esperado. Ele registra em `grading.json` um trecho de evidência por critério. Antes disso, relate “executado, aguardando avaliação”. Para estimar cobertura de termos em estudos, consulte a seção abaixo.

### Fase 6: Iteracao

- Melhorar com base em padroes, nao em exemplos individuais
- Se um problema aparece em 1 eval, pode ser edge case
- Se aparece em 2+ evals, e padrao que precisa de correcao
- Parar quando: usuario satisfeito, feedbacks vazios, ou pass rate estabilizado
- Empacotar: `forge_package.py caminho/skill --output dist/`

**Enriquecimento Deep:** Na iteracao, e possivel voltar ao Stage A para re-estudar um sub-topico especifico que falhou nos evals. Isso gera um Study Bundle parcial que alimenta uma nova rodada do Forge sem refazer o pipeline inteiro.

---

## Fast Path (Score <= 0)

Quando o dominio e simples e bem documentado, pular Stages A e B. Executar diretamente:

1. Fase 1 (Descoberta) → 2. Fase 2 (Analise) → 3. Fase 3 (Arquitetura) → 4. Fase 4 (Implementacao) → 5. Fase 5 (Avaliacao) → 6. Fase 6 (Iteracao)

**Caminho direto ao Stage C sem estudo de dominio ou dissecacao.**

---

## Deploy em Projetos

Use a integração em projetos que precisem de instruções próprias. Comece simulando a alteração.

```bash
# Conferir o que será alterado em um projeto
python3 scripts/forge_deploy.py --project /caminho/projeto --dry-run

# Re-deploy em todos os projetos registrados
python3 scripts/forge_deploy.py --all --confirm-all --git-push

# Aplicar localmente após a conferência
python3 scripts/forge_deploy.py --project /caminho/projeto

# Listar projetos registrados
python3 scripts/forge_deploy.py --list

# Instalar triggers no CLAUDE.md global (pos-instalacao)
python3 scripts/forge_deploy.py --setup
```

A instalação global já permite descobrir a skill. Use a distribuição por projeto apenas quando o projeto precisar de instruções próprias. A descoberta depende do pedido e da descrição. O cadastro de gatilhos globais é opcional.

## Cobertura de termos

`forge_knowledge_accuracy.py --claims matriz.csv --output resposta.txt --score-file cobertura.json` procura termos das afirmações elegíveis. Para julgar fidelidade, compare a frase completa, inclusive condições e negações, com a fonte validada. Consulte `references/avaliacao.md`.

## Adaptacao por Ambiente

| Ambiente | Subagentes | Evals A/B | Visualizador | Otimizacao |
|----------|-----------|-----------|-------------|------------|
| Claude Code (CLI) | Paralelos | Completo | HTML local | Via `claude -p` |
| Claude.ai (Web) | Nao | Sequencial, sem baseline | Inline no chat | Manual |
| Cowork (Headless) | Sim | Completo | arquivo HTML | Via subprocess |

---

## Antipadroes

| Antipadrao | Por que e ruim | Fazer em vez disso |
|---|---|---|
| Descriptions vagas | Claude nao sabe quando ativar | Incluir cenarios concretos e formatos de arquivo |
| Explicar conceitos basicos | Desperdica tokens de contexto | So incluir conhecimento especifico do dominio |
| Instrucoes com "pode" ou "talvez" | Cria ambiguidade | Usar imperativo: "Fazer X" |
| Duplicar info entre arquivos | Inconsistencia e bloat | Uma fonte de verdade por conceito |
| Scripts nao testados | Falhas em producao | Testar com inputs variados antes de incluir |
| Sobreajustar para testes | Skill falha com prompts reais | Generalizar a partir de padroes |
| SKILL.md > 500 linhas | Consome contexto excessivo | Mover detalhes para references/ |
| Pular a Fase 5 | "Funciona" nao e evidencia | Rodar evals A/B para validar |
| Tratar opiniao como fato | Skill propaga erros | Registrar qualidade da fonte e certeza da afirmação separadamente |
| Resumir em vez de extrair | Conhecimento nao-acionavel | Extrair metodologia replicavel com steps concretos |

---

## Referencia de Scripts

| Script | Proposito | Uso |
|---|---|---|
| `forge_inventory.py` | Atualizar recursos relativos | `forge_inventory.py caminho-da-skill` |
| `forge_init.py` | Rascunho de nova skill | `forge_init.py nome [--path destino] [--local] [--with-installer] [--pipeline-mode X] [--from-dissection Y]` |
| `instalar_skills.py` | Instalação completa | `instalar_skills.py --dry-run` |
| `forge_validate.py` | Validacao estrutural + pipeline | `forge_validate.py caminho --verbose` |
| `forge_analyze.py` | Analise de skill existente | `forge_analyze.py caminho` |
| `forge_eval.py` | Executar evals A/B | `forge_eval.py --skill-path X --evals Y` |
| `forge_benchmark.py` | Agregar benchmarks + pipeline metadata | `forge_benchmark.py --workspace X --iteration N` |
| `forge_optimize.py` | Otimizar description | `forge_optimize.py --skill-path X --iterations 5` |
| `forge_report.py` | Gerar visualizador HTML | `forge_report.py --workspace X --iteration N [--previous-workspace Y]` |
| `forge_package.py` | Empacotar .skill | `forge_package.py caminho --output dist/` |
| `forge_deploy.py` | Distribuição opcional | `forge_deploy.py --project X --dry-run` ou `forge_deploy.py --all --confirm-all` |
| `forge_triage.py` | Triage Gate scorer | `forge_triage.py --topic X --signals Y --output Z` |
| `forge_pipeline.py` | Criar scaffolds do pipeline (estudo/dissecção são executados pelo agente LLM) | `forge_pipeline.py --topic X --workspace path/ [--path fast\|medium\|deep ou --signals sinais]` |
| `forge_knowledge_accuracy.py` | Comparar output vs claims validados (heurística por palavras-chave) | `forge_knowledge_accuracy.py --claims path/claims.csv --output path/output.txt --score-file knowledge_accuracy.json` |
| `estudador_save_bundle.py` | Salvar Study Bundle no workspace | `estudador_save_bundle.py --tema X --output Y --pipeline-mode full` |
| `estudador_normalize_sources.py` | Normalizar fontes para formato padrao | `estudador_normalize_sources.py --input X --output Y` |
| `dissector_extract.py` | Extracao auxiliar de dissecacao (nao e o executor do Stage B — o Stage B e executado pelo agente LLM usando `agents/dissector.md`) | `dissector_extract.py --study-bundle X --output Y` |
| `dissector_validate.py` | Validar Dissection Package | `dissector_validate.py --manifest X --verbose` |

## Referencia de Agentes

| Agente | Proposito | Input | Output |
|---|---|---|---|
| `triagista.md` | Classificar complexidade do dominio | Descricao + contexto | `triage.json` |
| `dissector.md` | Extrair metodologia replicavel | Study Bundle | Dissection Package + `dissection-manifest.json` |
| `avaliador.md` | Grading de assertions | Output + assertions | `grading.json` |
| `comparador.md` | Comparacao cega A/B | Dois outputs anonimos | `comparison.json` |
| `analisador.md` | Analise pos-comparacao | Winner/loser + transcricoes | `analysis.json` |
| `stage0-normalizer.md` | Classificar e normalizar input bruto | Conversa ou pesquisa bruta | Canonical State Bundle |

## Referencia de Documentos

| Documento | Conteudo |
|---|---|
| `references/arquiteturas.md` | 4 padroes arquiteturais com arvore de decisao |
| `references/checklist-qualidade.md` | Checklist de validacao em 9 categorias |
| `references/frontmatter-exemplos.md` | 3 formulas comprovadas de description |
| `references/padroes-codigo.md` | 8 padroes para documentar codigo |
| `references/instalacao-portatil.md` | Detecção do sistema, Documentos e validação do instalador |
| `references/schemas.md` | Schemas JSON para todos os dados |
| `references/protocolo-estudador.md` | Protocolo completo do Stage A (7 niveis) |
| `references/protocolo-dissector.md` | Protocolo completo do Stage B (8 fases) |
| `references/protocolo-stage0.md` | Protocolo completo do Stage 0 — classificador + 7 padroes de iteracao + Canonical State Bundle |
| `references/guia-triage.md` | Guia de triagem com exemplos praticos |
| `references/formatos-intermediarios.md` | Schemas de handoff entre stages |
