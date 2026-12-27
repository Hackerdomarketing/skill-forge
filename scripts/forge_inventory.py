#!/usr/bin/env python3
"""
Forge Inventory — regenera as secoes de Recursos no SKILL.md.

Escaneia scripts/, references/, assets/ de uma skill e substitui os blocks
delimitados por <!-- INVENTORY-*-START --> ... <!-- INVENTORY-*-END --> com
enumeracao real (nome + caminho relativo + descricao curta).

Origem: estudo skill-md-best-practices-anthropic (2026-06-14). Resolve bug
em que IA declara que arquivos nao existem sem verificar (Issue Anthropic
#18454). Implementa Pattern 2 oficial (Domain-specific organization) de
forma automatica.

Uso:
    python3 ~/.claude/skills/skill-forge/scripts/forge_inventory.py <caminho-da-skill>

Exemplo:
    python3 ~/.claude/skills/skill-forge/scripts/forge_inventory.py ~/.claude/skills/ventriloquo-de-copy

Flags:
    --dry-run    Mostrar diff sem escrever
    --verbose    Mostrar detalhes do scan
"""
import argparse
import shlex
from forge_common import recurso_publico
import re
import sys
from pathlib import Path


def expandir_path(caminho_skill: str) -> Path:
    return Path(caminho_skill).expanduser().resolve()


def descricao_de_script(caminho_arquivo: Path) -> str:
    """Extrai descricao do docstring (primeira linha apos triple-quote)."""
    try:
        texto = caminho_arquivo.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return "(nao foi possivel ler)"

    match = re.search(r'^"""(.*?)"""', texto, re.MULTILINE | re.DOTALL)
    if match:
        bloco = match.group(1).strip()
        primeira_linha = bloco.splitlines()[0].strip() if bloco else ""
        return primeira_linha or "(sem docstring)"

    for linha in texto.splitlines():
        stripped = linha.strip()
        if stripped and not stripped.startswith(("#!", "import ", "from ", "#")):
            return stripped[:120]
    return "(sem docstring)"


def descricao_de_markdown(caminho_arquivo: Path) -> str:
    """Extrai primeiro heading H1 ou primeira linha nao-vazia."""
    try:
        texto = caminho_arquivo.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return "(nao foi possivel ler)"

    for linha in texto.splitlines():
        stripped = linha.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    for linha in texto.splitlines():
        stripped = linha.strip()
        if stripped and not stripped.startswith(("---", "==", "#")):
            return stripped[:120]
    return "(arquivo vazio ou sem cabecalho)"


def descricao_de_arquivo(caminho_arquivo: Path) -> str:
    sufixo = caminho_arquivo.suffix.lower()
    if sufixo == ".py":
        return descricao_de_script(caminho_arquivo)
    if sufixo in {".md", ".markdown", ".txt"}:
        return descricao_de_markdown(caminho_arquivo)
    if sufixo in {".json", ".yaml", ".yml"}:
        return f"({sufixo[1:]} — schema/config)"
    return f"({sufixo[1:] if sufixo else 'binario'})"


def escanear_pasta(pasta: Path, comando_template: str | None = None) -> list[dict]:
    if pasta.is_symlink() or not pasta.is_dir():
        return []
    itens = []
    for caminho in sorted(pasta.rglob("*")):
        if caminho.is_symlink() or not caminho.is_file():
            continue
        rel = caminho.relative_to(pasta.parent)
        if not recurso_publico(rel):
            continue
        resource = rel.as_posix()
        descricao = descricao_de_arquivo(caminho)
        comando = None
        if comando_template and caminho.suffix in {".py", ".sh"} and caminho.name != "forge_platform.py":
            template = "bash {path}" if caminho.suffix == ".sh" else comando_template
            comando = template.format(path=shlex.quote(resource))
            if caminho.name in ("instalar.py", "instalar_skills.py", "instalar-skills.sh") and (pasta/"forge_platform.py").is_file():
                comando += " --dry-run"
        itens.append({
            "nome": str(rel),
            "resource": resource,
            "descricao": descricao,
            "comando": comando,
        })
    return itens


def render_tabela_scripts(itens: list[dict]) -> str:
    if not itens:
        return "_Nenhum script bundled._\n"
    linhas = [
        "| Script | Comando na pasta da skill | Descricao |",
        "|---|---|---|",
    ]
    for it in itens:
        nome = f"`{Path(it['nome']).name}`"
        cmd = f"`{it['comando']}`" if it["comando"] else f"`{it['resource']}`"
        desc = it["descricao"].replace("|", "\\|")
        linhas.append(f"| {nome} | {cmd} | {desc} |")
    linhas.append("")
    linhas.append("Use o interpretador disponível no destino. Para Python, use `python3` em macOS e Linux "
                  "ou `py -3` no PowerShell do Windows. Execute arquivos `.sh` apenas com Bash disponível.")
    return "\n".join(linhas) + "\n"


def render_tabela_referencias(itens: list[dict]) -> str:
    if not itens:
        return "_Nenhuma referencia bundled._\n"
    linhas = [
        "| Arquivo | Caminho relativo | Descricao |",
        "|---|---|---|",
    ]
    for it in itens:
        nome = f"`{Path(it['nome']).name}`"
        path = f"`{it['resource']}`"
        desc = it["descricao"].replace("|", "\\|")
        linhas.append(f"| {nome} | {path} | {desc} |")
    return "\n".join(linhas) + "\n"


def render_tabela_assets(itens: list[dict]) -> str:
    if not itens:
        return "_Nenhum asset bundled._\n"
    linhas = [
        "| Arquivo | Caminho relativo | Uso |",
        "|---|---|---|",
    ]
    for it in itens:
        nome = f"`{it['nome']}`"
        path = f"`{it['resource']}`"
        desc = it["descricao"].replace("|", "\\|")
        linhas.append(f"| {nome} | {path} | {desc} |")
    return "\n".join(linhas) + "\n"


def substituir_bloco(texto: str, tag: str, conteudo_novo: str) -> tuple[str, bool]:
    inicio = f"<!-- INVENTORY-{tag}-START -->"
    fim = f"<!-- INVENTORY-{tag}-END -->"
    padrao = re.compile(
        re.escape(inicio) + r".*?" + re.escape(fim),
        re.DOTALL,
    )
    if not padrao.search(texto):
        return texto, False
    bloco_completo = f"{inicio}\n{conteudo_novo}{fim}"
    novo_texto = padrao.sub(lambda _: bloco_completo, texto)
    return novo_texto, True


def main():
    parser = argparse.ArgumentParser(description="Forge Inventory — regenera Recursos no SKILL.md")
    parser.add_argument("skill_path", help="Caminho para a pasta da skill (ex: ~/.claude/skills/minha-skill)")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar mudancas sem escrever")
    parser.add_argument("--verbose", action="store_true", help="Detalhes do scan")
    args = parser.parse_args()

    skill_dir = expandir_path(args.skill_path)
    skill_md = skill_dir / "SKILL.md"

    if not skill_dir.is_dir():
        print(f"ERRO: pasta nao existe: {skill_dir}", file=sys.stderr)
        sys.exit(1)
    if not skill_md.exists():
        print(f"ERRO: SKILL.md nao encontrado em {skill_dir}", file=sys.stderr)
        sys.exit(1)

    scripts_dir = skill_dir / "scripts"
    references_dir = skill_dir / "references"
    assets_dir = skill_dir / "assets"

    comando_python = "python3 {path}"
    scripts = escanear_pasta(scripts_dir, comando_python)
    references = escanear_pasta(references_dir)
    assets = escanear_pasta(assets_dir)

    if args.verbose:
        print(f"Scripts encontrados: {len(scripts)}")
        print(f"References encontradas: {len(references)}")
        print(f"Assets encontrados: {len(assets)}")

    texto_original = skill_md.read_text(encoding="utf-8")
    texto_novo = texto_original

    blocos = [
        ("SCRIPTS", render_tabela_scripts(scripts)),
        ("REFERENCES", render_tabela_referencias(references)),
        ("ASSETS", render_tabela_assets(assets)),
    ]

    nao_encontrados = []
    for tag, conteudo in blocos:
        texto_novo, encontrado = substituir_bloco(texto_novo, tag, conteudo)
        if not encontrado:
            nao_encontrados.append(tag)

    if nao_encontrados:
        print(f"AVISO: blocks INVENTORY-{','.join(nao_encontrados)} ausentes no SKILL.md.")
        print("Adicione no SKILL.md:")
        for tag in nao_encontrados:
            print(f"  <!-- INVENTORY-{tag}-START -->")
            print(f"  <!-- INVENTORY-{tag}-END -->")

    if texto_novo == texto_original:
        print("Nada para atualizar — SKILL.md ja esta sincronizado.")
        return

    if args.dry_run:
        print("--- mudancas (dry-run) ---")
        for tag, conteudo in blocos:
            print(f"\n[INVENTORY-{tag}]")
            print(conteudo)
        return

    skill_md.write_text(texto_novo, encoding="utf-8")
    print(f"OK: SKILL.md atualizado em {skill_md}")
    print(f"  Scripts: {len(scripts)} | References: {len(references)} | Assets: {len(assets)}")


if __name__ == "__main__":
    main()
