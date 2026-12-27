# Instalação no computador do cliente

Aplique estas regras ao criar, ajustar ou distribuir qualquer skill que prepare pastas ou instale componentes. Para uma skill só de texto, entregue o manual e os recursos necessários. Evite instalar dependências só para descobrir o sistema.

## Primeiro passo do instalador

1. Detecte o sistema no processo que fará a instalação. Em Python, use `detectar_sistema()` de `scripts/forge_platform.py`. A função converte Darwin em macOS e reconhece Linux e Windows. Se o sistema for desconhecido, interrompa antes de downloads, gravações ou alterações. Não pergunte ao cliente qual sistema ele usa.
2. Resolva os caminhos no perfil de destino. Confira os executáveis disponíveis, suas versões, permissões e a arquitetura se houver binários. Inclua essa verificação em atualizações e reparos. Em execução remota, contêiner ou WSL, identifique onde o aplicativo executará os hooks. Se for outro ambiente, rode a verificação nesse destino antes de aplicar mudanças.
3. Prepare o plano para aquele sistema. Mostre os arquivos, integrações e comandos escolhidos em `--dry-run` sem alterar a máquina. Se o recurso for incompatível, explique a dependência que falta e pare antes da primeira alteração. Use um interpretador disponível e passe caminhos como argumentos separados, inclusive com espaços e acentos.
4. Aplique as alterações autorizadas. Preserve entradas existentes, evite hooks duplicados, guarde uma cópia das configurações alteradas e reverta em caso de falha. Teste o comando registrado a partir de outra pasta e informe o destino real.

## Escolha de pasta

| O que será salvo | Destino |
|---|---|
| Pasta indicada pelo cliente | Respeite o caminho permitido e confirme que é utilizável. |
| Projetos, rascunhos, relatórios e outros arquivos de uso direto | Resolva Documentos e use uma subpasta por ferramenta. Para a Forge, use `Skill Forge/rascunhos/<nome>`. |
| Instalação existente | Reutilize o destino conhecido. A Forge conserva o Criador de Projetos em `VSCODE/CRIADOR-DE-PROJETOS` quando já existe em Documentos. Novas instalações usam `CRIADOR-DE-PROJETOS` diretamente em Documentos. |
| Catálogo de skills, hooks e configurações | Siga a convenção documentada do aplicativo. O [Claude Code](https://code.claude.com/docs/en/skills) usa `~/.claude/skills/<nome>/` no perfil e `.claude/skills/<nome>/` no projeto. |
| Segredos, cache, arquivos temporários e estado interno | Use o cofre ou diretório técnico adequado. Documentos pode estar sincronizado. |

Nunca suponha que o nome visível “Documentos” seja o nome do diretório no disco. Não fixe nome de usuário, unidade, editor ou pasta do autor.

| Sistema | Como resolver Documentos | Exemplo de execução se o interpretador estiver disponível |
|---|---|---|
| Windows | [Pasta conhecida do Windows](https://learn.microsoft.com/en-us/windows/win32/api/shlobj_core/nf-shlobj_core-shgetknownfolderpath) com `FOLDERID_Documents`, inclusive em outra unidade ou no OneDrive | `py -3 scripts/instalar.py --dry-run` no PowerShell |
| macOS | [Documents do perfil](https://developer.apple.com/documentation/foundation/url/documentsdirectory) com `Path.home() / "Documents"` para o processo local | `python3 scripts/instalar.py --dry-run` |
| Linux | [Configuração XDG](https://wiki.freedesktop.org/Software/xdg-user-dirs/) em `user-dirs.dirs`. Na ausência da configuração, use Documents ou a pasta Documentos existente. | `python3 scripts/instalar.py --dry-run` |

Se a pasta estiver desativada, indisponível ou sem permissão, não grave na raiz do perfil nem em outra pasta arbitrária. Explique o problema e aceite uma pasta indicada por `--documents` no instalador ou `--path` na criação. Resolva Documentos somente quando necessário.

## Como incluir um instalador

Gere a skill com `--with-installer`. O modelo leva dois arquivos junto com a skill e usa apenas a biblioteca padrão do Python 3.10 ou superior.

- `scripts/forge_platform.py` contém a detecção e a resolução de pastas. Mantenha a cópia no pacote para a skill funcionar sem a Forge.
- `scripts/instalar.py` mostra o sistema e a pasta em simulação. Substitua a interrupção “Instalador incompleto” pelas ações específicas. Preserve a chamada inicial a `detectar_sistema()`. Faça o plano incluir o que será aplicado. Remova a consulta a Documentos para componentes puramente técnicos. Atualize o manual com as instruções finais.

Para revisar uma skill existente, integre a detecção ao ponto de entrada atual. Em outra linguagem, use APIs equivalentes e preserve as mesmas verificações. Quando um hook for registrado pelo próprio aplicativo, faça a verificação antes de habilitá-lo e use um comando compatível com o ambiente em que o hook será chamado.

## Testes de entrega

Teste o pacote extraído sem depender da árvore de desenvolvimento. Inclua um perfil com espaços e acentos, uma pasta redirecionada, instalação repetida e uma falha de dependência. Simule sistema desconhecido e verifique que nenhum arquivo ou hook foi criado. Confira um caso só de texto. Registre o que rodou em cada sistema e quais situações foram simuladas. O validador reconhece o modelo incompleto e verifica a documentação da instalação. O comportamento exige um teste funcional.
