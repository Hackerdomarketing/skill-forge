#!/usr/bin/env python3
"""
Estudador Normalize Sources — Normaliza evidencias para formato padrao

Uso:
    estudador_normalize_sources.py --input sources.json --output normalized-sources.json

Exemplos:
    estudador_normalize_sources.py --input ./02-fontes.json --output ./02-fontes-normalized.json

Formato de saida:
    Array de objetos com campos:
    - claim_id: identificador da afirmacao
    - nivel: ouro | prata | bronze | ferro | chumbo
    - url: URL da fonte
    - data: data da fonte
    - autor: autor da fonte
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


NIVEIS_VALIDOS = ["ouro", "prata", "bronze", "ferro", "chumbo"]

CAMPOS_OBRIGATORIOS = ["claim_id", "nivel", "url", "data", "autor"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", required=True, help="Arquivo JSON de entrada com fontes brutas")
    parser.add_argument("--output", required=True, help="Arquivo JSON de saida normalizado")
    return parser.parse_args()


def source_entries(raw):
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict) and isinstance(raw.get("fontes"), list):
        return raw["fontes"]
    if isinstance(raw, dict) and isinstance(raw.get("etapas"), dict):
        entries = []
        for stage, group in raw["etapas"].items():
            if not isinstance(group, dict) or not isinstance(group.get("arquivos"), list):
                raise ValueError(f"Lista de arquivos ausente em {stage}")
            for entry in group["arquivos"]:
                if not isinstance(entry, dict):
                    raise ValueError(f"Arquivo inválido em {stage}")
                entries.append(dict(entry, etapa=stage))
        return entries
    raise ValueError("Esperava uma lista, um objeto com fontes ou um inventário por etapas.")


def normalize_entry(entry, index):
    """Preserva proveniência e expande relações com múltiplas afirmações."""
    if not isinstance(entry, dict):
        raise ValueError(f"Fonte {index} deve ser um objeto.")
    claims = entry.get("claims", [entry.get("claim_id", entry.get("claim"))])
    if not isinstance(claims, list):
        raise ValueError(f"claims inválido na fonte {index}")
    def field(*keys):
        for key in keys:
            if entry.get(key) is not None:
                return str(entry[key]).strip()
        return ""
    level = field("nivel", "level", "tier").lower()
    if level and level not in (*NIVEIS_VALIDOS, "nao_classificada"):
        raise ValueError(f"Nível inválido na fonte {index}: {level}")
    common = dict(entry, nivel=level or "nao_classificada", url=field("url", "link", "source", "path"),
                  data=field("data", "date", "published"), autor=field("autor", "author", "by"))
    return [dict(common, claim_id=str(claim).strip() if claim is not None else None)
            for claim in claims or [None]]


def main() -> int:
    args = parse_args()
    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()

    print(f"Estudador Normalize Sources: normalizando fontes")
    print(f"  Entrada: {input_path}")
    print(f"  Saida: {output_path}")

    # Ler entrada
    if not input_path.exists():
        print(f"Erro: arquivo de entrada nao encontrado: {input_path}")
        return 1

    try:
        raw = json.loads(input_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"Erro: JSON invalido no arquivo de entrada: {e}")
        return 1

    try:
        entries = source_entries(raw)
        normalized = []
        for i, entry in enumerate(entries):
            normalized.extend(normalize_entry(entry, i))
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    # Salvar
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"  Normalizadas {len(normalized)} de {len(entries)} fontes")
    print(f"  Salvo em: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
