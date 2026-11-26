#!/usr/bin/env python3
"""
Forge Package — Empacota habilidade em arquivo .skill distribuível

Uso:
    forge_package.py <caminho-da-habilidade> [--output <diretorio>]

Exemplos:
    forge_package.py ./minha-habilidade
    forge_package.py ./minha-habilidade --output ./dist

O script:
    1. Valida a habilidade automaticamente
    2. Cria arquivo .skill (formato ZIP) com toda a estrutura
    3. Salva no diretório atual ou especificado
"""

import sys
import zipfile
from pathlib import Path
from tempfile import NamedTemporaryFile
from forge_common import recurso_publico, split_frontmatter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forge_validate import validar_habilidade


def empacotar_habilidade(caminho_habilidade: str, diretorio_saida: str | None = None) -> Path | None:
    """
    Empacota uma habilidade em arquivo .skill.
    
    Args:
        caminho_habilidade: Caminho para o diretório da habilidade
        diretorio_saida: Diretório onde salvar o .skill (opcional)
    
    Returns:
        Path do arquivo .skill criado, ou None se erro
    """
    caminho = Path(caminho_habilidade).resolve()
    
    # Verificar existência
    if not caminho.exists():
        print(f"❌ Erro: Caminho não existe: {caminho}")
        return None
    
    if not caminho.is_dir():
        print(f"❌ Erro: Caminho não é um diretório: {caminho}")
        return None
    
    # Verificar SKILL.md
    skill_md = caminho / 'SKILL.md'
    if not skill_md.exists():
        print(f"❌ Erro: SKILL.md não encontrado em {caminho}")
        return None
    
    # Validar antes de empacotar
    print("🔍 Validando habilidade...")
    valido, mensagem = validar_habilidade(caminho, verbose=False)
    
    if not valido:
        print(f"❌ Validação falhou: {mensagem}")
        print("   Corrigir erros antes de empacotar.")
        return None
    
    print(f"✅ {mensagem}")
    print()
    
    # Determinar nome e destino
    meta, _ = split_frontmatter(skill_md.read_text(encoding='utf-8-sig'))
    nome_habilidade = meta['name']
    destino = Path(diretorio_saida or Path.cwd()).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    arquivo_skill = destino / f"{nome_habilidade}.skill"
    temporary = None
    try:
        with NamedTemporaryFile(dir=destino, delete=False, suffix=".tmp") as stream:
            temporary = Path(stream.name)
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(caminho.rglob("*")):
                rel = file.relative_to(caminho)
                if (not recurso_publico(rel) or file in {arquivo_skill, temporary}
                        or file.is_symlink() or not file.is_file()):
                    continue
                archive.write(file, nome_habilidade + "/" + rel.as_posix())
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip() or nome_habilidade + "/SKILL.md" not in archive.namelist():
                raise ValueError("Pacote incompleto")
        temporary.replace(arquivo_skill)
        print(f"Pacote pronto: {arquivo_skill}")
        return arquivo_skill
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"Erro ao criar pacote: {exc}")
        return None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    # Parse argumentos
    args = sys.argv[1:]
    
    if not args or '--help' in args or '-h' in args:
        print("Forge Package — Empacota habilidade em arquivo .skill")
        print()
        print("Uso: forge_package.py <caminho-da-habilidade> [--output <diretorio>]")
        print()
        print("Opções:")
        print("  --output <dir>    Diretório de saída (padrão: diretório atual)")
        print()
        print("Exemplos:")
        print("  forge_package.py ./minha-habilidade")
        print("  forge_package.py ./minha-habilidade --output ./dist")
        print()
        print("O arquivo .skill é um ZIP que pode ser importado no Claude Code.")
        sys.exit(0)
    
    # Extrair argumentos
    caminho_habilidade = None
    diretorio_saida = None
    
    i = 0
    while i < len(args):
        if args[i] == '--output' and i + 1 < len(args):
            diretorio_saida = args[i + 1]
            i += 2
        elif not args[i].startswith('--'):
            caminho_habilidade = args[i]
            i += 1
        else:
            print(f"❌ Argumento desconhecido: {args[i]}")
            sys.exit(1)
    
    if not caminho_habilidade:
        print("❌ Erro: Caminho da habilidade é obrigatório")
        sys.exit(1)
    
    resultado = empacotar_habilidade(caminho_habilidade, diretorio_saida)
    
    if resultado:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
