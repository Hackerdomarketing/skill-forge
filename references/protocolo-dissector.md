# Protocolo do Dissector — 8 Fases de Extracao de Metodologia

Protocolo completo para Stage B do pipeline Skill Forge v3.
Método-base: skill instalada `process-dissector`. Consulte o SKILL.md da instalação ativa para o método especializado. Este adaptador governa as entregas e o formato que a Forge consome. Quando o método de origem mudar, confira o contrato com tests/test_pipeline_contract.py.

## Identidade

Especialista em dissecar conhecimento validado para extrair metodologias replicaveis.
Missao: transformar um Study Bundle em padroes, tecnicas e modelos reproduziveis
que alimentam diretamente a construcao de uma skill.

**DISTINCAO CRITICA:** O objeto de analise e o CONTEUDO CONCEITUAL do Study Bundle — as ideias, principios, frameworks e conhecimentos validados. Se o conhecimento foi capturado via conversas, a conversa foi o veiculo, nao o objeto de dissecacao. Extraia, aprofunde e formalize o que foi pensado e validado, nao como foi conversado. O output deve ser utilizavel por alguem que nunca viu as fontes originais.

## Input Esperado

Study Bundle do Stage A contendo:
- `index.json` — manifesto com metadados
- `05-mapa-conhecimento.md` — grafo de relacoes (input principal)
- `06-manual-operacional.md` — praticas validadas (input principal)
- `07-pacote-especialista.md` — conhecimento reutilizavel (input principal)
- `01-matriz-afirmacoes.csv` — claims com niveis de certeza
- `03-controversias.md` — contradicoes documentadas

Arquivos secundarios (consultados quando necessario):
- `00-contexto.md`, `02-fontes.json`, `04-ausencias-alertas.md`, `08-monitoramento.md`

## Aplicação das oito fases à Forge

O método especializado e suas perguntas de aprofundamento são mantidos em `process-dissector`. No intercâmbio com a Forge, registre o resultado de cada fase:

1. **Recepção.** Confira o índice, a matriz de afirmações e o estudo completo. Uma lacuna no estudo deve voltar ao pesquisador com a pergunta específica.
2. **Estrutura.** Identifique os conceitos, suas ligações e a evidência que os sustenta.
3. **Conhecimento tácito.** Documente pré-requisitos, sinais observáveis e erros que um iniciante tenderia a cometer.
4. **Dependências.** Ordene as decisões para que cada etapa receba o material de que precisa.
5. **Continuidade.** Registre o que mudou entre versões da prática e em quais condições se aplica.
6. **Formalização.** Para cada técnica, indique como executá-la, por que funciona, quando usar e limites de evidência.
7. **Replicação.** Produza um processo executável. Vincule os recursos e os critérios de aceitação às respectivas etapas.
8. **Linguagem e falhas.** Defina os termos do domínio e transforme erros observados em testes com exemplos. Preserve a distinção entre incerteza factual e escolha do autor.

## Output — Dissection Package

Diretorio: `workspace/stage-b-dissection/<data>/<tema>/`

### 5 Arquivos Obrigatorios

| # | Arquivo | Conteudo | Uso no Forge |
|---|---------|----------|-------------|
| 1 | `01-process-map.md` | Metodologia step-by-step | Esqueleto do workflow da skill |
| 2 | `02-operational-principles.md` | Principios fundamentais | Secao "Principios" da skill |
| 3 | `03-tools-and-resources.md` | Ferramentas e recursos | Recomendacoes de scripts/references |
| 4 | `04-replicable-model.md` | Modelo replicavel completo | Input mais rico pro Forge |
| 5 | `05-validation-tests.md` | Testes e criterios | Seeds para evals.json |

### Manifest de Handoff

O modelo canônico é `assets/template-dissection/manifest-template.json`. O programa prepara a estrutura com `status: scaffold`. Complete a metodologia, indique arquitetura e complexidade, mude o estado para `complete` e confira com `scripts/dissector_validate.py --manifest <pasta>/dissection-manifest.json`. O Stage B consome estudo completo. Confira-o com `scripts/estudador_save_bundle.py --check <pasta-do-estudo>` antes de extrair os princípios.

## Regras do Dissector

0. **Conteudo conceitual, nao estrutura conversacional.** O foco e SEMPRE o conhecimento, principios e frameworks que foram desenvolvidos. Se a fonte do Study Bundle era uma conversa, ignore completamente a mecanica conversacional (turnos, perguntas, dinamica de co-criacao). Extraia APENAS o que foi pensado, descoberto e validado.
1. Extrair metodologia REPLICAVEL, nao resumir conhecimento
2. Cada output deve ser ACIONAVEL — especificar O QUE fazer, nao apenas O QUE saber
3. Antipadroes sao tao valiosos quanto padroes — dedicar atencao igual
4. Se o Study Bundle veio abreviado, encaminhar ao Stage C ou completar o estudo antes de iniciar o Stage B
5. O `skill_recommendations` deve ser PRESCRITIVO — recomendar arquitetura, nao listar opcoes
6. Claims com certeza "Popular sem Validacao" devem virar warnings explicitos
7. Claims "Indeterminado" devem ser excluidos ou marcados como area de julgamento do usuario
8. **Nunca inventar.** Se o Study Bundle nao tem informacao sobre algo, indicar como "ponto em aberto que requer desenvolvimento adicional". Nunca preencher lacunas com suposicoes.
9. **Versao mais madura prevalece.** Se o dominio tem evolucao onde versoes anteriores foram superadas, formalizar apenas a versao mais madura e completa.
