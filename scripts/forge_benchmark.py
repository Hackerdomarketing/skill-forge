#!/usr/bin/env python3
"""
Forge Benchmark — Agrega resultados de avaliação em estatísticas de benchmark

Uso:
    forge_benchmark.py --workspace <caminho> --iteration <N>

Exemplos:
    forge_benchmark.py --workspace ./workspace --iteration 1
    forge_benchmark.py --workspace ./workspace --iteration 3

Gera:
    - benchmark.json: Estatísticas estruturadas por configuração
    - benchmark.md: Tabela resumo em Markdown

Métricas calculadas:
    - pass_rate: taxa de aprovação (média e desvio padrão)
    - timing: duração em ms (média e desvio padrão)
    - tokens: total de tokens (média e desvio padrão)
    - delta: diferença entre with_skill e without_skill
"""

import argparse
import json
import math
from forge_grading import natural_key, normalize_grade, read_json
import sys
from pathlib import Path
from typing import Optional


def pipeline_artifacts(workspace):
    """Resolve the run selected by pipeline-summary; avoid mixing unrelated studies."""
    from forge_common import slugify
    summary = read_json(workspace/"pipeline-summary.json",{}) or {}
    stages = summary.get("stages",{}) if isinstance(summary,dict) else {}
    data = {}
    selected_triage = stages.get("triage")
    if isinstance(selected_triage, str):
        triage = read_json(workspace / selected_triage)
    else:
        triage = read_json(workspace / "triage.json") or selected_triage
    if isinstance(triage,dict):
        data["triage"] = triage
    slug = summary.get("slug") or slugify(str(summary.get("topic") or (triage or {}).get("topic") or workspace.name))

    def stage_file(stage, folder, name):
        selected = stages.get(stage)
        if stage in stages and selected is None:
            return None
        if isinstance(selected,str):
            path = workspace / selected
            return path if path.is_file() else path/name
        candidates = [path for path in (workspace/folder).rglob(name) if path.parent.name == slug]
        return candidates[0] if len(candidates) == 1 else None

    for key, stage, folder, name in (("studies","study","stage-a-study","index.json"),
                                      ("dissection","dissection","stage-b-dissection","dissection-manifest.json")):
        path = stage_file(stage,folder,name)
        record = read_json(path) if path else None
        if isinstance(record,dict):
            data[key] = [record] if key == "studies" else record
    coverage = read_json(workspace/"knowledge_accuracy.json")
    if isinstance(coverage,dict):
        data["knowledge_accuracy"] = coverage
    return data


class AgregadorDeBenchmark:
    """Agrega resultados de grading em estatísticas de benchmark."""

    def __init__(self, workspace: Path, iteration: int):
        """
        Inicializa o agregador de benchmark.

        Args:
            workspace: Caminho para o diretório workspace
            iteration: Número da iteração a processar
        """
        self.workspace = workspace.resolve()
        self.iteration = iteration
        self.dir_iteracao = self.workspace / f"iteration-{iteration}"

    def _calcular_estatisticas(self, valores: list[float]) -> dict:
        """
        Calcula média e desvio padrão de uma lista de valores numéricos.

        Usa desvio padrão amostral (n-1) quando há mais de um valor.
        """
        if not valores:
            return {"mean": None, "stddev": None, "count": 0}

        n = len(valores)
        media = sum(valores) / n

        if n > 1:
            variancia = sum((x - media) ** 2 for x in valores) / (n - 1)
            desvio = math.sqrt(variancia)
        else:
            desvio = 0.0

        return {
            "mean": round(media, 4),
            "stddev": round(desvio, 4),
            "count": n,
            "min": round(min(valores), 4),
            "max": round(max(valores), 4),
        }

    def _carregar_grading(self, eval_dir: Path, config: str) -> Optional[dict]:
        """Carrega grading.json de um diretório de configuração."""
        grading_path = eval_dir / config / "grading.json"
        if not grading_path.exists():
            return None

        try:
            return normalize_grade(json.loads(grading_path.read_text(encoding="utf-8-sig")))
        except json.JSONDecodeError:
            print(f"  ⚠️  Erro ao ler: {grading_path}")
            return None

    def _carregar_timing(self, eval_dir: Path, config: str) -> Optional[dict]:
        """Carrega timing.json de um diretório de configuração."""
        timing_path = eval_dir / config / "timing.json"
        if not timing_path.exists():
            return None

        try:
            return json.loads(timing_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print(f"  ⚠️  Erro ao ler: {timing_path}")
            return None

    def _coletar_dados_por_config(self, config: str) -> dict:
        """
        Coleta todos os dados de grading e timing para uma configuração.

        Itera sobre todos os diretórios eval-N na iteração e agrega
        os dados encontrados para a configuração especificada.
        """
        passes = []
        duracoes = []
        tokens = []
        scores = []
        detalhes_por_eval = {}

        # Iterar sobre diretórios de eval ordenados
        eval_dirs = sorted(
            [d for d in self.dir_iteracao.iterdir()
             if d.is_dir() and d.name.startswith("eval-")], key=lambda d: natural_key(d.name)
        )

        for eval_dir in eval_dirs:
            eval_id = eval_dir.name.removeprefix("eval-")

            # Carregar grading e timing
            grading = self._carregar_grading(eval_dir, config)
            timing = self._carregar_timing(eval_dir, config)

            detalhe = {"eval_id": eval_id}

            if (eval_dir/"review-error.txt").exists():
                detalhes_por_eval[eval_id] = {**detalhe,"excluded":"Falha da comparação"}
                continue

            # Processar dados de grading
            if grading is not None and not (timing and timing.get("exit_code")):
                passou = grading.get("passed", False)
                passes.append(1.0 if passou else 0.0)
                detalhe["passed"] = passou
                score = grading.get("score", 0.0)
                scores.append(float(score))
                detalhe["score"] = score
                detalhe["assertions_passed"] = grading.get("assertions_passed", 0)
                detalhe["assertions_total"] = grading.get("assertions_total", 0)
                detalhe["feedback"] = grading.get("feedback", "")

            # Processar dados de timing
            if timing is not None:
                for key, values in (("duration_ms",duracoes),("total_tokens",tokens)):
                    value = timing.get(key)
                    if isinstance(value,(int,float)) and value >= 0 and not timing.get("exit_code"):
                        values.append(value)
                        detalhe[key] = value

            detalhes_por_eval[eval_id] = detalhe

        return {
            "pass_rate": self._calcular_estatisticas(passes),
            "timing_ms": self._calcular_estatisticas(duracoes),
            "tokens": self._calcular_estatisticas(tokens),
            "scores": self._calcular_estatisticas(scores),
            "per_eval": detalhes_por_eval,
        }

    def _coletar_pipeline_metadata(self) -> dict:
        """
        Collects pipeline metadata from workspace artifacts.

        Searches for triage.json, study bundle index.json, and
        dissection-manifest.json in the workspace directory.

        Returns:
            Dictionary with pipeline metadata, or empty dict if no artifacts found
        """
        data = pipeline_artifacts(self.workspace)
        metadata = {}
        if data.get("triage"):
            record = data["triage"]
            metadata["path_taken"] = record.get("path_taken",record.get("path",record.get("route")))
        if data.get("knowledge_accuracy"):
            metadata["lexical_coverage"] = data["knowledge_accuracy"].get("score")
        if data.get("studies"):
            metadata["studies"] = data["studies"]
        if data.get("dissection"):
            profile = data["dissection"].get("certainty_profile",{})
            counts = {k:v for k,v in profile.items() if type(v) is int and v >= 0}
            metadata["certainty_counts"] = counts
        return metadata

    def _calcular_delta(self, with_skill, without_skill):
        delta = {}
        for metric, key in (("pass_rate","passed"),("scores","score"),("timing_ms","duration_ms"),("tokens","total_tokens")):
            pairs = []
            for ident, arm in with_skill["per_eval"].items():
                other = without_skill["per_eval"].get(ident,{})
                if key in arm and key in other:
                    pairs.append((arm[key],other[key]))
            diff = sum(a-b for a,b in pairs)/len(pairs) if pairs else None
            base = sum(b for _,b in pairs)/len(pairs) if pairs else None
            delta[metric] = {"absolute":diff,"percentage":100*diff/base if base else None,"pairs":len(pairs)}
        return delta

    def _gerar_markdown(self, benchmark):
        lines = ["# Comparação da rodada", "", "Médias descritivas. Amostras pequenas exigem mais casos para generalizar.",
                 "", "| Medida | Com skill | Controle | Diferença pareada |", "|---|---|---|---|"]
        for key in ("pass_rate","scores","timing_ms","tokens"):
            vals = []
            for arm in ("with_skill","without_skill"):
                stat = benchmark[arm][key]
                val = stat["mean"]
                vals.append("sem nota" if val is None else f"{val:.3f} (n={stat['count']})")
            delta = benchmark["delta"][key]
            diff = delta["absolute"]
            vals.append("sem pares" if diff is None else f"{diff:+.3f} (n={delta['pairs']})")
            lines.append("| " + " | ".join([key,*vals]) + " |")
        return "\n".join(lines)+"\n"

    def executar(self) -> dict:
        """
        Executa agregação completa de benchmark e gera artefatos de saída.

        Lê todos os grading.json e timing.json da iteração, calcula
        estatísticas agregadas e salva benchmark.json e benchmark.md.
        """
        if not self.dir_iteracao.exists():
            print(f"❌ Diretório de iteração não encontrado: {self.dir_iteracao}")
            return {"erro": "Diretório de iteração não encontrado"}

        # Verificar se há diretórios de eval
        eval_dirs = [d for d in self.dir_iteracao.iterdir()
                     if d.is_dir() and d.name.startswith("eval-")]
        if not eval_dirs:
            print(f"❌ Nenhum diretório eval-N encontrado em: {self.dir_iteracao}")
            return {"erro": "Nenhum eval encontrado"}

        print(f"📊 Forge Benchmark — Agregando resultados")
        print(f"   📂 Workspace: {self.workspace}")
        print(f"   🔄 Iteração: {self.iteration}")
        print(f"   📋 Evals encontrados: {len(eval_dirs)}")

        # Coletar dados para cada configuração
        print(f"\n   ▶ Coletando dados with_skill...")
        dados_with = self._coletar_dados_por_config("with_skill")
        print(f"   ✅ {dados_with['pass_rate']['count']} eval(s) com grading")

        print(f"   ▶ Coletando dados without_skill...")
        dados_without = self._coletar_dados_por_config("without_skill")
        print(f"   ✅ {dados_without['pass_rate']['count']} eval(s) com grading")

        # Calcular delta entre configurações
        delta = self._calcular_delta(dados_with, dados_without)

        # Collect pipeline metadata from workspace artifacts
        pipeline_metadata = self._coletar_pipeline_metadata()

        # Montar benchmark completo
        benchmark = {
            "workspace": str(self.workspace),
            "iteration": self.iteration,
            "total_evals": len(eval_dirs),
            "with_skill": {
                "pass_rate": dados_with["pass_rate"],
                "timing_ms": dados_with["timing_ms"],
                "tokens": dados_with["tokens"],
                "scores": dados_with["scores"],
                "per_eval": dados_with["per_eval"],
            },
            "without_skill": {
                "pass_rate": dados_without["pass_rate"],
                "timing_ms": dados_without["timing_ms"],
                "tokens": dados_without["tokens"],
                "scores": dados_without["scores"],
                "per_eval": dados_without["per_eval"],
            },
            "delta": delta,
        }

        # Add pipeline metadata if any artifacts were found
        if pipeline_metadata:
            benchmark["pipeline_metadata"] = pipeline_metadata

        # Salvar benchmark.json
        benchmark_json_path = self.dir_iteracao / "benchmark.json"
        benchmark_json_path.write_text(
            json.dumps(benchmark, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"\n   💾 benchmark.json salvo em: {benchmark_json_path}")

        # Gerar e salvar benchmark.md
        markdown = self._gerar_markdown(benchmark)
        benchmark_md_path = self.dir_iteracao / "benchmark.md"
        benchmark_md_path.write_text(markdown, encoding="utf-8")
        print(f"   💾 benchmark.md salvo em: {benchmark_md_path}")

        # Exibir resumo no console
        print(f"\n🏁 Benchmark concluído!")
        print(markdown)
        return benchmark


def main():
    """Ponto de entrada principal do script."""
    parser = argparse.ArgumentParser(
        description="Forge Benchmark — Agrega resultados de avaliação em estatísticas"
    )
    parser.add_argument(
        "--workspace",
        required=True,
        help="Caminho para o diretório workspace",
    )
    parser.add_argument(
        "--iteration",
        type=int,
        default=1,
        help="Número da iteração a processar (padrão: 1)",
    )

    args = parser.parse_args()

    agregador = AgregadorDeBenchmark(
        workspace=Path(args.workspace),
        iteration=args.iteration,
    )

    resultado = agregador.executar()

    if "erro" in resultado:
        print(f"\n❌ {resultado['erro']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
