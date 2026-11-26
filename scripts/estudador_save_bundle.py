#!/usr/bin/env python3
"""Prepare o estudo em <saída>/<data>/<tema>, preservando material existente."""
import argparse
import csv
import json
from datetime import date, datetime, timezone
from pathlib import Path

from forge_common import slugify


INDEX_TEMPLATE = Path(__file__).resolve().parents[1] / "assets/template-study-bundle/index-template.json"
FILES = json.loads(INDEX_TEMPLATE.read_text(encoding="utf-8"))["files"]


def create_if_missing(path, content):
    try:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
    except FileExistsError:
        pass


def prepare_study(base, topic, mode):
    slug = slugify(topic)
    if not slug:
        raise ValueError("Tema precisa de uma letra ou número utilizável no nome da skill.")
    directory = base / date.today().isoformat() / slug
    directory.mkdir(parents=True, exist_ok=True)
    files = FILES if mode == "full" else FILES[:3]
    index_path = directory / "index.json"
    if index_path.exists():
        previous = json.loads(index_path.read_text(encoding="utf-8"))
        prior_mode = previous.get("pipeline_mode")
        if prior_mode and prior_mode != mode:
            raise ValueError(f"Estudo existente usa {prior_mode}; escolha outra pasta para {mode}.")
    for name in files:
        if name.endswith(".csv"):
            content = "claim_id,afirmacao,nivel_certeza,fonte\n"
        elif name.endswith(".json"):
            content = "[]\n"
        else:
            content = f"# {Path(name).stem}\n\n<!-- Preencher durante o estudo -->\n"
        create_if_missing(directory / name, content)
    index = json.loads(INDEX_TEMPLATE.read_text(encoding="utf-8"))
    index.update(topic=topic, slug=slug, generated_at=datetime.now(timezone.utc).isoformat(),
                 pipeline_mode=mode, files=files)
    create_if_missing(index_path, json.dumps(index, ensure_ascii=False, indent=2) + "\n")
    return directory


def check_study(directory):
    """Verifica evidência estrutural; o julgamento da fonte continua sendo humano."""
    from estudador_normalize_sources import source_entries
    index = json.loads((directory / "index.json").read_text(encoding="utf-8"))
    if not isinstance(index, dict):
        raise ValueError("index.json deve conter um objeto.")
    mode = index.get("pipeline_mode")
    if mode not in ("abbreviated", "full"):
        raise ValueError("Modo de estudo inválido ou ausente.")
    if index.get("status") == "scaffold":
        raise ValueError("Estudo ainda é um rascunho. Preencha e confira antes de marcar complete.")
    files = FILES[:3] if mode == "abbreviated" else FILES
    for name in files:
        content = (directory / name).read_text(encoding="utf-8").strip()
        if not content or "<!-- Preencher durante" in content:
            raise ValueError(f"Material ausente ou incompleto: {name}")
    with (directory / FILES[1]).open(encoding="utf-8-sig", newline="") as stream:
        claims = list(csv.DictReader(stream))
        if not claims or any(not row.get("afirmacao") or not row.get("claim_id") or
                             not (row.get("nivel_certeza") or row.get("certeza")) for row in claims):
            raise ValueError("A matriz precisa de afirmações identificadas e seus níveis de certeza.")
    sources = source_entries(json.loads((directory / FILES[2]).read_text(encoding="utf-8")))
    if not sources or any(not isinstance(entry, dict) or not entry for entry in sources):
        raise ValueError("Inventário de fontes vazio ou inválido.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="Verificar um estudo preenchido, sem reescrever arquivos.")
    parser.add_argument("--tema")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pipeline-mode", choices=("full", "abbreviated"))
    args = parser.parse_args()
    try:
        if args.check:
            check_study(args.check)
            print("Estudo conferido.")
            return
        if not all((args.output, args.tema, args.pipeline_mode)):
            parser.error("Use --check ou informe --output, --tema e --pipeline-mode.")
        print(prepare_study(args.output, args.tema, args.pipeline_mode))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Erro: {exc}\n")


if __name__ == "__main__":
    main()
