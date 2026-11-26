# Recuperação de estudos e dissecações antigos

Faça a conferência sobre uma cópia do trabalho. Guarde os arquivos originais e registre de onde veio cada documento recuperado. A preparação de pastas cria rascunhos e deve acontecer em uma cópia de destino.

1. **Conferir o estudo.** Rode `python3 scripts/estudador_save_bundle.py --check <pasta-do-estudo>`. Confira também escopo, datas, fontes e afirmações. O formato novo é descrito em `references/formatos-intermediarios.md`. Um índice ausente pode ser reconstruído a partir dos documentos preservados, com os arquivos realmente presentes e o modo de estudo efetivamente executado.
2. **Conferir a dissecação.** Rode `python3 scripts/dissector_validate.py --path <pasta-da-dissecacao>`. Abra os documentos e identifique a função de cada um. Relacione-os aos cinco papéis no manifesto da cópia. Um arquivo extra pode conter material complementar válido. Se houver duas versões, registre qual alimenta a construção e a razão da escolha.
3. **Recuperar as lacunas e testar.** Procure primeiro os materiais originais ou cópias autorizadas. Se faltar a evidência de uma afirmação, marque-a como indeterminada e refaça a parte pertinente do estudo. Se faltar um documento indispensável, registre a pendência e interrompa naquele ponto. Após preencher a cópia, repita as conferências, gere uma filha em uma pasta de teste e abra as cinco referências a partir da filha.

O relatório deve indicar quais arquivos foram recuperados, quais foram reconstruídos com evidência e quais continuam pendentes. O estado `complete` exige conferência do conteúdo.
