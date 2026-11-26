# Estudo de domínio na Forge

O método dos sete níveis pertence à skill `estudador`. Quando disponível, abra o SKILL.md dessa skill na instalação ativa. Este adaptador define os arquivos e os critérios de aceitação específicos da Forge. Em instalações sem o Estudador, aplique o roteiro abaixo e registre no contexto os limites das consultas realizadas.

## Execução

1. Delimite a pergunta, o escopo de cada afirmação e as incertezas.
2. Identifique fontes primárias relevantes e fontes independentes. Documente autoria, data, interesses e origem comum. Um manual próprio prova como seu autor descreve o método. Superioridade, popularidade, eficácia e causalidade exigem evidência própria. Um vendedor pode documentar seu produto; seus textos promocionais, sozinhos, não demonstram resultados gerais.
3. Confronte cada afirmação crítica com evidência favorável e contrária. No modo completo, procure três fontes independentes quando a afirmação admitir verificação externa. No abreviado procure duas e declare lacunas. Se as evidências divergem, explicite condições e mantenha a dúvida aberta. A classificação Ouro/Prata/Bronze/Ferro/Chumbo descreve a procedência em relação à pergunta. Uma fonte Ouro não confere certeza automática.
4. No modo completo, examine os limites, as exceções e as dependências.
5. Verifique onde deveria existir evidência ausente.
6. Escreva o mapa de conhecimento, o manual e o pacote especialista.
7. Registre fontes a acompanhar e gatilhos para revisão.

## Entrega e prova

O modo abreviado executa os níveis 1–3. Entregue contexto (00), matriz de afirmações (01), fontes (02) e índice. O modo completo executa os sete níveis e entrega os nove arquivos 00–08 e o índice. Os nomes e campos estão em `formatos-intermediarios.md`. Um caso fora do escopo recebe justificativa no contexto.

Em ambos os modos, confira escopo, independência das fontes, contradições, grau de certeza por afirmação, limitações e persistência das evidências. No completo, confira também busca por ausência, mapa, manual/pacote e plano de acompanhamento. Registre a evidência das verificações no contexto. Ao terminar, atualize `index.json` com `status: complete` e rode `python3 scripts/estudador_save_bundle.py --check <pasta-do-estudo>`. Esta conferência detecta arquivos faltantes e rascunhos; a avaliação factual depende da leitura das fontes.

Use as chaves de certeza da matriz descritas em `formatos-intermediarios.md`. Um fato diretamente verificado vale para o escopo, versão e data registrados. Trabalhos históricos que chamavam esse nível de “verdade absoluta” exigem reavaliação antes de sustentar uma nova conclusão.
