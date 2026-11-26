import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class PipelineContract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def run_tool(self, name, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / (name + ".py")), *map(str, args)], capture_output=True, text=True)

    def test_no_unreviewed_fast_default(self):
        result = self.run_tool("forge_pipeline", "--topic", "risco", "--workspace", self.work)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.work / "triage.json").exists())

    def test_scoring_and_abbreviated_index(self):
        result = self.run_tool("forge_pipeline", "--topic", "Revisão", "--signals", "output-alto-risco", "--workspace", self.work)
        self.assertEqual(result.returncode, 0, result.stderr)
        stages = json.loads((self.work / "pipeline-summary.json").read_text())["stages"]
        self.assertFalse(Path(stages["study"]).is_absolute())
        index = json.loads((self.work / stages["study"] / "index.json").read_text())
        self.assertEqual(index["pipeline_mode"], "abbreviated")
        self.assertEqual(len(index["files"]), 3)

    def test_explicit_empty_triage_and_invalid_weights(self):
        for signals, expected in [("", 0), ("output-alto-risco:0", 1), ("unknown:5", 1)]:
            result = self.run_tool("forge_triage", "--signals", signals, "--topic", "x", "--output", self.work / "triage.json")
            self.assertEqual(result.returncode == 0, expected == 0)

    def test_rerun_preserves_index(self):
        args = ("--tema", "tema", "--pipeline-mode", "full", "--output", self.work)
        self.assertEqual(self.run_tool("estudador_save_bundle", *args).returncode, 0)
        index = next(self.work.rglob("index.json"))
        data = json.loads(index.read_text())
        data["observacao"] = "original"
        index.write_text(json.dumps(data))
        self.assertEqual(self.run_tool("estudador_save_bundle", *args).returncode, 0)
        self.assertEqual(json.loads(index.read_text()), data)

    def test_manifest_and_validation(self):
        result = self.run_tool("forge_pipeline", "--topic", "tema", "--path", "deep", "--workspace", self.work)
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = next(self.work.rglob("dissection-manifest.json"))
        data = json.loads(manifest.read_text())
        self.assertEqual(len(data["extracted_methodology"]), 5)
        self.assertNotEqual(self.run_tool("dissector_validate", "--path", manifest.parent).returncode, 0)
        data["status"] = "complete"
        data["skill_recommendations"].update(architecture_pattern="workflow", estimated_complexity="complex")
        for filename in data["extracted_methodology"].values():
            (manifest.parent / filename).write_text("Procedimento verificado.")
        manifest.write_text(json.dumps(data))
        self.assertEqual(self.run_tool("dissector_validate", "--manifest", manifest).returncode, 0)
        study = next(self.work.rglob("index.json")).parent
        self.assertEqual(self.run_tool("dissector_extract", "--study-bundle", study, "--output", manifest.parent).returncode, 0)
        self.assertEqual(json.loads(manifest.read_text()), data)

    def test_real_sources(self):
        src = self.work / "sources.json"
        dst = self.work / "normalized.json"
        src.write_text(json.dumps({"fontes":[{"id":"doc","tier":"ouro","claims":["C1","C2"]}]}))
        self.assertEqual(self.run_tool("estudador_normalize_sources", "--input", src, "--output", dst).returncode, 0)
        self.assertEqual([row["claim_id"] for row in json.loads(dst.read_text())], ["C1","C2"])

    def test_study_check_and_in_place_preservation(self):
        result = self.run_tool("estudador_save_bundle", "--tema", "doc", "--pipeline-mode", "abbreviated", "--output", self.work)
        self.assertEqual(result.returncode, 0, result.stderr)
        index = next(self.work.rglob("index.json"))
        self.assertNotEqual(self.run_tool("estudador_save_bundle", "--check", index.parent).returncode, 0)
        data = json.loads(index.read_text())
        data["status"] = "complete"
        index.write_text(json.dumps(data))
        (index.parent / "00-contexto.md").write_text("Escopo específico")
        (index.parent / "01-matriz-afirmacoes.csv").write_text("claim_id,afirmacao,nivel_certeza,fonte\nC1,Exemplo,indeterminado,F1\n")
        (index.parent / "02-fontes.json").write_text('[{"id":"F1","claims":["C1"]}]')
        self.assertEqual(self.run_tool("estudador_save_bundle", "--check", index.parent).returncode, 0)

    def test_empty_slug_no_partial_state(self):
        result = self.run_tool("forge_pipeline", "--topic", "!!!", "--workspace", self.work, "--path", "fast")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.work / "triage.json").exists())
