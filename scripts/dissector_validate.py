#!/usr/bin/env python3
"""Verifique a entrega do Stage B antes de construir uma skill."""
import argparse
import json
from pathlib import Path

from dissector_extract import ASSET


def validate_dissection(directory):
    manifest = directory / "dissection-manifest.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [str(exc)]
    if not isinstance(data, dict):
        return ["Manifesto deve ser um objeto."]
    issues = []
    if data.get("status") == "scaffold":
        issues.append("Dissecação permanece em preparação.")
    if not isinstance(data.get("topic"), str) or not data["topic"].strip():
        issues.append("Tema ausente ou inválido.")
    recs = data.get("skill_recommendations")
    if not isinstance(recs, dict):
        return issues + ["Campo skill_recommendations ausente ou inválido."]
    if recs.get("architecture_pattern") not in ("workflow", "task-based", "reference", "capability-based"):
        issues.append("Arquitetura ausente ou inválida.")
    if recs.get("estimated_complexity") not in ("simple", "moderate", "complex"):
        issues.append("Complexidade ausente ou inválida.")
    methods = data.get("extracted_methodology")
    if not isinstance(methods, dict):
        return issues + ["Campo extracted_methodology ausente ou inválido."]
    required = json.loads(ASSET.read_text(encoding="utf-8"))["extracted_methodology"]
    for key in required:
        name = methods.get(key)
        if not isinstance(name, str) or not name or Path(name).is_absolute():
            issues.append(f"Arquivo obrigatório inválido: {key}")
            continue
        path = (directory / name).resolve()
        if not path.is_relative_to(directory.resolve()) or not path.is_file():
            issues.append(f"Arquivo ausente ou fora do pacote: {name}")
            continue
        try:
            text = path.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError) as exc:
            issues.append(str(exc))
            continue
        if not text or "<!-- Preencher durante" in text:
            issues.append(f"Arquivo incompleto: {name}")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    paths = parser.add_mutually_exclusive_group(required=True)
    paths.add_argument("--path", type=Path)
    paths.add_argument("--manifest", type=Path)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    if args.manifest and args.manifest.name != "dissection-manifest.json":
        parser.error("O arquivo deve se chamar dissection-manifest.json")
    issues = validate_dissection(args.path or args.manifest.parent)
    if issues:
        parser.exit(1, "\n".join(issues) + "\n")
    print("Pacote de dissecacao valido.")


if __name__ == "__main__":
    main()
