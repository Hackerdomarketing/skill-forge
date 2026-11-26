# Como provar a qualidade de uma skill

Prepare pedidos reais em `evals/evals.json`. Para cada pedido, descreva o resultado esperado e escreva critérios observáveis. Guarde exemplos aprovados na skill quando o executor precisar compará-los com a própria entrega. As comparações entre versões devem receber os mesmos pedidos e materiais.

### Executar e avaliar

A partir da pasta da Forge, substitua os caminhos do exemplo:

~~~bash
python3 scripts/forge_eval.py --skill-path /caminho/skill --evals /caminho/skill/evals/evals.json --workspace /caminho/rodadas --iteration 1 --grade
python3 scripts/forge_benchmark.py --workspace /caminho/rodadas --iteration 1
python3 scripts/forge_report.py --workspace /caminho/rodadas --iteration 1
~~~

Para comparar com uma versão aprovada, acrescente `--baseline-skill /caminho/versao-aprovada` ao primeiro comando. As duas versões precisam estar disponíveis em pastas distintas. Escolha outro número em `--iteration` para repetir uma rodada. Para trabalhos demorados, use a execução em segundo plano da ferramenta hospedeira e acompanhe seu registro até a conclusão. Exemplo em um shell:

~~~bash
python3 -u scripts/forge_eval.py --skill-path /caminho/skill --evals /caminho/casos.json --workspace /caminho/rodadas --iteration 2 --timeout 900 --grade > /caminho/rodadas/iteration-2.log 2>&1 &
~~~

Cada caso comparado e avaliado usa até seis chamadas ao Claude (dois executores, dois avaliadores, uma comparação cega e uma análise). Sem `--grade`, as duas respostas são guardadas e a nota fica pendente. Ao receber uma falha, consulte `stderr.txt` do braço ou `review-error.txt` do caso. Falha no isolamento invalida o par. Reabra o relatório em `iteration-N/report.html` depois de agregar as notas. Os tamanhos das amostras aparecem junto das medidas.

### Avaliar respostas já salvas

Quando a rodada isolada tiver terminado, use os mesmos caminhos e número de iteração, trocando `--grade` por `--grade-existing`. O programa confere o pedido, identifica a versão usada, lê os dois textos e grava as notas e os pareceres que faltarem. Uma repetição reutiliza os julgamentos compatíveis e preserva as respostas. Consulte `grading-summary.json` para confirmar a conclusão de todos os casos antes de gerar o comparativo.

Casos históricos podem trazer `expected_assertions` com `id`, `description` e `weight`, mais `max_score` e `pass_threshold`. A pontuação soma os pesos dos critérios atendidos. Se seis pontos bastam para aprovar um caso de nove pontos, seis pontos aprovam o caso e a nota exibida é 6/9. Critérios simples têm peso um e exigem todos os itens por padrão. O máximo declarado deve bater com a soma dos pesos.

### O que foi testado

O Claude inicia em uma pasta temporária. O plugin local contém o manual exato da candidata e os mesmos recursos públicos incluídos no pacote distribuível. O arquivo de casos também faz parte da impressão digital, mas a leitura do gabarito durante a execução invalida o teste. A entrada rejeita anexos idênticos ao arquivo que contém os casos. O executor tem acesso de leitura à pasta de trabalho. O executor recusa expansões dinâmicas de comandos, ganchos e subprocessos de agente declarados na skill. Skills que precisam executar programas, gravar arquivos ou consultar serviços exigem um teste funcional separado e autorizado no ambiente adequado. O teste de leitura mede a resposta, o uso da skill e os critérios que podem ser verificados nessa resposta.

Os dois braços usam a mesma configuração restrita, sem incorporar arquivos pessoais de instruções, servidores externos ou permissões de escrita. A ferramenta registra as skills e ferramentas expostas. Cada uso obrigatório da candidata exige a chamada nativa da skill e sua confirmação com sucesso. No controle sem candidata, ficam apenas as skills internas do Claude. O relatório da rodada registra a impressão digital do manual e do material de apoio testados.

Na versão 2.1.332 do Claude Code, a opção `--bare` retirou a ferramenta Skill do pedido ao provedor. O executor usa `--restricted`, fontes de configuração vazias, instruções automáticas desligadas e separação das pastas para permitir ativação nativa e preservar a autenticação da sessão. A lista de skills internas verificadas está em `scripts/forge_eval_runtime.py`. Uma versão que acrescente outras exige confirmar sua origem antes de aceitar os resultados. A presença de um arquivo anexado depende de leitura local dentro da pasta temporária. A opção `--file` do Claude recebe identificadores de arquivos remotos.

### Medir a descrição e a fidelidade

~~~bash
python3 scripts/forge_optimize.py --skill-path /caminho/skill --queries-file /caminho/consultas.json --iterations 2 --seed 7
~~~

Separe consultas positivas e negativas próximas ao tema, pelo menos duas de cada. O otimizador observa a ativação nativa espontânea. Ele mede a descrição original, ajusta a candidata usando o grupo de treino e compara a melhor candidata com a original no grupo reservado. Uma chamada que falhe interrompe a inferência. Empates preservam a descrição original. O processo grava uma sugestão para revisão humana. Cada consulta consome uma chamada por descrição avaliada. Comece com uma rodada pequena.

Para examinar se o vocabulário de afirmações com fonte aparece no resultado, use:

~~~bash
python3 scripts/forge_knowledge_accuracy.py --claims /caminho/01-matriz-afirmacoes.csv --output /caminho/resposta.txt --score-file /caminho/rodadas/knowledge_accuracy.json
~~~

Leia a resposta e confirme os fatos com critérios e evidências. Cobertura lexical alta também pode ocorrer quando a resposta inverte o significado. Preserve o histórico de resultados sem isolamento como material de diagnóstico. Use as rodadas isoladas e pontuadas para decidir se a skill melhorou.

Referências oficiais consultadas: [opções do Claude Code](https://code.claude.com/docs/en/cli-reference) e [medição de ativação da skill-creator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/scripts/run_eval.py) e [contexto dinâmico de skills](https://code.claude.com/docs/en/skills#inject-dynamic-context).
