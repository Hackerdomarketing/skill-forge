# Transferência de três skills filhas para o Claude

A Forge publicada foi usada como construtora em sessões reais do Claude. Cada filha foi finalizada, validada, empacotada, extraída e usada em novas sessões. Os dados e as políticas são de exercício. Os critérios e os gabaritos ficaram fora do pacote, fixados antes da construção. Cada agente receptor recebeu apenas os insumos operacionais e a distribuição da filha. O controle recebeu o mesmo pedido sem a distribuição. Uma sessão adicional por nível testou a ativação espontânea.

| Rota e tarefa | Como foi construída | Primeira entrega válida | Conteúdo correto | Controle válido | Ativação espontânea e formato |
|---|---|---|---|---|---|
| Rápida — rotear chamados | Triagem −2; construção direta | 3/3 | 3/3 | 0/3 | Ativou e entregou corretamente |
| Intermediária — conciliar estoque | Triagem +1; estudo abreviado com 3 documentos | 1/3 | 3/3 | 0/3 | Ativou; acrescentou marcação ao JSON |
| Profunda — aplicar regras de ingressos | Triagem +3; estudo de 9 documentos e dissecação de 5 | 1/3 | 3/3 | 0/3 | Ativou; acrescentou explicação ao JSON |

A decisão e o formato eram critérios distintos. O contrato exigia uma única resposta JSON diretamente legível. Na primeira rodada, quatro das nove respostas continham a decisão correta, mas exigiriam limpeza antes do uso. Nas revisões, o construtor recebeu a falha de formato. Três novos casos por filha foram definidos antes da edição e mantidos fora do contexto do construtor. Nos mesmos casos novos, a intermediária passou de 0/3 na versão original para 3/3 na revisada, e a profunda de 2/3 para 3/3. Na profunda também foi registrada a leitura efetiva das três circulares.

As três tarefas são diferentes e têm amostras pequenas; este ensaio verifica a transferência de cada política. Não mede qual rota seria melhor para a mesma tarefa. A rápida contém instruções conflitantes para dois chamados simultâneos; a intermediária ainda contém uma regra ambígua para a saída de estoque de um local criado após o saldo inicial. Esses achados exploratórios ficaram fora das notas originais. A versão instalada da Forge não foi modificada.

## Pacotes de exemplo e evidências

- Rápida: [roteamento de chamados](fast/v1/roteador-aurora.skill).
- Intermediária: [primeira versão](medium/v1/conciliador-g17.skill) e [versão revisada](medium/v2/conciliador-g17.skill).
- Profunda: [primeira versão](deep/v1/bilhete-do-farol.skill) e [versão revisada](deep/v2/bilhete-do-farol.skill).

Os [resultados individuais](respostas.json) preservam a resposta bruta, o critério e a decisão. O [inventário dos pacotes](pacotes.json) identifica cada versão pelo SHA-256. O ensaio usou a Forge da revisão `feb5882`. As orientações de conferência de formato e escopo foram incorporadas depois da medição.
