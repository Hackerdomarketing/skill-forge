from pathlib import Path
import json
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from forge_init import criar_habilidade
from forge_inventory import escanear_pasta
from forge_package import empacotar_habilidade
from forge_validate import validar_habilidade


class ReviewDistribution(unittest.TestCase):
    good = ("---\nname: filha\nauthor: Rafa\ncreated: 2026-11-26\n"
            "description: Usar quando a pessoa pede um exemplo de referência completo.\n---\n# Filha\nEntregue o exemplo.\n")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.skill = self.base/"filha"
        self.skill.mkdir()
        self.manual = self.skill/"SKILL.md"
        self.manual.write_text(self.good)

    def test_empty_or_whitespace_metadata_never_validates_or_packages(self):
        for text in ["", "---\n{}\n---\n# Filha", self.good.replace("name: filha", 'name: " filha "'),
                     self.good.replace("Usar quando a pessoa pede um exemplo de referência completo.", '"  "'),
                     self.good.replace("# Filha\nEntregue o exemplo.", "[TODO: primeira\nsegunda linha]")]:
            with self.subTest(text=text):
                self.manual.write_text(text)
                self.assertFalse(validar_habilidade(self.skill)[0])
                self.assertIsNone(empacotar_habilidade(self.skill,self.base))

    def test_inventory_and_delivery_share_visibility_rules(self):
        public = "references/publico/aula.md"
        hidden = ["references/workspace/original.md", "references/.private/decl.md",
                  "assets/backups/foto.jpg", "evals/iteration-1/output.txt", "assets/file.txt~",
                  "references/node_modules/some/lib.txt", "references/old.swp", "scripts/archive.PEM"]
        for name in [public,*hidden]:
            dest = self.skill/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_text("# conteúdo interno\n")
        inventory = escanear_pasta(self.skill/"references")
        self.assertEqual([public],[entry["resource"] for entry in inventory])
        archive = empacotar_habilidade(self.skill,self.base)
        with zipfile.ZipFile(archive) as zf:
            self.assertEqual({"filha/SKILL.md","filha/"+public},set(zf.namelist()))

    def test_malformed_scripts_and_broken_links_report_validation_errors(self):
        folder = self.skill/"scripts"
        folder.mkdir()
        file = folder/"binario.py"
        file.write_bytes(b"\xff\xfe")
        self.assertFalse(validar_habilidade(self.skill)[0])
        file.unlink()
        file.symlink_to(self.base/"ausente")
        self.assertFalse(validar_habilidade(self.skill)[0])

    def test_evaluation_examples_ship_without_execution_results(self):
        files = ["evals/evals.json", "evals/iteration-1/output.txt"]
        for name in files:
            path = self.skill / name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text("{}")
        with zipfile.ZipFile(empacotar_habilidade(self.skill,self.base)) as archive:
            self.assertIn("filha/evals/evals.json",archive.namelist())
            self.assertNotIn("filha/evals/iteration-1/output.txt",archive.namelist())

    def test_legacy_top_level_authorship_survives_zip(self):
        self.assertTrue(validar_habilidade(self.skill)[0])
        archive = empacotar_habilidade(self.skill,self.base)
        with zipfile.ZipFile(archive) as zf:
            self.assertEqual(self.good,zf.read("filha/SKILL.md").decode())


    def test_dissection_nested_public_files_and_unknown_legacy_fields(self):
        source = self.base / "estudo"
        source.mkdir()
        manifest_path = source/"dissection-manifest.json"
        template = Path(__file__).resolve().parents[1]/"assets/template-dissection/manifest-template.json"
        manifest = json.loads(template.read_text())
        manifest.update(topic="Documentos",status="complete")
        manifest["skill_recommendations"].update(architecture_pattern="workflow",estimated_complexity="simple")
        nested = source/"material"
        nested.mkdir()
        for key, filename in manifest["extracted_methodology"].items():
            (nested/filename).write_text("Material aprovado.")
            manifest["extracted_methodology"][key] = "material/" + filename
        (source/"originais.txt").write_text("Notas de elaboração.")
        manifest["extracted_methodology"]["notes"] = "originais.txt"
        manifest_path.write_text(json.dumps(manifest))
        target = criar_habilidade("nova",self.base,from_dissection=manifest_path,author="Rafa")
        self.assertIsNotNone(target)
        self.assertEqual(5,len(list((target/"references/material").glob("*.md"))))
        self.assertFalse((target/"references/originais.txt").exists())
        manifest["skill_recommendations"]["antipatterns"] = ["sem estrutura"]
        manifest_path.write_text(json.dumps(manifest))
        self.assertIsNone(criar_habilidade("outra",self.base,from_dissection=manifest_path))
        self.assertFalse((self.base/"outra").exists())
