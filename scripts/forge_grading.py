"""Evidence-based grades, blind comparison and anonymous input to the grader."""

import json
import hashlib
import math
import os
import tempfile
from pathlib import Path
import re
import secrets

from forge_eval_runtime import run_session


def read_json(path, default=None):
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        print(f"Arquivo de dados ilegível: {path.name} ({error})")
        return default


def natural_key(value):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", str(value))]


def write_record(path, data):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix="." + path.name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def valid_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def case_rubric(case):
    """Create a common rubric without changing the requested weights or pass mark."""
    legacy = case.get("expected_assertions")
    if legacy is not None and case.get("assertions"):
        raise ValueError("Defina somente um conjunto de critérios por caso.")
    items = legacy if legacy is not None else case.get("assertions", [])
    if not isinstance(items, list):
        raise ValueError("Lista de critérios inválida.")
    criteria = []
    for index, item in enumerate(items):
        data = item if isinstance(item, dict) else {"text": item}
        text = data.get("description", data.get("text"))
        weight = data.get("weight", 1)
        ident = str(data.get("id", index + 1))
        if not isinstance(text, str) or not text.strip() or not valid_number(weight) or weight <= 0:
            raise ValueError("Texto ou peso inválido no critério.")
        criteria.append(dict(id=ident, text=text, weight=weight))
    if len({c["id"] for c in criteria}) != len(criteria):
        raise ValueError("Identificador de critério duplicado.")
    maximum = sum(c["weight"] for c in criteria)
    declared = case.get("max_score", maximum)
    threshold = case.get("pass_threshold", maximum)
    if (
        not valid_number(declared)
        or not math.isclose(declared, maximum)
        or not valid_number(threshold)
        or not 0 <= threshold <= maximum
    ):
        raise ValueError("Pontuação máxima ou limiar incompatível com a soma dos pesos.")
    return {"criteria": criteria, "max_score": maximum, "pass_threshold": threshold}


def output_digest(output):
    return hashlib.sha256(output.encode("utf-8")).hexdigest()


def normalize_grade(data, expected=None, rubric=None):
    if not isinstance(data, dict):
        return None
    items = data.get("expectations", data.get("assertivas"))
    if not isinstance(items, list) or not items:
        # Old aggregate-only documents may be displayed if their denominator is known.
        count = data.get("assertions_total")
        good = data.get("assertions_passed")
        if (
            expected is None
            and isinstance(count, int)
            and isinstance(good, int)
            and 0 <= good <= count
            and count
        ):
            return dict(data, passed=good == count, score=good / count)
        return None
    for item in items:
        if not isinstance(item, dict) or type(item.get("passed")) is not bool:
            return None
        if not all(isinstance(item.get(k), str) and item[k].strip() for k in ("text", "evidence")):
            return None
    if expected is not None and [x["text"] for x in items] != expected:
        return None
    rubric = rubric or data.get("rubric")
    if rubric is not None:
        if not isinstance(rubric, dict) or not isinstance(rubric.get("criteria"), list):
            return None
        try:
            checked = case_rubric(
                dict(
                    expected_assertions=rubric["criteria"],
                    max_score=rubric["max_score"],
                    pass_threshold=rubric["pass_threshold"],
                )
            )
        except (KeyError, ValueError):
            return None
        if [c["text"] for c in checked["criteria"]] != [x["text"] for x in items]:
            return None
        rubric = checked
    else:
        rubric = case_rubric({"assertions": [x["text"] for x in items]})
    points = sum(c["weight"] for c, x in zip(rubric["criteria"], items) if x["passed"])
    good = sum(x["passed"] for x in items)
    return dict(
        expectations=items,
        passed=points >= rubric["pass_threshold"],
        score=points / rubric["max_score"],
        points=points,
        rubric=rubric,
        assertions_passed=good,
        assertions_total=len(items),
        feedback=data.get("feedback", data.get("eval_feedback", "")),
    )


def ask_reviewer(role, payload, model, timeout):
    instructions = (Path(__file__).resolve().parents[1] / "agents" / f"{role}.md").read_text(
        encoding="utf-8"
    )
    prompt = (
        instructions
        + "\nUse somente estes dados para a avaliação. Retorne apenas JSON.\n"
        + json.dumps(payload, ensure_ascii=False)
    )
    response = run_session(prompt, model=model, timeout=timeout)["output"].strip()
    response = re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", response)
    result = json.loads(response)
    if not isinstance(result, dict):
        raise ValueError("O parecer deve ser um objeto JSON.")
    return result


def grade_output(directory, timing, output, model, timeout):
    expected = timing.get("assertions")
    if not expected:
        raise ValueError("--grade exige critérios em assertions para cada caso.")
    raw = ask_reviewer(
        "avaliador",
        dict(
            prompt=timing["prompt"],
            expected_output=timing["expected_output"],
            assertions=expected,
            rubric=timing.get("rubric"),
            output=output,
        ),
        model,
        timeout,
    )
    grade = normalize_grade(raw, expected, timing.get("rubric"))
    if not grade:
        raise ValueError(
            "A avaliação não apresentou evidência para cada critério na ordem solicitada."
        )
    grade["output_sha256"] = output_digest(output)
    write_record(directory / "grading.json", grade)


def compare_outputs(directory, case, model, timeout):
    arms = ["with_skill", "without_skill"]
    secrets.SystemRandom().shuffle(arms)
    outputs = {
        label: (directory / arm / "output.txt").read_text(encoding="utf-8")
        for label, arm in zip("AB", arms)
    }
    comparison_file = directory / "comparison.json"
    result = read_json(comparison_file)
    if not result:
        result = ask_reviewer(
            "comparador",
            dict(
                prompt=case["prompt"],
                outputs=outputs,
                assertions=case["assertions"],
                rubric=case.get("rubric"),
            ),
            model,
            timeout,
        )
        if result.get("winner") not in ("A", "B", "tie") or not result.get("reasoning"):
            raise ValueError("Comparação sem vencedor/empate e justificativa.")
        result["mapping"] = dict(zip("AB", arms))
        write_record(comparison_file, result)
    else:
        if not isinstance(result.get("mapping"), dict) or sorted(
            result["mapping"].values()
        ) != sorted(arms):
            raise ValueError("Comparação existente sem correspondência de versões.")
        outputs = {
            label: (directory / arm / "output.txt").read_text(encoding="utf-8")
            for label, arm in result["mapping"].items()
        }
    if (directory / "analysis.json").exists():
        previous = read_json(directory / "analysis.json")
        if (
            not previous
            or not previous.get("summary")
            or not isinstance(previous.get("recommendations"), list)
        ):
            raise ValueError("Análise existente incompleta.")
        return
    analysis = ask_reviewer(
        "analisador",
        dict(
            comparison=result,
            outputs=outputs,
            assertions=case["assertions"],
            grades={arm: read_json(directory / arm / "grading.json") for arm in arms},
        ),
        model,
        timeout,
    )
    if not isinstance(analysis.get("recommendations"), list) or not analysis.get("summary"):
        raise ValueError("Análise sem síntese e recomendações.")
    write_record(directory / "analysis.json", analysis)
