#!/usr/bin/env python3
"""
Forge Init — Inicializa estrutura de nova habilidade

Uso:
    forge_init.py <nome-da-habilidade> [--path <diretorio-destino>] [--local] [--pipeline-mode fast|medium|deep] [--from-dissection <manifest.json>]

Exemplos:
    forge_init.py minha-habilidade                          # Documentos/Skill Forge/rascunhos
    forge_init.py meus-relatorios --with-installer          # inclui diagnóstico portátil
    forge_init.py minha-habilidade --local                  # instala em .claude/skills/ (projeto atual)
    forge_init.py processador-pdf --path /caminho/absoluto  # caminho customizado
    forge_init.py api-segura --pipeline-mode deep
    forge_init.py api-segura --from-dissection workspace/stage-b-dissection/dissection-manifest.json

O script cria:
    nome-da-habilidade/
    ├── SKILL.md (template com TODOs)
    ├── scripts/
    ├── references/
    ├── assets/
    └── workspace/ (se --pipeline-mode medium ou deep)
        ├── stage-a-study/ (se medium ou deep)
        ├── stage-b-dissection/ (se deep)
        └── triage.json (template)
"""

import argparse
import shlex
import shutil
import tempfile
from forge_common import recurso_publico, slugify
from forge_platform import detectar_sistema, pasta_documentos
import json
import sys
import re
from pathlib import Path
from datetime import datetime, timezone


SKILL_TEMPLATE = """---
name: {skill_name}
description: {description}
metadata:
  author: {author}
  created: {created}
---

## Ambiente e arquivos

Antes de instalar ou atualizar hooks, código, dependências ou configurações, detecte automaticamente
o sistema operacional do destino (Windows, macOS ou Linux). Confira comandos, permissões e caminhos
antes da primeira alteração. Se faltar suporte, pare sem gravar e explique o motivo.
Para arquivos do usuário, respeite a pasta escolhida ou use a pasta Documentos real do perfil
em uma subpasta própria. Mantenha hooks e configurações no local exigido pelo aplicativo.
{installation}

## Ativação visual opcional

Em macOS ou Linux, se a abertura estiver instalada, execute
```bash
python3 ~/.claude/skills/ascii-art-terminal/splash.py --skill "{skill_title}" --theme cosmos 2>/dev/null || true
```

# {skill_title}

## Resultado e motivo

[TODO: Especifique o resultado observável e por que ele importa.]
{overview}

## Processo

[TODO: Dê a cada etapa uma entrada, uma ação, recursos necessários e uma saída verificável.]
{process_summary}

## Diretrizes e limites

[TODO: Explique as decisões importantes, seus motivos e o que exige autorização.]
{principles}
{antipatterns}

## Comunicação e entrega

[TODO: Descreva o público, o vocabulário e o formato pedido. Mostre uma entrega aprovada
ou identifique o exemplo como ilustrativo até o autor aprová-lo.]

## Conferência e reedição

[TODO: Defina critérios específicos do domínio e onde encontrar o modelo de referência.]
Antes de entregar, compare cada critério com a saída e indique a evidência.
Se o destino for automático, especifique o formato exato e teste a resposta bruta
no mesmo leitor usado pelo destino. Para JSON puro, entregue apenas o valor JSON.
Nos casos fora do escopo, sinalize a lacuna em vez de criar uma regra sem fonte.
Ao reeditar, preserve a versão aprovada, delimite o pedido e confira o trecho alterado
e os trechos que dependem dele. Se um critério falhar, corrija e confira novamente.

## Recursos

Execute os comandos a partir da pasta desta skill. Consulte referências conforme a etapa.
{references_table}

<!-- INVENTORY-SCRIPTS-START -->
<!-- INVENTORY-SCRIPTS-END -->
<!-- INVENTORY-REFERENCES-START -->
<!-- INVENTORY-REFERENCES-END -->
<!-- INVENTORY-ASSETS-START -->
<!-- INVENTORY-ASSETS-END -->
"""


def normalizar_nome(nome: str) -> str:
    """Converte nome para kebab-case válido automaticamente."""
    return slugify(nome)


def get_default_skills_path() -> Path:
    """Guarde os rascunhos na pasta Documentos do perfil atual."""
    return pasta_documentos(detectar_sistema()) / "Skill Forge" / "rascunhos"


def preparar_instalador(draft: Path):
    """Leve o diagnóstico junto com a filha para funcionar sem uma Forge instalada."""
    scripts = Path(__file__).resolve().parent
    template = scripts.parent / "assets/template-installer/instalar.py"
    files = {"forge_platform.py": (scripts / "forge_platform.py").read_text(encoding="utf-8"),
             "instalar.py": template.read_text(encoding="utf-8").replace("__SKILL_NAME__", draft.name)}
    for name, content in files.items():
        with (draft / "scripts" / name).open("x", encoding="utf-8") as stream:
            stream.write(content)


def validar_nome(nome: str) -> tuple[bool, str]:
    """Valida o nome da habilidade segundo as regras."""
    if not nome:
        return False, "Nome não pode ser vazio"

    if len(nome) > 64:
        return False, f"Nome muito longo ({len(nome)} caracteres). Máximo: 64"

    if not re.match(r'^[a-z0-9-]+$', nome):
        return False, "Nome deve usar kebab-case (letras minúsculas, dígitos, hífens)"

    if nome.startswith('-') or nome.endswith('-'):
        return False, "Nome não pode começar ou terminar com hífen"

    if '--' in nome:
        return False, "Nome não pode conter hífens consecutivos"

    return True, "Nome válido"


def titulo_do_nome(nome: str) -> str:
    """Converte nome-kebab-case para Título Com Espaços."""
    return ' '.join(palavra.capitalize() for palavra in nome.split('-'))


def carregar_dissection_manifest(caminho_manifest: str) -> dict | None:
    """
    Carrega e valida um dissection-manifest.json.

    Args:
        caminho_manifest: Caminho para o arquivo dissection-manifest.json

    Returns:
        Dicionário com dados do manifest, ou None se erro
    """
    manifest_path = Path(caminho_manifest).resolve()

    if not manifest_path.exists():
        print(f"❌ Erro: Manifest não encontrado: {manifest_path}")
        return None

    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, json.JSONDecodeError) as e:
        print(f"❌ Erro ao ler manifest JSON: {e}")
        return None

    # Validate required fields
    required = ['topic', 'extracted_methodology', 'skill_recommendations']
    for field in required:
        if not isinstance(manifest, dict) or field not in manifest:
            print(f"❌ Erro: Campo obrigatório ausente no manifest: {field}")
            return None

    from dissector_validate import validate_dissection
    if manifest_path.name != "dissection-manifest.json":
        print("Use o dissection-manifest.json da pasta de dissecação.")
        return None
    issues = validate_dissection(manifest_path.parent)
    if issues:
        print("Dissecação incompleta: " + "; ".join(issues))
        return None
    return manifest


def dissection_sections(nome, manifest):
    """
    Gera conteúdo do SKILL.md pré-populado a partir de um dissection manifest.

    Args:
        nome: Nome da habilidade em kebab-case
        titulo: Título da habilidade com espaços
        manifest: Dicionário do dissection-manifest.json

    Returns:
        Conteúdo formatado do SKILL.md
    """
    recs = manifest.get('skill_recommendations', {})
    for field in ("domain_knowledge_blocks", "antipatterns", "suggested_references"):
        items = recs.get(field, [])
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise ValueError(f"skill_recommendations.{field} deve conter uma lista de objetos")

    # Build description from topic and recommendations
    topic = manifest.get('topic', nome)
    arch = recs.get('architecture_pattern', 'capability-based')
    description = f"[TODO: Skill para {topic}. Padrão arquitetural recomendado: {arch}. Completar com cenários de ativação.]"

    # Build overview
    overview = f"Skill construída a partir de dissecação do domínio '{topic}'.\n"
    if recs.get('architecture_justification'):
        overview += f"Arquitetura: {arch} — {recs['architecture_justification']}\n"
    complexity = recs.get('estimated_complexity', 'moderate')
    overview += f"Complexidade estimada: {complexity}"

    # Build principles from domain knowledge blocks
    principles_lines = []
    knowledge_blocks = recs.get('domain_knowledge_blocks', [])
    for i, block in enumerate(knowledge_blocks[:7], 1):
        topic_name = block.get('topic', f'Princípio {i}')
        certainty_level = block.get('certainty', 'provavel_forte')
        principles_lines.append(f"{i}. **{topic_name}** — Certeza: {certainty_level}")
    if not principles_lines:
        principles_lines.append("[TODO: Definir princípios fundamentais]")
    principles = '\n'.join(principles_lines)

    # Build process summary from extracted methodology
    methodology = manifest.get('extracted_methodology', {})
    process_lines = []
    method_files = [
        ('process_map', 'Process Map'),
        ('operational_principles', 'Princípios Operacionais'),
        ('replicable_model', 'Modelo Replicável'),
    ]
    for key, label in method_files:
        filename = methodology.get(key)
        if filename:
            process_lines.append(f"- Consultar `references/{filename}` para {label}")
    if not process_lines:
        process_lines.append("[TODO: Definir processo]")
    process_summary = '\n'.join(process_lines)

    # Build antipatterns
    antipatterns = recs.get('antipatterns', [])
    if antipatterns:
        ap_lines = ["| Antipadrão | Severidade | Fonte |", "|---|---|---|"]
        for ap in antipatterns:
            desc = ap.get('description', '')
            sev = ap.get('severity', 'medio')
            src = ap.get('source', '')
            ap_lines.append(f"| {desc} | {sev} | {src} |")
        antipatterns_text = '\n'.join(ap_lines)
    else:
        antipatterns_text = "[TODO: Listar antipadrões]"

    # Build references table
    suggested_refs = recs.get('suggested_references', [])
    if suggested_refs:
        ref_lines = ["| Arquivo | Quando Consultar |", "|---------|------------------|"]
        for ref in suggested_refs:
            fname = ref.get('filename', 'referencia.md')
            summary = ref.get('content_summary', '[TODO]')
            ref_lines.append(f"| `{fname}` | {summary} |")
        references_table = '\n'.join(ref_lines)
    else:
        references_table = "| Arquivo | Quando Consultar |\n|---------|------------------|\n| `exemplo.md` | [TODO] |"

    return dict(description=description, overview=overview, principles=principles,
                process_summary=process_summary, antipatterns=antipatterns_text,
                references_table=references_table)


def criar_pipeline_dirs(diretorio_habilidade: Path, pipeline_mode: str, nome: str) -> bool:
    """
    Cria diretórios de pipeline e triage.json template.

    Args:
        diretorio_habilidade: Caminho raiz da habilidade
        pipeline_mode: Modo do pipeline (fast, medium, deep)
        nome: Nome da habilidade

    Returns:
        True se sucesso, False se erro
    """
    try:
        workspace = diretorio_habilidade / 'workspace'
        workspace.mkdir(exist_ok=True)
        print("✅ Criado workspace/")

        # Create triage.json template
        triage = {"topic": nome, "signals": {}, "total_score": 0, "route": pipeline_mode,
                  "override": pipeline_mode, "created_at": datetime.now(timezone.utc).isoformat()}

        triage_path = workspace / 'triage.json'
        triage_path.write_text(
            json.dumps(triage, indent=2, ensure_ascii=False),
            encoding='utf-8'
        )
        print("✅ Criado workspace/triage.json")

        # Create stage-a-study/ for medium and deep
        if pipeline_mode in ('medium', 'deep'):
            stage_a = workspace / 'stage-a-study'
            stage_a.mkdir(exist_ok=True)
            print("✅ Criado workspace/stage-a-study/")

        # Create stage-b-dissection/ for deep only
        if pipeline_mode == 'deep':
            stage_b = workspace / 'stage-b-dissection'
            stage_b.mkdir(exist_ok=True)
            print("✅ Criado workspace/stage-b-dissection/")

        return True
    except Exception as e:
        print(f"❌ Erro ao criar diretórios de pipeline: {e}")
        return False


def render_draft(name, author=None, manifest=None, with_installer=False):
    sections = dict(description="[TODO: Descreva a finalidade e quando usar a skill.]",
                    overview="", principles="", process_summary="", antipatterns="", references_table="")
    if manifest:
        sections.update(dissection_sections(name, manifest))
    sections["description"] = json.dumps(sections["description"], ensure_ascii=False)
    installation = ""
    if with_installer:
        installation = """
Antes de instalar, execute `scripts/instalar.py --dry-run` com Python 3.10 ou superior no destino.
Confira o plano e execute o mesmo comando sem `--dry-run` para aplicar as alterações autorizadas.
[TODO: Defina o plano por sistema, implemente as ações, teste a reinstalação e a reversão.]"""
    return SKILL_TEMPLATE.format(skill_name=name, skill_title=titulo_do_nome(name), installation=installation,
                                 author=json.dumps(author or "[TODO: informar autor]", ensure_ascii=False),
                                 created=json.dumps(datetime.now().date().isoformat()), **sections)


def criar_habilidade(nome, caminho, pipeline_mode=None, from_dissection=None, author=None, with_installer=False):
    valid, reason = validar_nome(nome)
    if not valid:
        print(reason)
        return None
    parent = Path(caminho).resolve()
    target = parent / nome
    if target.exists():
        print(f"Já existe: {target}. Para revisá-la, abra o manual existente.")
        return None
    try:
        manifest = None
        if from_dissection:
            manifest = carregar_dissection_manifest(from_dissection)
            if manifest is None:
                return None
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".forge-", dir=parent) as temporary:
            draft = Path(temporary) / nome
            draft.mkdir()
            for folder in ("references", "assets", "scripts"):
                (draft / folder).mkdir()
            (draft / "SKILL.md").write_text(render_draft(nome, author, manifest, with_installer), encoding="utf-8")
            if with_installer:
                preparar_instalador(draft)
            if manifest:
                origin = Path(from_dissection).resolve().parent
                from dissector_extract import ASSET
                roles = json.loads(ASSET.read_text(encoding="utf-8"))["extracted_methodology"]
                for role in roles:
                    rel = Path(manifest["extracted_methodology"][role])
                    source = origin / rel
                    if (rel.is_absolute() or ".." in rel.parts or not recurso_publico(Path("references") / rel)
                            or source.resolve() != source or not source.is_file()):
                        raise ValueError(f"Referência ausente ou externa: {rel}")
                    destination = draft / "references" / rel
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, destination)
            if pipeline_mode and not criar_pipeline_dirs(draft, pipeline_mode, nome):
                return None
            draft.rename(target)
        return target
    except (OSError, ValueError, TypeError) as exc:
        print(f"Falha ao criar a skill: {exc}")
        return None


def parse_args() -> argparse.Namespace:
    """Parse command line arguments using argparse."""
    parser = argparse.ArgumentParser(
        description="Forge Init — Inicializa estrutura de nova habilidade",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Requisitos do nome:
  - Kebab-case: letras minúsculas, dígitos, hífens
  - Máximo 64 caracteres
  - Não pode começar/terminar com hífen
  - Não pode ter hífens consecutivos

Exemplos:
  forge_init.py minha-habilidade                          # Documentos/Skill Forge/rascunhos
  forge_init.py relatorios --with-installer               # modelo de instalador
  forge_init.py minha-habilidade --local                  # projeto atual (.claude/skills/)
  forge_init.py processador-pdf --path /caminho/custom    # caminho customizado
  forge_init.py api-segura --pipeline-mode deep
  forge_init.py api-segura --from-dissection manifest.json
"""
    )
    parser.add_argument(
        'nome',
        help="Nome da habilidade em kebab-case"
    )
    parser.add_argument(
        '--path',
        default=None,
        help="Diretório destino. Padrão: Documentos/Skill Forge/rascunhos"
    )
    parser.add_argument(
        '--local',
        action='store_true',
        help="Instalar no projeto atual (.claude/skills/ — visível apenas neste projeto)"
    )
    parser.add_argument(
        '--pipeline-mode',
        choices=['fast', 'medium', 'deep'],
        default=None,
        help="Modo do pipeline. Cria diretórios adicionais: "
             "fast (workspace + triage.json), "
             "medium (+ stage-a-study/), "
             "deep (+ stage-a-study/ + stage-b-dissection/)"
    )
    parser.add_argument(
        '--from-dissection',
        default=None,
        metavar='MANIFEST_PATH',
        help="Caminho para dissection-manifest.json. "
             "Pré-popula o SKILL.md com dados extraídos da dissecação"
    )
    parser.add_argument("--author", help="Nome do autor da skill")
    parser.add_argument("--with-installer", action="store_true", help="Incluir modelo de instalação multiplataforma")
    return parser.parse_args()


def main():
    args = parse_args()

    nome_original = args.nome
    nome = normalizar_nome(nome_original)
    if not nome:
        print("❌ Erro: Nome inválido após normalização.")
        sys.exit(1)
    if nome != nome_original:
        print(f"ℹ️  Nome normalizado: '{nome_original}' → '{nome}'")

    # Resolver caminho de instalacao
    if args.local and args.path:
        print("❌ Erro: Use --local OU --path, não ambos.")
        sys.exit(1)

    if args.local:
        detectar_sistema()
        caminho = str(Path.cwd() / '.claude' / 'skills')
        escopo = "local (visível apenas neste projeto)"
    elif args.path:
        caminho_resolvido = Path(args.path).expanduser().resolve()
        allowed_roots = [Path.home().resolve(), Path.cwd().resolve()]
        if not any(caminho_resolvido.is_relative_to(r) for r in allowed_roots):
            allowed_roots.append(pasta_documentos(detectar_sistema()).resolve())
        if not any(caminho_resolvido.is_relative_to(r) for r in allowed_roots):
            print("Erro: --path deve estar no perfil, em Documentos ou no diretório atual.")
            print(f"   Recebido: {caminho_resolvido}")
            sys.exit(1)
        caminho = str(caminho_resolvido)
        escopo = "customizado"
    else:
        caminho = str(get_default_skills_path())
        escopo = "rascunho em Documentos"

    print(f"🔨 Forge Init: Criando habilidade '{nome}'")
    print(f"   Destino: {caminho}")
    print(f"   Escopo: {escopo}")
    if args.pipeline_mode:
        print(f"   Pipeline: {args.pipeline_mode}")
    if args.from_dissection:
        print(f"   Dissecação: {args.from_dissection}")
    print()

    resultado = criar_habilidade(
        nome, caminho,
        pipeline_mode=args.pipeline_mode,
        author=args.author, from_dissection=args.from_dissection, with_installer=args.with_installer
    )

    if resultado:
        print()
        print(f"✅ Habilidade '{nome}' criada em: {resultado}")
        if escopo.startswith("local"):
            print("   ℹ️  Skill local — visível apenas quando trabalhando neste projeto")
        print()
        print("Preencha o manual e inclua os recursos necessários à execução.")
        for program in ("forge_validate.py", "forge_package.py"):
            command = [sys.executable, str(Path(__file__).with_name(program)), str(resultado)]
            if sys.platform == "win32":
                print("& " + " ".join("'" + arg.replace("'", "''") + "'" for arg in command))
            else:
                print(shlex.join(command))
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"Erro ao preparar o destino: {exc}. Use --path para indicar uma pasta.")
