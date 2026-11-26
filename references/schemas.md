# Schemas JSON — Skill Forge

Schemas para padronizar dados de evals, grading, benchmarks e comparações.

## evals.json

~~~json
{"skill_name":"minha-skill","evals":[{"id":"pedido-1","prompt":"Um pedido real","expected_output":"Resultado esperado","files":[],"assertions":["Apresenta a evidência."]}]}
~~~

Os arquivos são relativos à pasta de evals.json ou absolutos. IDs aceitam letras, números, hífen e sublinhado. O prefixo histórico `eval-` é normalizado uma vez. Critérios históricos como `{"text":"...","type":"content"}` são aceitos. Usar pelo menos um critério por caso para `--grade`. Casos com `expected_assertions` preservam `id`, `description`, `weight`, `max_score` e `pass_threshold`. Use um único conjunto de critérios em cada caso.

## timing.json e eval_summary.json

Cada braço grava duração em milissegundos, `total_tokens` da resposta do Claude (nulo quando indisponível), `usage`, código de saída, prompt, critérios, nome e ativação da skill, recursos disponíveis, `skill_sha256` do manual e `snapshot_sha256` do conjunto testado. A falha de avaliação posterior fica em `review_error`. A rodada guarda `isolated_evaluation`, pasta candidata, `baseline_skill` (nula para controle sem skill), casos e estados de execução. Um erro em qualquer parte também gera `erro`.

## grading.json

~~~json
{"expectations":[{"text":"Apresenta a evidência.","passed":true,"evidence":"Trecho observado."}],"passed":true,"score":1.0,"assertions_passed":1,"assertions_total":1,"feedback":""}
~~~

O avaliador emite critérios e evidências. O programa registra `points`, `rubric` e `output_sha256`; calcula a nota como pontos obtidos divididos pelo máximo e a aprovação pelo limiar. Leituras históricas aceitam `assertivas` ou totais agregados válidos. Um arquivo ausente ou incompatível leva a **sem nota**.

## comparison.json e analysis.json

O comparador recebe apenas os textos A/B sorteados, o pedido e os critérios. Ele devolve `winner` (A, B ou tie), `reasoning` e sua rubrica. O executor registra `mapping` depois da comparação. O analisador recebe as evidências e grava `summary` e `recommendations` (lista de ações com base observável). Cada caso guarda seus próprios pareceres.

## benchmark.json

Os campos da raiz são `workspace`, `iteration`, `total_evals`, `with_skill`, `without_skill`, `delta` e, se disponíveis, `pipeline_metadata`. Para preservar leitura histórica, `without_skill` também é o controle quando representa a versão anterior especificada em `eval_summary.json`.

Cada braço contém `pass_rate` (aprovação por caso), `scores` (fração de critérios atendidos), `timing_ms`, `tokens` e `per_eval` (objeto por ID). Cada medida contém `mean`, `stddev`, `count`, e, quando há observações, `min` e `max`. Sem observações, a média e o desvio são nulos. A diferença usa somente casos presentes nos dois braços.

~~~json
{"delta":{"pass_rate":{"absolute":0.25,"percentage":50.0,"pairs":4}}}
~~~

`absolute` é nulo sem pares e `percentage` é nulo quando a média da base é zero. Os resultados são descritivos. Para replicar uma rodada, use outra iteração e preserve a anterior.

## feedback.json

~~~json
{"pedido-1":"O exemplo atende ao critério; revisar a legenda."}
~~~

Salve o arquivo baixado pelo leitor em `iteration-N/feedback.json` e gere o relatório novamente. O leitor restaura os comentários. A ausência de comentários significa que nenhuma opinião foi registrada.

## trigger_evals.json e optimization_report.json

~~~json
[{"id":1,"query":"Pedido típico do usuário","should_trigger":true,"reason":"Dentro do escopo"}]
~~~

Inclua ao menos dois pedidos positivos e dois próximos do tema que devam ficar fora. O programa também aceita o formato histórico `{"queries":[{"prompt":"...","should_trigger":true}]}`. O relatório compara a descrição original e a candidata em casos reservados. Um empate mantém a original.

## Cobertura lexical

`knowledge_accuracy.json` é o nome de arquivo histórico. O conteúdo novo usa `metric: lexical_coverage`, `score`, `claims_total`, `claims_found` e `claims_missing`. A medida indica sobreposição de vocabulário entre a resposta e afirmações selecionadas com origem identificada. Uma afirmação contraditória pode ter palavras coincidentes. O julgamento de fidelidade exige revisão por critério com evidência.

## Schemas do Pipeline v3

Consulte `formatos-intermediarios.md` para os contratos de triagem, estudo, dissecação e resumo das pastas.
