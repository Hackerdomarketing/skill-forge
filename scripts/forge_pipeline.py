#!/usr/bin/env python3
"""Prepare as pastas das etapas necessárias, preservando material já preenchido.

Passe --signals para classificar o tema, --path para escolher a rota, ou use
um triage.json previamente salvo para o mesmo tema. O estudo e a dissecação
são preenchidos pelo agente e não se tornam aprovados ao preparar as pastas.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from dissector_extract import prepare_dissection
from estudador_save_bundle import create_if_missing, prepare_study
from forge_common import slugify
from forge_init import preparar_instalador, render_draft
from forge_triage import parse_signals, triage_result


def prepare(workspace, topic, signals, override, author, with_installer=False):
    slug = slugify(topic)
    if not slug:
        raise ValueError("Tema precisa conter pelo menos uma letra ou número utilizável no nome da skill.")
    workspace.mkdir(parents=True, exist_ok=True)
    triage_file = workspace / "triage.json"
    summary = workspace / "pipeline-summary.json"
    if summary.exists():
        raise ValueError("Workspace já preparado. Consulte pipeline-summary.json ou escolha outro workspace.")
    if triage_file.exists():
        data = json.loads(triage_file.read_text(encoding="utf-8"))
        route = data.get("route", data.get("path"))
        if data.get("topic") != topic or route not in ("fast", "medium", "deep"):
            raise ValueError("Triagem existente incompatível com o tema ou com a rota.")
        if signals is not None or override is not None:
            requested = triage_result(topic, parse_signals(signals or ""), override)
            if requested["route"] != route or signals is not None and requested["signals"] != data.get("signals"):
                raise ValueError("Triagem existente diverge dos argumentos. Escolha outro workspace.")
    else:
        if signals is None and override is None:
            raise ValueError("Forneça os sinais avaliados em --signals (vazio se nenhum), uma rota --path ou triage.json.")
        data = triage_result(topic, parse_signals(signals or ""), override)
        route = data["route"]
        with triage_file.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
    stages = {"triage": "triage.json", "study": None, "dissection": None, "forge": f"stage-c-forge/{slug}"}
    if route in ("medium", "deep"):
        study = prepare_study(workspace / "stage-a-study", topic, "full" if route == "deep" else "abbreviated")
        stages["study"] = study.relative_to(workspace).as_posix()
        if route == "deep":
            dissection = workspace / "stage-b-dissection" / study.parent.name / slug
            prepare_dissection(dissection, study)
            stages["dissection"] = dissection.relative_to(workspace).as_posix()
    skill = workspace / stages["forge"]
    for name in ("scripts", "references", "assets"):
        (skill / name).mkdir(parents=True, exist_ok=True)
    if with_installer:
        if (skill / "SKILL.md").exists() or any((skill / "scripts" / name).exists()
                                               for name in ("instalar.py", "forge_platform.py")):
            raise ValueError("Já existe material da skill. Integre o instalador sem sobrescrever arquivos.")
        preparar_instalador(skill)
    create_if_missing(skill / "SKILL.md", render_draft(slug, author=author, with_installer=with_installer))
    record = {"topic": topic, "slug": slug, "route": route, "route_override": bool(data.get("override")),
              "created_at": datetime.now(timezone.utc).isoformat(), "stages": stages, "status": "scaffold-created"}
    create_if_missing(summary, json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--path", choices=("fast", "medium", "deep"))
    parser.add_argument("--signals")
    parser.add_argument("--author")
    parser.add_argument("--with-installer", action="store_true", help="Incluir modelo de instalação multiplataforma")
    args = parser.parse_args()
    try:
        print(prepare(args.workspace.resolve(), args.topic, args.signals, args.path, args.author, args.with_installer))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Erro: {exc}\n")


if __name__ == "__main__":
    main()
