import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from forge_eval import ExecutorDeEval
from forge_benchmark import AgregadorDeBenchmark
from forge_report import GeradorDeRelatorio
from forge_knowledge_accuracy import load_claims
from forge_optimize import OtimizadorDeDescricao


class EvaluationFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.skill = self.root / "skill"
        self.skill.mkdir()
        (self.skill / "SKILL.md").write_text(
            "---\nname: foo\ndescription: teste válido\n---\nExato"
        )
        self.cases = self.root / "cases.json"
        self.cases.write_text(
            json.dumps({"evals": [{"id": "eval-1", "prompt": "test", "assertions": ["correct"]}]})
        )
        self.runner = ExecutorDeEval(self.skill, self.cases, self.root / "ws", 1)
        self.cfg = self.root / "ws/iteration-1/eval-1/with_skill"

    def test_contained_ids(self):
        self.cases.write_text('{"evals":[{"id":"../x","prompt":"test"}]}')
        self.assertFalse(self.runner.carregar_evals())

    def test_isolated_comparison(self):
        def fake(cmd, **kwargs):
            self.assertIn("--restricted", cmd)
            self.assertIn("--setting-sources", cmd)
            self.assertNotIn("--bare", cmd)
            self.assertIn("--strict-mcp-config", cmd)
            self.assertNotEqual(kwargs["cwd"], Path.cwd())
            if "--plugin-dir" in cmd:
                plugin = Path(cmd[cmd.index("--plugin-dir") + 1])
                self.assertEqual(
                    (plugin / "skills/foo/SKILL.md").read_text(),
                    (self.skill / "SKILL.md").read_text(),
                )
            events = [
                {
                    "subtype": "init",
                    "skills": ["forge-test:foo"] if "--plugin-dir" in cmd else [],
                    "tools": ["Read", "Skill"],
                },
                {
                    "type": "assistant",
                    "message": {
                        "content": [
                            {
                                "type": "tool_use",
                                "id": "native1",
                                "name": "Skill",
                                "input": {"skill": "forge-test:foo"},
                            }
                        ]
                    },
                },
                {
                    "type": "user",
                    "message": {
                        "content": [
                            {"type": "tool_result", "tool_use_id": "native1", "content": "success"}
                        ]
                    },
                },
                {
                    "type": "result",
                    "result": "worked",
                    "usage": {"input_tokens": 2, "output_tokens": 3},
                },
            ]
            return subprocess.CompletedProcess(cmd, 0, "\n".join(map(json.dumps, events)), "")

        with patch("subprocess.run", side_effect=fake):
            result = self.runner.executar_todos()
            self.assertNotIn("erro", result)
            self.assertIn("erro", self.runner.executar_todos())
        self.assertEqual(json.loads((self.cfg / "timing.json").read_text())["total_tokens"], 5)

    def test_missing_grade_and_legacy_grade(self):
        self.cfg.mkdir(parents=True)
        ag = AgregadorDeBenchmark(self.root / "ws", 1)
        self.assertIsNone(ag._coletar_dados_por_config("with_skill")["pass_rate"]["mean"])
        (self.cfg / "grading.json").write_text(
            json.dumps({"assertivas": [{"text": "correct", "passed": True, "evidence": "worked"}]})
        )
        self.assertEqual(ag._coletar_dados_por_config("with_skill")["pass_rate"]["mean"], 1)

    def test_report_errors_and_feedback(self):
        self.cfg.mkdir(parents=True)
        (self.cfg / "stderr.txt").write_text("Falha <insegura>")
        (self.cfg.parents[1] / "feedback.json").write_text('{"1":"Comentários anteriores"}')
        report = GeradorDeRelatorio(self.root / "ws", 1)
        report.carregar_dados()
        html = report.gerar_html()
        self.assertIn("Falha &lt;insegura&gt;", html)
        self.assertIn("Comentários anteriores", html)

    def test_validated_claims_only(self):
        self.cases.write_text(
            "claim_id,afirmacao,nivel_certeza,fonte\na,True,Absolute Truth,source\nb,Unknown,Indeterminado,source\n"
        )
        self.assertEqual([c["claim_id"] for c in load_claims(self.cases)], ["a"])

    def test_failed_model_cannot_be_description(self):
        obj = OtimizadorDeDescricao(self.skill)
        with patch("subprocess.run", side_effect=FileNotFoundError("missing")):
            with self.assertRaises(RuntimeError):
                obj._chamar_claude("hello")

    def test_grade_requires_full_evidence(self):
        from forge_grading import normalize_grade

        good = {"expectations": [{"text": "a", "passed": True, "evidence": "ok"}]}
        self.assertIsNone(normalize_grade(good, ["b"]))
        self.assertIsNone(normalize_grade({"expectations": [{"text": "a", "passed": True}]}))
        self.assertEqual(normalize_grade(good, ["a"])["score"], 1)

    def test_no_delta_for_unpaired_samples(self):
        ag = AgregadorDeBenchmark(self.root, 1)
        one = {"per_eval": {"1": {"passed": True}}}
        two = {"per_eval": {"2": {"passed": True}}}
        self.assertIsNone(ag._calcular_delta(one, two)["pass_rate"]["absolute"])

    def test_legacy_assertion_objects_and_local_files(self):
        self.cases.write_text(
            json.dumps(
                {
                    "evals": [
                        {
                            "id": "1",
                            "prompt": "ok",
                            "assertions": [{"text": "exato", "type": "content"}],
                        }
                    ]
                }
            )
        )
        self.assertTrue(self.runner.carregar_evals())
        self.assertEqual(self.runner.dados_evals["evals"][0]["assertions"], ["exato"])

    def test_report_picks_current_study(self):
        from forge_benchmark import pipeline_artifacts

        selected = self.root / "stage-a-study/2026-11-25/um"
        selected.mkdir(parents=True)
        (selected / "index.json").write_text('{"topic":"um"}')
        (self.root / "pipeline-summary.json").write_text(
            json.dumps({"stages": {"study": str(selected.relative_to(self.root))}})
        )
        self.assertEqual(pipeline_artifacts(self.root)["studies"][0]["topic"], "um")

    def test_explicit_source_for_claim(self):
        self.cases.write_text(
            "claim_id,afirmacao,certeza,fontes\na,Um,provavel_forte,fonte1\nb,Dois,provavel_forte,\n"
        )
        self.assertEqual([c["claim_id"] for c in load_claims(self.cases)], ["a"])

    def test_failed_pair_is_excluded_from_metrics(self):
        self.cfg.mkdir(parents=True)
        (self.cfg / "grading.json").write_text('{"assertions_total":1,"assertions_passed":1}')
        (self.cfg.parent / "review-error.txt").write_text("Inventário divergente")
        ag = AgregadorDeBenchmark(self.root / "ws", 1)
        self.assertEqual(ag._coletar_dados_por_config("with_skill")["pass_rate"]["count"], 0)

    def test_short_holdout_keeps_original_on_tie(self):
        optimizer = OtimizadorDeDescricao(self.skill, 1, 4)
        cases = [{"id": i, "query": str(i), "should_trigger": i < 2} for i in range(4)]

        def generate():
            optimizer.queries = cases
            return True

        def score(desc, samples):
            train = samples is optimizer.train_set
            return {
                "score": 1.0 if train and desc == "nova" else 0.5,
                "falhas": (
                    [] if desc == "nova" else [{"query": "0", "expected": True, "got": False}]
                ),
            }

        with patch.object(optimizer, "gerar_queries", side_effect=generate), patch.object(
            optimizer, "_avaliar_descricao", side_effect=score
        ), patch.object(optimizer, "_melhorar_descricao", return_value="nova"):
            result = optimizer.executar()
        self.assertEqual(result["best_description"], "teste válido")
        self.assertEqual(result["original_test_score"], 0.5)

    def test_snapshot_fingerprint_tracks_resources(self):
        from forge_eval_runtime import snapshot_digest

        before = snapshot_digest(self.skill)
        (self.skill / "references").mkdir()
        (self.skill / "references/ref.md").write_text("mudança no método")
        self.assertNotEqual(before, snapshot_digest(self.skill))

    def test_session_rejects_unrelated_loaded_skill(self):
        from forge_eval_runtime import run_session

        events = [
            {"subtype": "init", "skills": ["extra-meu"], "tools": [], "plugins": []},
            {"type": "result", "result": "OK"},
        ]
        completed = subprocess.CompletedProcess([], 0, "\n".join(map(json.dumps, events)), "")
        with patch("subprocess.run", return_value=completed):
            with self.assertRaisesRegex(RuntimeError, "skill externa"):
                run_session("Teste", evaluation=True)

    def test_approved_trigger_file_is_reused_without_generation(self):
        obj = OtimizadorDeDescricao(self.skill)
        cases = [{"prompt": str(i), "should_trigger": i < 2} for i in range(4)]
        (self.skill / "trigger_evals.json").write_text(json.dumps({"queries": cases}))
        with patch.object(
            obj, "_chamar_claude", side_effect=AssertionError("deveria usar casos existentes")
        ):
            self.assertTrue(obj.gerar_queries())
        self.assertEqual(obj.queries[0]["query"], "0")

    def test_fast_run_does_not_adopt_stale_study(self):
        from forge_benchmark import pipeline_artifacts

        stale = self.root / "stage-a-study/old/outro"
        stale.mkdir(parents=True)
        (stale / "index.json").write_text('{"topic":"outro"}')
        (self.root / "pipeline-summary.json").write_text(
            '{"stages":{"study":null,"dissection":null}}'
        )
        self.assertNotIn("studies", pipeline_artifacts(self.root))

    def test_legacy_weights_enforce_threshold_on_readback(self):
        from forge_grading import normalize_grade

        case = {
            "id": "x",
            "prompt": "p",
            "expected_assertions": [
                {"id": "a", "description": "one", "weight": 2},
                {"id": "b", "description": "two", "weight": 1},
            ],
            "max_score": 3,
            "pass_threshold": 2,
        }
        self.cases.write_text(json.dumps({"evals": [case]}))
        self.assertTrue(self.runner.carregar_evals())
        rubric = self.runner.dados_evals["evals"][0]["rubric"]
        raw = {
            "expectations": [
                {"text": "one", "passed": True, "evidence": "exato"},
                {"text": "two", "passed": False, "evidence": "ausente"},
            ]
        }
        scored = normalize_grade(raw, ["one", "two"], rubric)
        self.assertEqual(scored["score"], 2 / 3)
        self.assertTrue(normalize_grade(scored)["passed"])
        case["max_score"] = 7
        self.cases.write_text(json.dumps({"evals": [case]}))
        self.assertFalse(self.runner.carregar_evals())

    def test_grading_existing_never_reexecutes_or_regrades(self):
        case = {
            "id": "x",
            "prompt": "pedido",
            "expected_assertions": [{"id": "z", "description": "uma regra", "weight": 3}],
            "max_score": 3,
            "pass_threshold": 2,
        }
        self.cases.write_text(json.dumps({"evals": [case]}))
        rd = self.root / "ws/iteration-1"
        for arm in ("with_skill", "without_skill"):
            d = rd / "eval-x" / arm
            d.mkdir(parents=True)
            (d / "output.txt").write_text("exemplo")
            (d / "timing.json").write_text(json.dumps({"prompt": "pedido", "exit_code": 0}))
        (rd / "eval_summary.json").write_text(
            json.dumps(
                {"isolated_evaluation": True, "skill_path": str(self.skill), "results": {"x": {}}}
            )
        )

        def judge(role, payload, *args):
            if role == "avaliador":
                return {
                    "expectations": [{"text": "uma regra", "passed": True, "evidence": "exemplo"}]
                }
            if role == "comparador":
                return {"winner": "tie", "reasoning": "iguais"}
            return {"summary": "idem", "recommendations": []}

        with patch("forge_grading.ask_reviewer", side_effect=judge) as calls:
            self.assertNotIn("erro", self.runner.grade_existing())
            self.assertNotIn("erro", self.runner.grade_existing())
            self.assertEqual(calls.call_count, 4)
        self.assertEqual(
            json.loads((rd / "eval-x/with_skill/grading.json").read_text())["points"], 3
        )

    def test_snapshot_matches_public_resource_boundary(self):
        from forge_eval_runtime import install_snapshot

        for rel in ("references/manual.md", "assets/.env.local", "evals/evals.json", "LICENSE"):
            path = self.skill / rel
            path.parent.mkdir(exist_ok=True)
            path.write_text("fixture")
        install_snapshot(self.skill, self.root / "plugin")
        snapshot = self.root / "plugin/skills/foo"
        self.assertTrue((snapshot / "evals/evals.json").exists())
        self.assertTrue((snapshot / "LICENSE").exists())
        self.assertFalse((snapshot / "assets/.env.local").exists())

    def test_dynamic_skill_rejected_before_process(self):
        from forge_eval_runtime import install_snapshot

        for body in (
            "Contexto !" + chr(96) + "pwd" + chr(96),
            chr(96) * 3 + "!\npwd\n" + chr(96) * 3,
        ):
            (self.skill / "SKILL.md").write_text(
                "---\nname: foo\ndescription: exemplo\n---\n" + body
            )
            with self.assertRaisesRegex(ValueError, "dinâmic"):
                install_snapshot(self.skill, self.root / "plugin")

    def test_case_file_cannot_be_attachment(self):
        self.cases.write_text(
            json.dumps({"evals": [{"id": 1, "prompt": "a", "files": [str(self.cases)]}]})
        )
        self.assertFalse(self.runner.carregar_evals())
