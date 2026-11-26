#!/usr/bin/env python3
"""Prepare o pacote de dissecação usando o manifesto canônico da Forge."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from estudador_save_bundle import FILES, create_if_missing

ASSET = Path(__file__).resolve().parents[1] / "assets/template-dissection/manifest-template.json"


def prepare_dissection(directory, study):
    index = json.loads((study / "index.json").read_text(encoding="utf-8"))
    if not isinstance(index, dict):
        raise ValueError("index.json deve ser um objeto")
    for name in FILES[:3]:
        file = study / name
        if not file.is_file() or not file.stat().st_size:
            raise ValueError(f"Arquivo de estudo ausente ou vazio: {name}")
    manifest = json.loads(ASSET.read_text(encoding="utf-8"))
    manifest.update(topic=index.get("topic") or index.get("tema") or study.name,
                    study_bundle_path=os.path.relpath(study, directory),
                    pipeline_mode=index.get("pipeline_mode", "full"), status="scaffold",
                    created_at=datetime.now(timezone.utc).isoformat())
    directory.mkdir(parents=True, exist_ok=True)
    for name in manifest["extracted_methodology"].values():
        create_if_missing(directory / name, f"# {Path(name).stem}\n\n<!-- Preencher durante a dissecacao -->\n")
    create_if_missing(directory / "dissection-manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-bundle", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(prepare_dissection(args.output.resolve(), args.study_bundle.resolve()))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Erro: {exc}\n")


if __name__ == "__main__":
    main()
