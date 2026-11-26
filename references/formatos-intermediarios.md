# Formatos entre as etapas

## Triagem

`triage.json` guarda `topic`, `signals` (objeto identificador → peso oficial), `total_score`, `route` (fast, medium ou deep), `override` (booleano) e `created_at`. O cálculo é feito por `forge_triage.py` e reutilizado pelo pipeline. Se a triagem tiver sido gravada, passe a mesma pasta e o mesmo tema ao pipeline. Para uma triagem nova, passe `--signals` com os identificadores avaliados ou `--path` com a rota escolhida.

## Estudo

`stage-a-study/<data>/<tema>/index.json` contém `topic`, `slug`, `generated_at`, `pipeline_mode` (full ou abbreviated), `method_version`, `status`, `certainty_summary` e `files`. Os históricos podem usar `tema`, `certeza_resumo` e `arquivos`. Um estudo abreviado tem 00-contexto.md, 01-matriz-afirmacoes.csv e 02-fontes.json; um completo inclui também os documentos 03 a 08. O caminho rápido dispensa o estudo.

A matriz usa `claim_id,afirmacao,nivel_certeza,fonte`. Arquivos históricos podem usar `certeza` e `fontes`. Use os identificadores `verificada_no_escopo` (historicamente `verdade_absoluta`; reavalie a sustentação antes de reaproveitar), `provavel_forte`, `provavel_fraca`, `popular_sem_validacao` e `indeterminado`. Atribua o nível à afirmação depois de examinar as fontes.

O inventário de fontes pode ser uma lista, um objeto com `fontes` ou um inventário legado `etapas → arquivos`. O normalizador mantém as informações de origem e gera uma linha por associação entre fonte e afirmação. Uma fonte sem afirmação associada recebe `claim_id: null`; sem classificação recebe `nivel: nao_classificada`. A ferramenta não valida a autoridade declarada pelo autor.

## Dissecação

`stage-b-dissection/<data>/<tema>/dissection-manifest.json` usa o modelo distribuído em `assets/template-dissection/manifest-template.json`. A pasta do manifesto é a base para resolver `study_bundle_path` e os documentos de `extracted_methodology`. Cada uma das cinco funções tem um documento com conteúdo. As recomendações ficam dentro de `skill_recommendations`.

| Identificador de arquitetura | Uso |
|---|---|
| workflow | Fluxo de trabalho sequencial |
| task-based | Tarefas independentes |
| reference | Referência e diretrizes |
| capability-based | Capacidades relacionadas |

Complexidade aceita: `simple`, `moderate`, `complex`. Um rascunho leva `status: scaffold`. Ao concluir, confira os cinco documentos e registre `status: complete`. Para verificar um manifesto histórico, use o validador na pasta real. Um diagnóstico de material ausente exige recuperar o documento original ou repetir a etapa. Mantenha os originais e as ressalvas na migração.

## Resumo das pastas

`pipeline-summary.json` descreve a preparação da estrutura. Guarda `topic`, `slug`, `route`, `route_override`, `created_at`, `status: scaffold-created` e `stages`. Cada valor de `stages.triage`, `study`, `dissection` ou `forge` é um caminho relativo à pasta do resumo ou `null` quando a rota dispensa a etapa. Leitores de execuções históricas também aceitam caminhos absolutos. Os resultados de qualidade são registrados separadamente pelos testes.
