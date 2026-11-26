#!/usr/bin/env python3
"""
Forge Report — Gera visualizador HTML interativo para resultados de eval

Uso:
    forge_report.py --workspace <caminho> --iteration <N>

Exemplos:
    forge_report.py --workspace ./workspace --iteration 1
    forge_report.py --workspace ./workspace --iteration 2 --output relatorio.html
    forge_report.py --workspace ./workspace --iteration 2 --previous-workspace ./workspace-v1

Gera:
    - Arquivo HTML autocontido com:
      - Aba Outputs: prompt, saídas with/without skill, notas, feedback
      - Aba Benchmark: tabela comparativa de pass rates, timing, tokens
      - Detalhes expansíveis por eval
      - Botão para baixar feedback em JSON
"""

from forge_benchmark import pipeline_artifacts
from forge_grading import normalize_grade,read_json,natural_key
import argparse
import json
import html
import sys
from pathlib import Path
from typing import Optional


class GeradorDeRelatorio:
    """Gera relatório HTML interativo a partir de resultados de avaliação."""

    def __init__(self, workspace: Path, iteration: int,
                 output: Optional[Path] = None, previous_workspace: Optional[Path] = None):
        """
        Inicializa o gerador de relatório.

        Args:
            workspace: Caminho para o diretório workspace
            iteration: Número da iteração a reportar
            output: Caminho para o arquivo HTML de saída (opcional)
            previous_workspace: Workspace anterior para comparação (opcional)
        """
        self.workspace = workspace.resolve()
        self.iteration = iteration
        self.dir_iteracao = self.workspace / f"iteration-{iteration}"
        self.output = output or (self.dir_iteracao / "report.html")
        self.previous_workspace = previous_workspace.resolve() if previous_workspace else None
        self.evals_data: list[dict] = []
        self.benchmark_data: dict = {}
        self.previous_benchmark: dict = {}
        self.pipeline_data: dict = {}  # triage, study, dissection, knowledge_accuracy

    def _carregar_dados_eval(self, eval_dir: Path) -> dict:
        """Carrega todos os dados de um diretório de eval."""
        eval_id = eval_dir.name.removeprefix("eval-")
        dados = {"eval_id": eval_id, "configs": {}}

        for config in ["with_skill", "without_skill"]:
            config_dir = eval_dir / config
            if not config_dir.exists():
                continue

            config_dados = {}

            # Carregar output
            output_path = config_dir / "output.txt"
            if output_path.exists():
                config_dados["output"] = output_path.read_text(encoding="utf-8")

            # Carregar timing
            timing_path = config_dir / "timing.json"
            if timing_path.exists():
                try:
                    config_dados["timing"] = json.loads(timing_path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    config_dados["timing"] = {}

            # Carregar grading
            grading_path = config_dir / "grading.json"
            if grading_path.exists():
                try:
                    config_dados["grading"] = normalize_grade(read_json(grading_path)) or {}
                except json.JSONDecodeError:
                    config_dados["grading"] = {}

            # Carregar stderr
            stderr_path = config_dir / "stderr.txt"
            if stderr_path.exists():
                config_dados["stderr"] = stderr_path.read_text(encoding="utf-8")

            dados["configs"][config] = config_dados

        # Extrair prompt do timing (qualquer config serve)
        for config in ["with_skill", "without_skill"]:
            timing = dados["configs"].get(config, {}).get("timing", {})
            if timing.get("prompt"):
                dados["prompt"] = timing["prompt"]
                dados["expected_output"] = timing.get("expected_output", "")
                break

        return dados

    def carregar_dados(self) -> bool:
        """Carrega todos os dados da iteração para o relatório."""
        if not self.dir_iteracao.exists():
            print(f"❌ Diretório de iteração não encontrado: {self.dir_iteracao}")
            return False

        # Carregar dados de cada eval
        eval_dirs = sorted(
            [d for d in self.dir_iteracao.iterdir()
             if d.is_dir() and d.name.startswith("eval-")], key=lambda d:natural_key(d.name)
        )

        if not eval_dirs:
            print(f"❌ Nenhum diretório eval-N encontrado em: {self.dir_iteracao}")
            return False

        for eval_dir in eval_dirs:
            self.evals_data.append(self._carregar_dados_eval(eval_dir))

        # Carregar benchmark se existir
        benchmark_path = self.dir_iteracao / "benchmark.json"
        if benchmark_path.exists():
            try:
                self.benchmark_data = json.loads(benchmark_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass

        # Carregar dados de pipeline
        self._carregar_dados_pipeline()

        # Carregar benchmark anterior para comparação
        if self.previous_workspace:
            prev_bench = self.previous_workspace / f"iteration-{self.iteration}" / "benchmark.json"
            if prev_bench.exists():
                try:
                    self.previous_benchmark = json.loads(prev_bench.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    pass

        print(f"   ✅ {len(self.evals_data)} eval(s) carregado(s)")
        return True

    def _carregar_dados_pipeline(self):
        """Carrega dados de pipeline: triage, study, dissection, knowledge_accuracy."""
        self.pipeline_data = pipeline_artifacts(self.workspace)

    def _has_pipeline_data(self) -> bool:
        """Verifica se existem dados de pipeline para exibir."""
        return bool(self.pipeline_data)

    def _gerar_aba_pipeline(self) -> str:
        """Gera conteudo HTML da aba Pipeline."""
        if not self.pipeline_data:
            return "<p>Nenhum dado de pipeline disponivel.</p>"

        partes = []

        # --- Triage ---
        triage = self.pipeline_data.get("triage")
        if triage:
            path_used = triage.get("route",triage.get("path",triage.get("pipeline","desconhecido")))
            partes.append(f"""
            <h2>&#x1F6A6; Triage — Pipeline Path</h2>
            <table>
                <tr><th>Campo</th><th>Valor</th></tr>
                <tr><td><strong>Pipeline</strong></td><td>{self._escape(str(path_used))}</td></tr>
            </table>
            """)

            # Sinais e scores do triage
            signals = triage.get("signals", triage.get("scores", {}))
            if isinstance(signals,dict) and signals:
                signal_rows = ""
                for key, val in signals.items():
                    if isinstance(val, float):
                        display_val = f"{val:.2f}"
                    else:
                        display_val = self._escape(str(val))
                    signal_rows += f"<tr><td>{self._escape(str(key))}</td><td>{display_val}</td></tr>\n"
                partes.append(f"""
                <h2>&#x1F4E1; Triage Signals &amp; Scores</h2>
                <table>
                    <tr><th>Signal</th><th>Value</th></tr>
                    {signal_rows}
                </table>
                """)

            # Campos extras do triage (excluindo os ja mostrados)
            extras_keys = [k for k in triage.keys() if k not in ("path", "pipeline", "signals", "scores")]
            if extras_keys:
                extra_rows = ""
                for key in extras_keys:
                    val = triage[key]
                    if isinstance(val, (dict, list)):
                        display_val = f"<pre style='margin:0;white-space:pre-wrap;'>{self._escape(json.dumps(val, indent=2, ensure_ascii=False))}</pre>"
                    else:
                        display_val = self._escape(str(val))
                    extra_rows += f"<tr><td>{self._escape(str(key))}</td><td>{display_val}</td></tr>\n"
                partes.append(f"""
                <h2>&#x1F50D; Triage Details</h2>
                <table>
                    <tr><th>Field</th><th>Value</th></tr>
                    {extra_rows}
                </table>
                """)

        # --- Study Bundle ---
        studies = self.pipeline_data.get("studies")
        if studies:
            partes.append("<h2>&#x1F4DA; Study Bundle Summary</h2>")
            for i, study in enumerate(studies):
                study_name = study.get("topic",study.get("tema",study.get("name", f"Estudo {i+1}")))
                study_rows = ""
                for key, val in study.items():
                    if isinstance(val, (dict, list)):
                        display_val = f"<pre style='margin:0;white-space:pre-wrap;'>{self._escape(json.dumps(val, indent=2, ensure_ascii=False))}</pre>"
                    elif isinstance(val, float):
                        display_val = f"{val:.2f}"
                    else:
                        display_val = self._escape(str(val))
                    study_rows += f"<tr><td>{self._escape(str(key))}</td><td>{display_val}</td></tr>\n"
                partes.append(f"""
                <h3 style="color:#e94560; margin:12px 0 8px;">{self._escape(str(study_name))}</h3>
                <table>
                    <tr><th>Field</th><th>Value</th></tr>
                    {study_rows}
                </table>
                """)

        # --- Dissection ---
        dissection = self.pipeline_data.get("dissection")
        if dissection:
            partes.append("<h2>&#x1F52C; Dissection Summary</h2>")
            dissection_rows = ""
            for key, val in dissection.items():
                if isinstance(val, (dict, list)):
                    display_val = f"<pre style='margin:0;white-space:pre-wrap;'>{self._escape(json.dumps(val, indent=2, ensure_ascii=False))}</pre>"
                elif isinstance(val, float):
                    display_val = f"{val:.2f}"
                else:
                    display_val = self._escape(str(val))
                dissection_rows += f"<tr><td>{self._escape(str(key))}</td><td>{display_val}</td></tr>\n"
            partes.append(f"""
            <table>
                <tr><th>Field</th><th>Value</th></tr>
                {dissection_rows}
            </table>
            """)

        # --- Knowledge Accuracy ---
        ka = self.pipeline_data.get("knowledge_accuracy")
        if ka:
            partes.append("<h2>&#x1F3AF; Cobertura lexical</h2>")

            # Highlight top-level accuracy if present
            accuracy = ka.get("score")
            if accuracy is not None:
                if isinstance(accuracy, float) and accuracy <= 1.0:
                    accuracy_display = f"{accuracy:.1%}"
                else:
                    accuracy_display = str(accuracy)
                cor = "positive" if (isinstance(accuracy, (int, float)) and accuracy >= 0.8) else "negative"
                partes.append(f"""
                <p style="font-size:1.4em; margin:12px 0;">
                    Sobreposição de palavras: <strong class="{cor}">{self._escape(accuracy_display)}</strong>
                </p>
                """)

            ka_rows = ""
            for key, val in ka.items():
                if isinstance(val, (dict, list)):
                    display_val = f"<pre style='margin:0;white-space:pre-wrap;'>{self._escape(json.dumps(val, indent=2, ensure_ascii=False))}</pre>"
                elif isinstance(val, float):
                    if val <= 1.0:
                        display_val = f"{val:.1%}"
                    else:
                        display_val = f"{val:.2f}"
                else:
                    display_val = self._escape(str(val))
                ka_rows += f"<tr><td>{self._escape(str(key))}</td><td>{display_val}</td></tr>\n"
            partes.append(f"""
            <table>
                <tr><th>Metric</th><th>Value</th></tr>
                {ka_rows}
            </table>
            """)

        return "\n".join(partes)

    def _escape(self, texto: str) -> str:
        """Escapa texto para inserção segura no HTML."""
        return html.escape(str(texto)) if texto is not None else ""

    def _gerar_css(self) -> str:
        """Gera estilos CSS inline para o relatório."""
        return """
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
               background: #1a1a2e; color: #e0e0e0; line-height: 1.6; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        h1 { color: #e94560; margin-bottom: 8px; font-size: 1.8em; }
        h2 { color: #0f3460; background: #16213e; padding: 12px 16px;
             border-radius: 8px; margin: 20px 0 12px; font-size: 1.2em; color: #e0e0e0; }
        .subtitle { color: #888; margin-bottom: 24px; }
        .tabs { display: flex; gap: 4px; margin-bottom: 0; }
        .tab { padding: 10px 24px; cursor: pointer; background: #16213e;
               border: 1px solid #0f3460; border-bottom: none; border-radius: 8px 8px 0 0;
               color: #888; font-weight: 500; transition: all 0.2s; }
        .tab.active { background: #0f3460; color: #e94560; }
        .tab:hover { color: #e94560; }
        .tab-content { display: none; background: #16213e; border: 1px solid #0f3460;
                       border-radius: 0 8px 8px 8px; padding: 20px; }
        .tab-content.active { display: block; }
        .eval-card { background: #1a1a2e; border: 1px solid #333; border-radius: 8px;
                     margin-bottom: 16px; overflow: hidden; }
        .eval-header { padding: 12px 16px; cursor: pointer; display: flex;
                       justify-content: space-between; align-items: center;
                       background: #16213e; border-bottom: 1px solid #333; }
        .eval-header:hover { background: #1e2a4a; }
        .eval-header .badge { padding: 2px 8px; border-radius: 4px; font-size: 0.8em; }
        .badge.pass { background: #28a745; color: white; }
        .badge.fail { background: #dc3545; color: white; }
        .badge.na { background: #666; color: white; }
        .eval-body { display: none; padding: 16px; }
        .eval-body.open { display: block; }
        .prompt-box { background: #0d1117; border: 1px solid #444; border-radius: 6px;
                      padding: 12px; margin-bottom: 12px; white-space: pre-wrap;
                      font-family: monospace; font-size: 0.9em; }
        .output-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
        .output-col h4 { margin-bottom: 8px; color: #e94560; font-size: 0.95em; }
        .output-box { background: #0d1117; border: 1px solid #444; border-radius: 6px;
                      padding: 12px; max-height: 400px; overflow-y: auto;
                      white-space: pre-wrap; font-family: monospace; font-size: 0.85em; }
        .metrics { display: flex; gap: 16px; margin-top: 8px; font-size: 0.85em; color: #888; }
        .feedback-area { margin-top: 12px; }
        .feedback-area textarea { width: 100%; background: #0d1117; color: #e0e0e0;
                                   border: 1px solid #444; border-radius: 6px; padding: 8px;
                                   font-family: inherit; resize: vertical; min-height: 60px; }
        table { width: 100%; border-collapse: collapse; margin: 12px 0; }
        th, td { padding: 10px 14px; text-align: left; border-bottom: 1px solid #333; }
        th { background: #0f3460; color: #e0e0e0; font-weight: 600; }
        td { background: #1a1a2e; }
        tr:hover td { background: #1e2a4a; }
        .positive { color: #28a745; }
        .negative { color: #dc3545; }
        .btn { padding: 8px 20px; background: #e94560; color: white; border: none;
               border-radius: 6px; cursor: pointer; font-weight: 500; margin-top: 12px; }
        .btn:hover { background: #c73550; }
        .arrow { transition: transform 0.2s; display: inline-block; }
        .arrow.open { transform: rotate(90deg); }
        @media (max-width: 768px) { .output-grid { grid-template-columns: 1fr; } }
        """

    def _gerar_js(self) -> str:
        """Gera JavaScript inline para interatividade."""
        return """
        function switchTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            document.querySelector('[data-tab="' + tabName + '"]').classList.add('active');
            document.getElementById('tab-' + tabName).classList.add('active');
        }

        function toggleEval(evalId) {
            var body = document.getElementById('eval-body-' + evalId);
            var arrow = document.getElementById('arrow-' + evalId);
            body.classList.toggle('open');
            arrow.classList.toggle('open');
        }

        function downloadFeedback() {
            var feedback = {};
            document.querySelectorAll('.feedback-input').forEach(function(el) {
                var evalId = el.getAttribute('data-eval-id');
                if (el.value.trim()) {
                    feedback[evalId] = el.value.trim();
                }
            });
            var blob = new Blob([JSON.stringify(feedback, null, 2)],
                                {type: 'application/json'});
            var url = URL.createObjectURL(blob);
            var a = document.createElement('a');
            a.href = url;
            a.download = 'feedback.json';
            a.click();
            URL.revokeObjectURL(url);
        }
        """

    def _gerar_aba_outputs(self) -> str:
        """Gera conteúdo HTML da aba de outputs."""
        partes = []

        feedback = read_json(self.dir_iteracao/"feedback.json",{})
        summary = read_json(self.dir_iteracao/"eval_summary.json",{}) or {}
        baseline = "Versão anterior" if summary.get("baseline_skill") else "Sem skill"
        if not summary.get("isolated_evaluation"):
            partes.append("<p>Rodada histórica sem isolamento comprovado.</p>")
        for index, ev in enumerate(self.evals_data):
            ident = ev["eval_id"]
            directory = self.dir_iteracao / ("eval-"+ident)
            prompt = self._escape(ev.get("prompt",""))
            partes.append(f"<details class='eval-card'><summary>Teste {self._escape(ident)}</summary><p>{prompt}</p>")
            if ev.get("expected_output"):
                partes.append("<p>Esperado: "+self._escape(ev["expected_output"])+"</p>")
            for arm,label in (("with_skill","Com skill"),("without_skill",baseline)):
                record = ev["configs"].get(arm,{})
                grade = record.get("grading") or {}
                timing = record.get("timing",{})
                status = {True:"Aprovado",False:"Reprovado"}.get(grade.get("passed"),"Sem nota")
                partes.append(f"<h3>{label} · {status}</h3><pre>{self._escape(record.get('output',''))}</pre>")
                if record.get("stderr"):
                    partes.append("<pre>"+self._escape(record["stderr"])+"</pre>")
                for key in ("duration_ms","total_tokens","skill_name","skill_sha256","snapshot_sha256"):
                    if timing.get(key) is not None:
                        partes.append("<p>"+key+": "+self._escape(timing[key])+"</p>")
                for item in grade.get("expectations",[]):
                    partes.append("<p>"+self._escape(item["text"])+" — "+self._escape(item["evidence"])+"</p>")
            for file in ("comparison.json","analysis.json","review-error.txt"):
                path = directory/file
                if path.is_file():
                    partes.append("<pre>"+self._escape(path.read_text(encoding="utf-8"))+"</pre>")
            comment = feedback.get(ident,"") if isinstance(feedback,dict) else ""
            partes.append(f"<label>Feedback <textarea class='feedback-input' data-eval-id='{self._escape(ident)}'>{self._escape(comment)}</textarea></label></details>")

        partes.append("""
        <button class="btn" onclick="downloadFeedback()">&#x1F4BE; Baixar Feedback (JSON)</button>
        """)

        return "\n".join(partes)

    def _gerar_aba_benchmark(self) -> str:
        """Gera conteúdo HTML da aba de benchmark."""
        if not self.benchmark_data:
            return "<p>Dados de benchmark não disponíveis. Execute forge_benchmark.py primeiro.</p>"

        data = self.benchmark_data
        rows = ["<p>Médias descritivas. A coluna n informa quantos casos sustentam cada medida.</p>",
                "<table><tr><th>Medida</th><th>Com skill</th><th>Controle</th><th>Diferença pareada</th></tr>"]
        for key,title in (("pass_rate","Aprovação"),("scores","Pontuação"),("timing_ms","Tempo (ms)"),("tokens","Tokens")):
            cells = []
            for arm in ("with_skill","without_skill"):
                stat = data.get(arm,{}).get(key,{})
                value = stat.get("mean")
                if not stat.get("count") or value is None:
                    cells.append("Sem nota" if key in ("scores","pass_rate") else "Sem medição")
                else:
                    number = f"{value:.1%}" if key=="pass_rate" else f"{value:.2f}"
                    cells.append(f"{number} (n={int(stat['count'])})")
            delta = data.get("delta",{}).get(key,{})
            diff = delta.get("absolute")
            cells.append(f"{diff:+.3f} (n={int(delta['pairs'])})" if delta.get("pairs") and diff is not None else "Sem pares")
            rows.append("<tr><td>"+"</td><td>".join([title,*cells])+"</td></tr>")
        rows.append("</table>")
        if self.previous_benchmark:
            previous = self.previous_benchmark.get("with_skill",{}).get("pass_rate",{})
            if previous.get("count"):
                rows.append(f"<p>Aprovação na rodada anterior: {previous['mean']:.1%} (n={int(previous['count'])})</p>")
        return "".join(rows)

    def gerar_html(self) -> str:
        """Gera o documento HTML completo autocontido."""
        aba_outputs = self._gerar_aba_outputs()
        aba_benchmark = self._gerar_aba_benchmark()

        # Pipeline tab — condicional
        has_pipeline = self._has_pipeline_data()
        aba_pipeline = self._gerar_aba_pipeline() if has_pipeline else ""

        pipeline_tab_btn = ""
        pipeline_tab_content = ""
        if has_pipeline:
            pipeline_tab_btn = """
            <div class="tab" data-tab="pipeline" onclick="switchTab('pipeline')">
                &#x1F6A6; Pipeline
            </div>"""
            pipeline_tab_content = f"""
        <div class="tab-content" id="tab-pipeline">
            {aba_pipeline}
        </div>"""

        return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Forge Report — Iteração {self.iteration}</title>
    <style>{self._gerar_css()}</style>
</head>
<body>
    <div class="container">
        <h1>&#x1F525; Forge Report</h1>
        <p class="subtitle">Iteração {self.iteration} &mdash; {len(self.evals_data)} eval(s)
           &mdash; Workspace: {self._escape(str(self.workspace))}</p>

        <div class="tabs">
            <div class="tab active" data-tab="outputs" onclick="switchTab('outputs')">
                &#x1F4DD; Outputs
            </div>
            <div class="tab" data-tab="benchmark" onclick="switchTab('benchmark')">
                &#x1F4CA; Benchmark
            </div>{pipeline_tab_btn}
        </div>

        <div class="tab-content active" id="tab-outputs">
            {aba_outputs}
        </div>

        <div class="tab-content" id="tab-benchmark">
            {aba_benchmark}
        </div>{pipeline_tab_content}
    </div>

    <script>{self._gerar_js()}</script>
</body>
</html>"""

    def executar(self) -> dict:
        """
        Executa a geração do relatório HTML completo.

        Carrega dados, gera HTML e salva no arquivo de saída.
        """
        print(f"📝 Forge Report — Gerando relatório HTML")
        print(f"   📂 Workspace: {self.workspace}")
        print(f"   🔄 Iteração: {self.iteration}")

        if not self.carregar_dados():
            return {"erro": "Falha ao carregar dados"}

        # Gerar HTML
        print(f"   ▶ Gerando HTML...")
        html_content = self.gerar_html()

        # Salvar arquivo
        self.output = Path(self.output)
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.output.write_text(html_content, encoding="utf-8")

        tamanho_kb = self.output.stat().st_size / 1024

        print(f"\n🏁 Relatório gerado!")
        print(f"   💾 Arquivo: {self.output}")
        print(f"   📏 Tamanho: {tamanho_kb:.1f} KB")
        print(f"   📊 Evals: {len(self.evals_data)}")
        print(f"   🌐 Abrir: file://{self.output}")

        return {
            "output": str(self.output),
            "evals": len(self.evals_data),
            "size_kb": round(tamanho_kb, 1),
        }


def main():
    """Ponto de entrada principal do script."""
    parser = argparse.ArgumentParser(
        description="Forge Report — Gera visualizador HTML para resultados de eval"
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
        help="Número da iteração a reportar (padrão: 1)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Caminho para o arquivo HTML de saída (padrão: workspace/iteration-N/report.html)",
    )
    parser.add_argument(
        "--previous-workspace",
        default=None,
        help="Workspace anterior para comparação entre iterações (opcional)",
    )

    args = parser.parse_args()

    gerador = GeradorDeRelatorio(
        workspace=Path(args.workspace),
        iteration=args.iteration,
        output=Path(args.output) if args.output else None,
        previous_workspace=Path(args.previous_workspace) if args.previous_workspace else None,
    )

    resultado = gerador.executar()

    if "erro" in resultado:
        print(f"\n❌ {resultado['erro']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
