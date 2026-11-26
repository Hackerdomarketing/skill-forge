# Plano de correção da Skill Forge

Preservar a Skill Forge original e as versões criadas deliberadamente. Trabalhar numa cópia do repositório e manter o histórico dos usuários fora da distribuição.

1. Isolar as avaliações, verificar a versão candidata, distinguir falha de execução, falta de nota e reprovação. Unificar avaliação, relatório e comparação de versões. Testar com casos conhecidos.
2. Proteger instalação, atualização de instruções, registro de projetos e publicação. Exercitar falhas em diretórios temporários.
3. Alinhar triagem, estudo e dissecação. Provar que os produtores e leitores aceitam os mesmos arquivos e que repetir a preparação preserva conteúdo.
4. Completar autoria, referências portáveis, validação de rascunhos, edição de skills existentes e distribuição. Conferir o pacote extraído.
5. Executar a suíte integrada, verificar as alterações, sincronizar a instalação original e publicar a correção no GitHub.

## Escopo da publicação

| Itens da revisão | Entrega e verificação |
|---|---|
| C1, C5, C7, C12, I1, I2, I15, I34 | Instalação em etapas, cópias fora do catálogo ativo, atualização por título exato e envio limitado às mudanças escolhidas. Ensaios em instalações e repositórios descartáveis. |
| C2–C4, C6, C13, C15, I5, I8, I14, I23, I32, I33 | Comparar versões exatas em sessões com inventário registrado. Medir ativação com evento da ferramenta. Conferir notas, cobertura, empates, erros e comentários. Preservar a interface da Forge e aproveitar o princípio de ativação observada da skill-creator. |
| C8, C10, I3, I4, I6, I7, I20–I22, I31, M2, M7–M9 | Um contrato para cada etapa, preparação repetível e referências portáveis. Testar a passagem de uma etapa para outra. Para recuperar materiais históricos, consultar legado.md. |
| C9, C11, C14, I9–I13, I16–I19, I24–I30, M1, M3–M5, M10 | Rascunho isolado, reedição delimitada, autoria e data verificadas, inventário relativo, lista explícita de arquivos distribuíveis e pacote validado antes de substituir o anterior. Conferir os exemplos de uso e o pacote extraído. |
| M6 e materiais locais históricos | Preservar nomes antigos, identificadores e resultados para rastreabilidade. Nas novas execuções usar identificadores únicos e rodadas separadas. |

## Critérios de aceite

- Uma aprovação conhecida chega ao relatório como aprovação. A ausência de nota permanece identificável e não entra na média.
- O controle roda sem a candidata. A execução com a candidata identifica a skill e registra confirmação da ferramenta.
- Uma atualização que falha mantém a instalação recuperável. Um pacote que falha ao gravar mantém intacto o pacote anterior.
- Um rascunho sem autor ou com instruções pendentes é recusado. O pacote final abre em outra pasta, com referências utilizáveis e sem materiais internos.
- A origem publicada, o pacote extraído e a instalação local são conferidos por conteúdo. Os materiais privados de pesquisa e os resultados individuais de usuários ficam fora do repositório.

## Repetir a verificação de uma versão

Na raiz do repositório, com Python 3.10 ou superior e a dependência de requirements.txt instalada, execute:

```sh
python3 scripts/forge_validate.py . --verbose
python3 scripts/forge_package.py . --output .
python3 -m unittest discover -s tests
```

O último comando também compara cada arquivo do pacote com a origem e abre a skill após extraí-la em uma nova pasta. Para verificar a ativação e a avaliação com uma sessão real do Claude, siga references/avaliacao.md. Guarde respostas, notas e relatórios no seu workspace privado.
