#!/usr/bin/env python3
"""
Forge Triage — Triage Gate scorer para pipeline de habilidades

Uso:
    forge_triage.py --topic "descricao" --signals "sinal1:score,sinal2:score" --output workspace/triage.json

Exemplos:
    forge_triage.py --topic "API OpenAI com function calling" --signals "apis-recentes-mutaveis,contradicoes-conhecidas" --output ./triage.json
    forge_triage.py --topic "formatacao markdown" --signals "doc-oficial-acessivel,skill-simples" --output ./triage.json --override fast

Sinais disponiveis e seus pesos padrao:
    doc-oficial-acessivel: -1
    skill-simples: -1
    apis-recentes-mutaveis: +1
    contradicoes-conhecidas: +2
    claude-ja-errou: +2
    conhecimento-especializado-ausente: +2
    output-alto-risco: +2

Roteamento:
    score <= 0  -> fast
    score 1-2   -> medium
    score >= 3  -> deep
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


SINAIS_PADRAO = {
    "doc-oficial-acessivel": -1,
    "skill-simples": -1,
    "apis-recentes-mutaveis": 1,
    "contradicoes-conhecidas": 2,
    "claude-ja-errou": 2,
    "conhecimento-especializado-ausente": 2,
    "output-alto-risco": 2,
}


def parse_signals(raw: str) -> dict[str, int]:
    """Aceita identificadores conhecidos e a sintaxe histórica nome:peso."""
    aliases = {"apis-mutaveis": "apis-recentes-mutaveis", "contradicoes": "contradicoes-conhecidas",
               "doc-oficial": "doc-oficial-acessivel"}
    signals = {}
    for pair in filter(None, map(str.strip, raw.split(","))):
        name, sep, value = pair.partition(":")
        name = aliases.get(name.strip(), name.strip())
        if name not in SINAIS_PADRAO:
            raise ValueError(f"Sinal desconhecido: {name}")
        weight = SINAIS_PADRAO[name]
        if sep and int(value.strip()) != weight:
            raise ValueError(f"Peso de {name} deve ser {weight}")
        signals[name] = weight
    return signals


def triage_result(topic: str, signals: dict, override: str | None) -> dict:
    score = sum(signals.values())
    return {"topic": topic, "signals": signals, "total_score": score,
            "route": override or determine_route(score), "override": override is not None,
            "created_at": datetime.now(timezone.utc).isoformat()}


def determine_route(score: int) -> str:
    """Determina rota baseado no score total."""
    if score <= 0:
        return "fast"
    elif score <= 2:
        return "medium"
    else:
        return "deep"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--topic", required=True, help="Descricao do topico a avaliar")
    parser.add_argument("--signals", required=True, help="Sinais no formato 'sinal1:score,sinal2:score'")
    parser.add_argument("--output", required=True, help="Caminho para o arquivo triage.json de saida")
    parser.add_argument("--override", choices=["fast", "medium", "deep"], default=None,
                        help="Forcar rota especifica ignorando score")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    print(f"Forge Triage: avaliando topico '{args.topic}'")

    try:
        triage = triage_result(args.topic, parse_signals(args.signals), args.override)
    except ValueError as exc:
        print(f"Erro de triagem: {exc}", file=sys.stderr)
        return 1
    print(f"  Rota: {triage['route']} (score {triage['total_score']})")

    # Salvar
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(triage, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"  Salvo em: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
