#!/usr/bin/env python3
"""
Forge Validate — Valida estrutura e conteúdo de uma habilidade

Uso:
    forge_validate.py <caminho-da-habilidade> [--verbose]

Exemplos:
    forge_validate.py ./minha-habilidade
    forge_validate.py ./minha-habilidade --verbose

Verifica:
    - Estrutura de arquivos
    - Frontmatter YAML
    - Qualidade da descrição
    - Referências a recursos
    - Ausência de arquivos desnecessários
"""

import ast
import sys
import re
import yaml
from pathlib import Path
from datetime import date
from forge_common import recurso_publico, split_frontmatter


class Validador:
    """Validador de habilidades com coleta de erros e avisos."""
    
    def __init__(self, caminho: Path, verbose: bool = False):
        self.caminho = caminho
        self.verbose = verbose
        self.erros: list[str] = []
        self.avisos: list[str] = []
        self.frontmatter: dict = {}
        self.skill_md_content: str = ""
    
    def erro(self, mensagem: str):
        self.erros.append(mensagem)
        if self.verbose:
            print(f"  ❌ {mensagem}")
    
    def aviso(self, mensagem: str):
        self.avisos.append(mensagem)
        if self.verbose:
            print(f"  ⚠️  {mensagem}")
    
    def sucesso(self, mensagem: str):
        if self.verbose:
            print(f"  ✅ {mensagem}")
    
    def validar(self) -> tuple[bool, str]:
        """Executa todas as validações e retorna resultado."""
        
        if self.verbose:
            print(f"\n🔍 Validando: {self.caminho}\n")
        
        # Verificar existência
        if not self.caminho.exists():
            return False, f"Caminho não existe: {self.caminho}"
        
        if not self.caminho.is_dir():
            return False, f"Caminho não é um diretório: {self.caminho}"
        
        # Executar validações
        self._validar_estrutura()
        self._validar_skill_md()
        if self.erros:
            return False, "; ".join(self.erros)
        self._validar_frontmatter()
        self._validar_descricao()
        self._validar_corpo()
        self._validar_pipeline()
        self._validar_scripts()
        self._validar_instalacao()
        self._validar_references()
        self._validar_assets()
        self._validar_arquivos_indesejados()
        
        # Resultado
        if self.erros:
            mensagem = f"{len(self.erros)} erro(s) encontrado(s)"
            if self.avisos:
                mensagem += f", {len(self.avisos)} aviso(s)"
            return False, mensagem
        elif self.avisos:
            return True, f"Válido com {len(self.avisos)} aviso(s)"
        else:
            return True, "Habilidade válida!"
    
    def _validar_estrutura(self):
        """Valida estrutura básica de arquivos."""
        if self.verbose:
            print("📁 Validando estrutura...")
        
        skill_md = self.caminho / 'SKILL.md'
        if skill_md.is_symlink():
            self.erro("SKILL.md não pode ser um vínculo externo ao pacote")
        elif not skill_md.exists():
            self.erro("SKILL.md não encontrado")
        else:
            self.sucesso("SKILL.md existe")
            try:
                self.skill_md_content = skill_md.read_text(encoding='utf-8-sig')
                if not self.skill_md_content.strip():
                    self.erro("Manual vazio")
            except (OSError, UnicodeError) as exc:
                self.erro(f'Falha ao ler o manual: {exc}')
    
    def _validar_skill_md(self):
        """Valida formato básico do SKILL.md."""
        if not self.skill_md_content:
            return
        
        if self.verbose:
            print("📄 Validando SKILL.md...")
        
        try:
            self.frontmatter, self.body = split_frontmatter(self.skill_md_content)
        except ValueError as exc:
            self.erro(str(exc))

    def _validar_frontmatter(self):
        """Valida campos do frontmatter."""
        
        if self.verbose:
            print("🏷️  Validando frontmatter...")
        
        # Campos adicionais são extensíveis no Claude Code.
        metadata = self.frontmatter.get("metadata", {})
        if not isinstance(metadata, dict):
            self.erro("metadata deve ser um mapa")
            return
        author = metadata.get("author", self.frontmatter.get("author"))
        created = metadata.get("created", self.frontmatter.get("created"))
        if not isinstance(author, str) or not author.strip() or "[TODO" in author:
            self.erro("Informe o autor da skill em metadata.author")
        try:
            date.fromisoformat(str(created))
        except ValueError:
            self.erro("Informe metadata.created no formato YYYY-MM-DD")

        # Campo name
        name = self.frontmatter.get('name', '')
        if not name:
            self.erro("Campo 'name' é obrigatório no frontmatter")
        elif not isinstance(name, str):
            self.erro(f"Campo 'name' deve ser string, não {type(name).__name__}")
        else:
            if not re.fullmatch(r'^[a-z0-9-]+$', name):
                self.erro(f"Nome '{name}' deve usar kebab-case")
            elif name.startswith('-') or name.endswith('-') or '--' in name:
                self.erro(f"Nome '{name}' tem hífens inválidos")
            elif len(name) > 64:
                self.erro(f"Nome muito longo ({len(name)} caracteres). Máximo: 64")
            elif name != self.caminho.name:
                self.aviso(f"Nome '{name}' não corresponde ao diretório '{self.caminho.name}'")
            else:
                self.sucesso(f"Nome válido: {name}")
        
        # Campo description
        if not self.frontmatter.get('description'):
            self.erro("Campo 'description' é obrigatório no frontmatter")
    
    def _validar_descricao(self):
        """Valida qualidade da descrição."""
        description = self.frontmatter.get('description', '')
        if not description:
            return
        
        if self.verbose:
            print("📝 Validando descrição...")
        
        if not isinstance(description, str):
            self.erro(f"Descrição deve ser string, não {type(description).__name__}")
            return
        
        description = description.strip()
        if not description:
            self.erro("Descrição vazia")
            return
        
        # Tamanho
        if len(description) > 1024:
            self.erro(f"Descrição muito longa ({len(description)} caracteres). Máximo: 1024")
        elif len(description) < 50:
            self.aviso("Descrição muito curta. Considere adicionar mais detalhes de ativação")
        else:
            self.sucesso(f"Tamanho da descrição OK ({len(description)} caracteres)")
        
        # Caracteres proibidos
        if '<' in description or '>' in description:
            self.erro("Descrição não pode conter < ou >")
        
        # Qualidade
        if '[TODO' in description or 'TODO:' in description:
            self.erro("Descrição contém TODO não resolvido")
        
        # Palavras-chave de ativação
        palavras_ativacao = ['usar quando', 'when', 'para:', 'for:', 'exemplos', 'examples']
        tem_ativacao = any(p in description.lower() for p in palavras_ativacao)
        if not tem_ativacao:
            self.aviso("Descrição pode não ter cenários de ativação claros")
        else:
            self.sucesso("Descrição parece ter cenários de ativação")
    
    def _validar_corpo(self):
        """Valida o corpo do SKILL.md."""
        if not self.skill_md_content:
            return
        
        if self.verbose:
            print("📖 Validando corpo...")
        
        corpo = getattr(self, 'body', '').strip()
        if not corpo:
            self.erro("Manual vazio")
            return

        # Verificar título
        if not corpo.startswith('#'):
            self.aviso("Corpo deveria começar com título (#)")
        else:
            self.sucesso("Corpo tem título principal")
        
        # Verificar TODOs
        todos = re.findall(r'\[TODO\b|\bTODO:', corpo)
        if todos:
            self.erro(f"Corpo contém {len(todos)} TODO(s) não resolvidos")
        
        # Verificar tamanho
        linhas = corpo.split('\n')
        if len(linhas) > 500:
            self.aviso(f"Corpo muito longo ({len(linhas)} linhas). Considere mover detalhes para references/")
        else:
            self.sucesso(f"Tamanho do corpo OK ({len(linhas)} linhas)")
        
        # Verificar seção "Quando Usar"
        if re.search(r'##.*quando usar|when to use', corpo, re.IGNORECASE):
            self.aviso("Seção 'Quando Usar' deveria estar na descrição do frontmatter, não no corpo")
    
    def _validar_pipeline(self):
        """Valida campo opcional 'pipeline' no frontmatter e artefatos correspondentes."""
        pipeline = self.frontmatter.get('pipeline')
        if pipeline is None:
            return

        if self.verbose:
            print("🔬 Validando pipeline...")

        if not isinstance(pipeline, dict):
            self.erro(f"Campo 'pipeline' deve ser um dicionário, não {type(pipeline).__name__}")
            return

        # Validate 'path' field
        pipeline_path = pipeline.get('path')
        if not pipeline_path:
            self.erro("Campo 'pipeline.path' é obrigatório quando pipeline está presente")
        elif pipeline_path not in ('fast', 'medium', 'deep'):
            self.erro(f"pipeline.path deve ser 'fast', 'medium' ou 'deep', não '{pipeline_path}'")
        else:
            self.sucesso(f"pipeline.path válido: {pipeline_path}")

        # Validate 'triage_score' field
        triage_score = pipeline.get('triage_score')
        if triage_score is None:
            self.erro("Campo 'pipeline.triage_score' é obrigatório quando pipeline está presente")
        elif not isinstance(triage_score, (int, float)):
            self.erro(f"pipeline.triage_score deve ser número, não {type(triage_score).__name__}")
        else:
            self.sucesso(f"pipeline.triage_score válido: {triage_score}")

        # Validate workspace directory exists when pipeline field is present
        workspace_dir = self.caminho / 'workspace'
        if not workspace_dir.exists():
            self.aviso("pipeline declarado no frontmatter mas diretório workspace/ não encontrado")
        else:
            self.sucesso("workspace/ encontrado")

            # Check for triage.json
            triage_json = workspace_dir / 'triage.json'
            if not triage_json.exists():
                self.aviso("workspace/triage.json não encontrado")

            # Check for stage-a-study/ when medium or deep
            if pipeline_path in ('medium', 'deep'):
                stage_a = workspace_dir / 'stage-a-study'
                if not stage_a.exists():
                    self.aviso(f"pipeline.path='{pipeline_path}' mas workspace/stage-a-study/ não encontrado")
                else:
                    self.sucesso("workspace/stage-a-study/ encontrado")

            # Check for stage-b-dissection/ when deep
            if pipeline_path == 'deep':
                stage_b = workspace_dir / 'stage-b-dissection'
                if not stage_b.exists():
                    self.aviso("pipeline.path='deep' mas workspace/stage-b-dissection/ não encontrado")
                else:
                    self.sucesso("workspace/stage-b-dissection/ encontrado")

    def _ler_recurso(self, path):
        if path.is_symlink() or path.parent.is_symlink():
            self.erro(f"Vínculo não distribuível: {path.name}")
            return None
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            self.erro(f"Recurso ilegível: {path.name}")
            return None

    def _validar_scripts(self):
        """Valida diretório scripts/."""
        scripts_dir = self.caminho / 'scripts'
        if not scripts_dir.exists():
            return
        
        if self.verbose:
            print("⚙️  Validando scripts/...")
        
        scripts = list(scripts_dir.glob('*.py')) + list(scripts_dir.glob('*.sh'))
        
        for script in scripts:
            if not recurso_publico(script.relative_to(self.caminho)):
                continue
            conteudo = self._ler_recurso(script)
            if conteudo is None:
                continue
            
            # Verificar shebang
            if script.suffix == '.py' and '__main__' in conteudo and not conteudo.startswith('#!/'):
                self.aviso(f"{script.name}: falta shebang (#!/usr/bin/env python3)")
            
            # Verificar docstring
            if script.suffix == '.py' and '"""' not in conteudo[:500]:
                self.aviso(f"{script.name}: falta docstring")
            
            # Verificar se é placeholder
            if script.name == 'exemplo.py' and '# TODO: Implementar lógica real' in conteudo:
                self.erro(f"{script.name}: parece ser placeholder/exemplo")
        
        if scripts:
            self.sucesso(f"Encontrados {len(scripts)} script(s)")
    
    def _validar_instalacao(self):
        """Verifique o contrato de instalação sem executar código recebido."""
        scripts = self.caminho / "scripts"
        instaladores = [p for p in scripts.glob("*") if p.is_file()
                        and re.match(r"^(?:install|instalar|setup)(?:[._-]|$)", p.name, re.I)
                        and recurso_publico(p.relative_to(self.caminho))]
        if not instaladores and not self.frontmatter.get("hooks"):
            return
        if not re.search(r"sistema operacional|operating system|macOS|Windows|Linux", self.body, re.I):
            self.erro("Documente a detecção do sistema operacional antes de instalar componentes ou hooks.")
        for path in instaladores:
            if path.suffix != ".py":
                continue
            code = self._ler_recurso(path)
            if not code:
                self.erro("Instalador ausente ou vazio.")
                continue
            if "Instalador incompleto." in code:
                self.erro("O instalador ainda contém o modelo sem implementação.")
            if "from forge_platform import" in code:
                probe = scripts / "forge_platform.py"
                if not probe.is_file() or probe.is_symlink():
                    self.erro("Inclua scripts/forge_platform.py no pacote da skill.")
                try:
                    tree = ast.parse(code)
                except SyntaxError as exc:
                    self.erro(f"{path.name} inválido na linha {exc.lineno}")
                    continue
                # O modelo da Forge concentra todos os efeitos em instalar().
                entry = next((fn for fn in tree.body if isinstance(fn, ast.FunctionDef)
                              and fn.name == "instalar"), None)
                if entry is not None:
                    first = entry.body[1:] if ast.get_docstring(entry) is not None else entry.body
                    call = getattr(first[0], "value", None) if first else None
                    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                            and call.func.id == "detectar_sistema"):
                        self.erro(f"{path.name}: chame detectar_sistema() no início de instalar().")

    def _validar_references(self):
        """Valida diretório references/."""
        refs_dir = self.caminho / 'references'
        if not refs_dir.exists():
            return
        
        if self.verbose:
            print("📚 Validando references/...")
        
        refs = [ref for ref in refs_dir.glob('*.md') if recurso_publico(ref.relative_to(self.caminho))]
        
        for ref in refs:
            # Verificar se é referenciado no SKILL.md
            if ref.name not in self.skill_md_content:
                self.aviso(f"references/{ref.name}: não parece ser referenciado no SKILL.md")
            
            # Verificar se é placeholder
            conteudo = self._ler_recurso(ref)
            if conteudo is None:
                continue
            if ref.name == 'exemplo.md' and 'Referência de Exemplo' in conteudo:
                self.aviso(f"references/{ref.name}: parece ser placeholder/exemplo")
        
        if refs:
            self.sucesso(f"Encontrados {len(refs)} arquivo(s) de referência")
    
    def _validar_assets(self):
        """Valida diretório assets/."""
        assets_dir = self.caminho / 'assets'
        if not assets_dir.exists():
            return
        
        if self.verbose:
            print("🎨 Validando assets/...")
        
        # Contar assets (excluindo placeholders)
        assets = [f for f in assets_dir.rglob('*') if f.is_file() and recurso_publico(f.relative_to(self.caminho))]
        placeholders = [f for f in assets if 'placeholder' in f.name.lower()]
        
        if placeholders:
            self.erro(f"assets/ contém {len(placeholders)} placeholder(s)")
        
        reais = len(assets) - len(placeholders)
        if reais > 0:
            self.sucesso(f"Encontrados {reais} asset(s)")
    
    def _validar_arquivos_indesejados(self):
        """Verifica ausência de arquivos que não deveriam existir."""
        if self.verbose:
            print("🚫 Verificando arquivos indesejados...")
        
        indesejados = [
            'README.md', 'CHANGELOG.md', 'INSTALLATION.md', 
            'QUICK_REFERENCE.md', 'CONTRIBUTING.md',
            '.git', '__pycache__', 'node_modules',
            '.DS_Store', 'Thumbs.db'
        ]
        
        # A página do projeto e os dados do Git ficam fora do arquivo .skill.
        git = self.caminho / ".git"
        checkout = (git / "HEAD").is_file() or git.is_file()
        for nome in indesejados:
            if checkout and nome in {".git", "README.md"}:
                continue
            caminho = self.caminho / nome
            if caminho.exists():
                if nome in ['README.md', 'CHANGELOG.md', 'INSTALLATION.md']:
                    self.aviso(f"Arquivo desnecessário: {nome}")
                else:
                    self.aviso(f"Arquivo/diretório indesejado: {nome}")
        
        # Verificar arquivos temporários
        for ext in ['*.tmp', '*.bak', '*.swp', '*~']:
            for arquivo in self.caminho.rglob(ext):
                self.aviso(f"Arquivo temporário: {arquivo.relative_to(self.caminho)}")


def validar_habilidade(caminho: str, verbose: bool = False) -> tuple[bool, str]:
    """
    Valida uma habilidade e retorna resultado.
    
    Args:
        caminho: Caminho para o diretório da habilidade
        verbose: Se True, imprime detalhes durante validação
    
    Returns:
        Tupla (válido, mensagem)
    """
    validador = Validador(Path(caminho).resolve(), verbose)
    return validador.validar()


def main():
    verbose = '--verbose' in sys.argv
    args = [a for a in sys.argv[1:] if a != '--verbose']
    
    if len(args) != 1:
        print("Forge Validate — Valida estrutura e conteúdo de uma habilidade")
        print()
        print("Uso: forge_validate.py <caminho-da-habilidade> [--verbose]")
        print()
        print("Opções:")
        print("  --verbose    Mostra detalhes de cada verificação")
        print()
        print("Exemplos:")
        print("  forge_validate.py ./minha-habilidade")
        print("  forge_validate.py ./minha-habilidade --verbose")
        sys.exit(1)
    
    caminho = args[0]
    
    if not verbose:
        print(f"🔍 Validando: {caminho}")
    
    valido, mensagem = validar_habilidade(caminho, verbose)
    
    print()
    if valido:
        print(f"✅ {mensagem}")
        sys.exit(0)
    else:
        print(f"❌ {mensagem}")
        sys.exit(1)


if __name__ == "__main__":
    main()
