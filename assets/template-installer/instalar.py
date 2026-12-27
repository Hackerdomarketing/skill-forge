#!/usr/bin/env python3
"""Confira o plano com --dry-run antes de instalar os componentes desta skill."""
import argparse
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from forge_platform import detectar_sistema, pasta_documentos


def instalar(simular=False, documentos=None):
    sistema = detectar_sistema()
    destino = pasta_documentos(sistema, documentos) / "__SKILL_NAME__"
    print(f"Sistema: {sistema}\nPasta de trabalho: {destino}")
    if simular:
        return
    # Substitua esta interrupção pelo plano e pelas ações específicas da skill.
    raise RuntimeError("Instalador incompleto. Defina e teste os componentes antes de distribuir.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Mostrar destinos sem gravar")
    parser.add_argument("--documents", type=Path, help="Pasta de documentos escolhida pelo usuário")
    args = parser.parse_args()
    try:
        instalar(args.dry_run, args.documents)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
