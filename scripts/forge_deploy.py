#!/usr/bin/env python3
"""
Forge Deploy — Propaga Skill Forge para projetos-alvo

Uso:
    forge_deploy.py --project /caminho/projeto [--git-push] [--dry-run]
    forge_deploy.py --all [--git-push] [--dry-run]
    forge_deploy.py --list
    forge_deploy.py --unregister /caminho/projeto

Exemplos:
    forge_deploy.py --project ~/meu-projeto --dry-run
    forge_deploy.py --project ~/meu-projeto --git-push
    forge_deploy.py --all --confirm-all --git-push
    forge_deploy.py --list

O script:
    1. Injeta secao SKILL FORGE no CLAUDE.md do projeto
    2. Adiciona skills: [skill-forge] nos agentes construtores
    3. Opcionalmente faz git commit + push
    4. Registra o deploy no deploy-registry.json
    forge_deploy.py --setup [--dry-run]
"""

import argparse
import json
import os
import shutil
import tempfile
from contextlib import contextmanager
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from forge_platform import detectar_sistema


# Caminho do registro de deploys
SCRIPT_DIR = Path(__file__).parent.resolve()
SKILL_FORGE_DIR = SCRIPT_DIR.parent
REGISTRY_PATH = SKILL_FORGE_DIR / 'workspace' / 'deploy-registry.json'

# Template da secao SKILL FORGE para CLAUDE.md
CLAUDE_MD_SECTION = """
### SKILL FORGE — Criacao de Skills

Quando qualquer agente deste projeto precisar criar, modificar ou testar
uma skill, DEVE usar o protocolo do Skill Forge v3 em ~/.claude/skills/skill-forge/.

Passos obrigatorios:
1. Rodar Triage Gate para classificar complexidade
2. Seguir o path indicado (Fast/Medium/Deep)
3. Usar forge_validate.py para validar antes de finalizar
"""

# Padrao de agentes que devem receber skills: [skill-forge]
DEFAULT_AGENT_FILTER = r'construtor|central|builder'

# Bloco de triggers para o CLAUDE.md global (~/.claude/CLAUDE.md)
GLOBAL_TRIGGERS_SECTION = """
### SKILL FORGE

Quando o usuario usar qualquer uma destas frases, ative a skill `skill-forge`:

**Triggers de criacao de skills:**
- "crie uma skill", "nova skill", "criar skill", "fazer uma skill"
- "melhore essa skill", "refatore essa skill", "otimize essa skill"
- "teste essa skill", "rode evals", "benchmark dessa skill"
- "estude esse dominio", "extraia a metodologia"
- "transforme em metodo", "extraia metodo", "transforme em processo", "extraia processo"
- "compare versoes", "otimize o trigger"

**Acao:** Usar a skill `skill-forge` que carrega o pipeline completo do Skill Forge v3 em `~/.claude/skills/skill-forge/`.

**Regra para sub-agentes:** Quando delegar tarefa que envolve criacao, melhoria ou teste de skills para sub-agentes (Agent tool), incluir no prompt do sub-agente: "Consulte a skill skill-forge em ~/.claude/skills/skill-forge/ para seguir o protocolo correto de criacao de skills."

**REGRA CRITICA:** SEMPRE usar a skill `skill-forge` quando o assunto for criacao, melhoria, teste ou estudo para skills. NUNCA criar skills manualmente sem o protocolo do Skill Forge.
"""


def carregar_registry() -> dict:
    """Carrega o registro de deploys."""
    if not REGISTRY_PATH.exists():
        return {"version": "3.0", "deployed_at": {}}
    try:
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("deployed_at"), dict):
            raise ValueError("formato inesperado")
        for info in data["deployed_at"].values():
            if not isinstance(info, dict):
                raise ValueError("projeto inválido")
            info.pop("git_remote", None)  # Registros antigos podiam guardar credenciais.
        data["deployed_at"].pop("~/meu-projeto-1", None)
        return data
    except ValueError as exc:
        raise ValueError(f"Registro inválido; conteúdo preservado em {REGISTRY_PATH}") from exc


def gravar(path, content):
    if path.is_symlink():
        raise ValueError(f"Arquivo é um vínculo simbólico: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as target:
            tmp = Path(target.name)
            target.write(content.encode("utf-8"))
            target.flush()
            os.fsync(target.fileno())
        # O Windows exige que o temporário esteja fechado durante a troca.
        if path.exists():
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


@contextmanager
def registro_exclusivo():
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    lock = REGISTRY_PATH.with_suffix(".lock")
    try:
        lock.mkdir()
    except FileExistsError:
        raise RuntimeError(f"Registro em uso. Após uma interrupção, confira o bloqueio em {lock}") from None
    try:
        yield
    finally:
        lock.rmdir()


def salvar_registry(registry):
    gravar(REGISTRY_PATH, json.dumps(registry, indent=2, ensure_ascii=False) + "\n")


def tem_titulo(texto, titulo):
    # Reconhecer apenas títulos completos fora de blocos de código Markdown.
    cerca = None
    for line in texto.splitlines():
        delimitador = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if delimitador:
            marca = delimitador[1]
            if cerca is None:
                cerca = marca
            elif marca[0] == cerca[0] and len(marca) >= len(cerca):
                cerca = None
        elif cerca is None and re.fullmatch(r" {0,3}#{1,6}[ \t]+" + re.escape(titulo) + r"[ \t]*(?:#+[ \t]*)?", line, re.I):
            return True
    return False


def validar_projeto(caminho: Path) -> tuple[bool, str]:
    """Valida que o caminho e um projeto valido para deploy."""
    if not caminho.exists():
        return False, f"Diretorio nao existe: {caminho}"
    if not caminho.is_dir():
        return False, f"Nao e um diretorio: {caminho}"
    claude_md = caminho / 'CLAUDE.md'
    if not claude_md.exists():
        return False, f"CLAUDE.md nao encontrado em {caminho}"
    return True, "Projeto valido"


def texto_agente(texto):
    if not re.match(r"^---[ \t]*\r?\n", texto):
        return "---\nskills: [skill-forge]\n---\n\n" + texto
    header = re.match(r"(?s)^---[ \t]*\n(.*?)^---[ \t]*(?=\n|$)", texto, re.M)
    if not header:
        raise ValueError("Cabeçalho do agente sem fechamento")
    body = header[1]
    campos = list(re.finditer(r"^skills:[ \t]*(.*)$", body, re.M))
    if len(campos) > 1:
        raise ValueError("Campo skills duplicado")
    if not campos:
        novo = body + "skills: [skill-forge]\n"
    else:
        campo = campos[0]
        value = campo[1].strip()
        if not value or value.startswith("#"):
            after = body[campo.end()+1:]
            items = re.match(r"(?:(?:[ \t]*(?:#.*)?\n)|(?:[ \t]*-[ \t]+[^\n]+\n))*", after)[0]
            matches = list(re.finditer(r"^([ \t]*)-[ \t]+([^#\n]+)", items, re.M))
            if any(m[2].strip().strip(chr(34) + "'") == "skill-forge" for m in matches):
                return texto
            first = matches[0] if matches else None
            if not first and re.match(r"^[ \t]+\S", after[len(items):]):
                raise ValueError("Formato de skills não reconhecido")
            indent = first[1] if first else "  "
            pos = campo.end()+1
            novo = body[:pos] + indent + "- skill-forge\n" + body[pos:]
        else:
            inline = re.fullmatch(r"\[([^\[\]]*)\]([ \t]*(?:#.*)?)", value)
            if not inline:
                raise ValueError("Formato de skills não reconhecido")
            entries = [item.strip().strip(chr(34) + "'") for item in inline[1].split(",")]
            if "skill-forge" in entries:
                return texto
            lista = "skill-forge" + (", " + inline[1] if inline[1].strip() else "")
            novo = body[:campo.start()] + "skills: [" + lista + "]" + inline[2] + body[campo.end():]
    return texto[:header.start(1)] + novo + texto[header.end(1):]


def git(projeto, *args, raw=False):
    try:
        result = subprocess.run(["git", *args], cwd=projeto, capture_output=True,
                                timeout=60, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Git excedeu o limite de 60 segundos ({args[0]})") from None
    if result.returncode:
        # O texto de erro do Git pode conter credenciais da URL remota.
        raise RuntimeError(f"Git falhou durante {args[0]} (código {result.returncode})")
    return result.stdout if raw else result.stdout.decode("utf-8").strip()


def integrar_texto(atual, documento):
    newline = "\r\n" if "\r\n" in atual else "\n"
    normal = atual.replace("\r\n", "\n")
    if documento:
        pronto = tem_titulo(normal, "SKILL FORGE") or tem_titulo(normal, "SKILL FORGE — Criacao de Skills")
        novo = normal if pronto else normal + "\n" + CLAUDE_MD_SECTION.lstrip("\n")
    else:
        novo = texto_agente(normal)
    return atual if novo == normal else novo.replace("\n", newline)


def deploy_projeto(caminho_projeto, git_push=False, dry_run=False, agent_filter=DEFAULT_AGENT_FILTER):
    detectar_sistema()
    caminho_projeto = caminho_projeto.resolve()
    ok, msg = validar_projeto(caminho_projeto)
    if not ok:
        raise ValueError(msg)
    carregar_registry()  # Falhar antes de modificar projetos se o registro estiver danificado.
    filtro = re.compile(agent_filter, re.I)
    agents = caminho_projeto / ".claude/agents"
    if agents.resolve() != agents.absolute():
        raise ValueError("A pasta de agentes aponta para outro caminho")
    files = [caminho_projeto / "CLAUDE.md", *sorted(p for p in agents.glob("*.md") if filtro.search(p.stem))]
    alterados = {}
    anteriores = {}
    incluidos = []
    for path in files:
        if path.is_symlink():
            raise ValueError(f"Arquivo é um vínculo simbólico: {path}")
        atual = path.read_bytes().decode("utf-8")
        novo = integrar_texto(atual, path == files[0])
        if path != files[0]:
            incluidos.append(path.name)
        if novo != atual:
            name = str(path.relative_to(caminho_projeto))
            alterados[name] = novo
            anteriores[name] = atual
    para_publicar = list(alterados)
    retomar_envio = False
    if git_push:
        branch = git(caminho_projeto, "symbolic-ref", "--short", "HEAD")
        if branch in {"main", "master"}:
            raise RuntimeError(f"Envio bloqueado para o ramo protegido {branch}")
        remote = git(caminho_projeto, "config", "--get", f"branch.{branch}.remote")
        ref = git(caminho_projeto, "config", "--get", f"branch.{branch}.merge")
        if ref in {"refs/heads/main", "refs/heads/master"}:
            raise RuntimeError("Destino remoto protegido")
        upstream = git(caminho_projeto, "rev-parse", "@{upstream}")
        head = git(caminho_projeto, "rev-parse", "HEAD")
        pending_ref = f"refs/skill-forge/pending/{branch}"
        pending = git(caminho_projeto, "for-each-ref", "--format=%(objectname)", pending_ref)
        if upstream != head:
            retomar_envio = (pending == head and not alterados and
                             git(caminho_projeto, "rev-parse", "HEAD^") == upstream)
            if not retomar_envio:
                raise RuntimeError("Há registros locais ou remotos pendentes. Resolva a diferença antes do envio.")
        if alterados and git(caminho_projeto, "status", "--porcelain", "--", *alterados):
            raise RuntimeError("Um arquivo a integrar contém trabalho anterior. Separe essas alterações antes do envio.")
        # Reconhecer integrações locais anteriores pela transformação exata da
        # versão registrada, preservando arquivos preparados e edições do usuário.
        for path in files:
            name = str(path.relative_to(caminho_projeto))
            if name in alterados:
                continue
            status = git(caminho_projeto, "status", "--porcelain", "--", name, raw=True)
            if not status:
                continue
            if not status.startswith(b" M ") or git(caminho_projeto, "diff", "--summary", "--", name):
                raise RuntimeError(f"Há alterações locais em {name}. Revise-as antes do envio.")
            original = git(caminho_projeto, "show", f"HEAD:{name}", raw=True).decode("utf-8")
            esperado = integrar_texto(original, path == files[0])
            if original == esperado or path.read_bytes() != esperado.encode("utf-8"):
                raise RuntimeError(f"Há alterações locais em {name} além da integração.")
            para_publicar.append(name)
    escritos = []
    try:
        for name, content in alterados.items():
            print(("[SIMULAÇÃO] " if dry_run else "") + name)
            if not dry_run:
                path = caminho_projeto / name
                if path.read_bytes() != anteriores[name].encode("utf-8"):
                    raise RuntimeError(f"{name} foi alterado durante a integração.")
                gravar(path, content)
                escritos.append(name)
    except (OSError, RuntimeError, ValueError):
        for name in reversed(escritos):
            path = caminho_projeto / name
            if path.read_bytes() == alterados[name].encode("utf-8"):
                gravar(path, anteriores[name])
        raise
    if dry_run:
        return len(alterados)
    if git_push and para_publicar:
        git(caminho_projeto, "commit", "--only", "-m", "Integrar Skill Forge ao projeto", "--", *para_publicar)
        head = git(caminho_projeto, "rev-parse", "HEAD")
        git(caminho_projeto, "update-ref", pending_ref, head)
    if git_push and (para_publicar or retomar_envio):
        try:
            git(caminho_projeto, "push", "--", remote, f"{head}:{ref}")
            git(caminho_projeto, "update-ref", "-d", pending_ref, head)
        except RuntimeError as exc:
            raise RuntimeError(f"Registro criado localmente. Envio pendente: {exc}") from None
    with registro_exclusivo():
        registry = carregar_registry()
        registry["deployed_at"][str(caminho_projeto)] = {
            "date": datetime.now(timezone.utc).date().isoformat(), "claude_md": True, "agents": incluidos}
        salvar_registry(registry)
    print(f"Integração concluída: {len(alterados)} alteração(ões).")
    return len(alterados)


def listar_projetos() -> None:
    """Lista projetos registrados."""
    registry = carregar_registry()
    projetos = registry.get('deployed_at', {})

    if not projetos:
        print("Nenhum projeto registrado.")
        return

    print(f"\n📋 Projetos com Skill Forge ({len(projetos)}):\n")
    for caminho, info in projetos.items():
        data = info.get('date', '?')
        agentes = ', '.join(info.get('agents', []))
        print(f"  📁 {caminho}")
        print(f"     Deploy: {data} | Agentes: {agentes or 'nenhum'}")
        print()


def setup_global_triggers(dry_run: bool = False, companions: bool = False) -> tuple[bool, str]:
    """
    Injeta bloco de triggers do Skill Forge no CLAUDE.md global (~/.claude/CLAUDE.md).
    Preserva as instruções existentes e acrescenta os títulos ausentes.

    Returns:
        (modificado, mensagem)
    """
    detectar_sistema()
    claude_md_global = Path.home() / '.claude' / 'CLAUDE.md'

    atual = claude_md_global.read_bytes().decode("utf-8") if claude_md_global.exists() else ""
    blocos = [("SKILL FORGE", GLOBAL_TRIGGERS_SECTION)]
    if companions:
        blocos.extend([
            ("ESTUDADOR", "### ESTUDADOR\n\nQuando solicitado, use a skill estudador instalada."),
            ("CRIADOR DE PROJETOS", "### CRIADOR DE PROJETOS\n\nPara criar ou organizar projetos, consulte a skill criador-de-projetos.")
        ])
    faltam = [text.strip() for title, text in blocos if not tem_titulo(atual, title)]
    if not faltam:
        return False, "Instruções existentes preservadas."
    if dry_run:
        return True, "[SIMULAÇÃO] Acrescentaria instruções ausentes."
    if claude_md_global.exists():
        if claude_md_global.is_symlink():
            raise ValueError("CLAUDE.md é um vínculo simbólico")
        with tempfile.NamedTemporaryFile(prefix="CLAUDE.md.backup-", dir=claude_md_global.parent, delete=False) as backup:
            backup.write(claude_md_global.read_bytes())
            backup.flush()
            os.fsync(backup.fileno())
    sep = "\r\n" if "\r\n" in atual else "\n"
    novo = ("\n\n".join(faltam) + "\n").replace("\n", sep)
    gravar(claude_md_global, atual + (sep + sep if atual else "") + novo)
    return True, "Instruções ausentes acrescentadas."


def unregister_projeto(caminho: str) -> None:
    """Remove projeto do registro."""
    registry = carregar_registry()
    caminho_abs = str(Path(caminho).resolve())

    if caminho_abs in registry.get('deployed_at', {}):
        del registry['deployed_at'][caminho_abs]
        salvar_registry(registry)
        print(f"✅ Projeto removido do registro: {caminho_abs}")
    else:
        print(f"⚠️ Projeto nao encontrado no registro: {caminho_abs}")


def parse_args() -> argparse.Namespace:
    """Parse argumentos da linha de comando."""
    parser = argparse.ArgumentParser(
        description="Forge Deploy — Propaga Skill Forge para projetos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  forge_deploy.py --project /caminho/projeto --dry-run
  forge_deploy.py --project /caminho/projeto --git-push
  forge_deploy.py --all --confirm-all --git-push
  forge_deploy.py --list
  forge_deploy.py --unregister /caminho/projeto
"""
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        '--project',
        help="Caminho do projeto-alvo"
    )
    group.add_argument(
        '--all',
        action='store_true',
        help="Re-deploy em todos os projetos registrados"
    )
    group.add_argument(
        '--list',
        action='store_true',
        help="Listar projetos registrados"
    )
    group.add_argument(
        '--unregister',
        metavar='PATH',
        help="Remover projeto do registro"
    )
    group.add_argument(
        '--setup',
        action='store_true',
        help="Instalar triggers do Skill Forge no CLAUDE.md global (~/.claude/CLAUDE.md)"
    )

    parser.add_argument(
        '--git-push',
        action='store_true',
        help="Commit e push automatico apos deploy"
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help="Simular sem modificar arquivos"
    )
    parser.add_argument(
        '--agent-filter',
        default=DEFAULT_AGENT_FILTER,
        help=f"Regex para filtrar agentes (default: {DEFAULT_AGENT_FILTER})"
    )

    parser.add_argument("--confirm-all", action="store_true", help="Confirmar integração em todos os projetos")
    parser.add_argument("--companions", action="store_true", help="Incluir Estudador e Criador no setup")
    return parser.parse_args()


def main():
    args = parse_args()

    if args.list:
        listar_projetos()
        sys.exit(0)

    if args.unregister:
        with registro_exclusivo():
            unregister_projeto(args.unregister)
        sys.exit(0)

    if args.setup:
        print("\n🔧 Skill Forge — Setup Global\n")
        modificado, msg = setup_global_triggers(dry_run=args.dry_run, companions=args.companions)
        icone = "✅" if modificado else "⏭️"
        print(f"   {icone} {msg}")
        if not args.dry_run and modificado:
            print("\n   Triggers instalados! Agora frases como:")
            print('   "crie uma skill", "extraia metodo", "transforme em processo"')
            print("   vao ativar o Skill Forge automaticamente.")
        sys.exit(0)

    if args.all:
        registry = carregar_registry()
        projetos = registry.get('deployed_at', {})
        if not projetos:
            print("Nenhum projeto registrado. Use --project para deployar individualmente.")
            sys.exit(0)

        if not args.dry_run and not args.confirm_all:
            raise ValueError("Revise a lista com --all --dry-run e confirme com --all --confirm-all")
        total_alteracoes = 0
        for caminho in projetos:
            total_alteracoes += deploy_projeto(
                Path(caminho),
                git_push=args.git_push,
                dry_run=args.dry_run,
                agent_filter=args.agent_filter
            )
        print(f"\n{'='*40}")
        print(f"Total: {len(projetos)} projetos, {total_alteracoes} alteracoes")
        sys.exit(0)

    if args.project:
        caminho = Path(args.project).resolve()
        alteracoes = deploy_projeto(
            caminho,
            git_push=args.git_push,
            dry_run=args.dry_run,
            agent_filter=args.agent_filter
        )
        sys.exit(0 if alteracoes >= 0 else 1)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, re.error) as exc:
        sys.exit(f"Falha: {exc}")
