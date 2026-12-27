"""Verifica o pacote que o usuário baixa, inclusive arquivos esquecidos na entrega."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from forge_common import recurso_publico
from forge_validate import validar_habilidade


class Release(unittest.TestCase):
    def test_git_checkout_and_readme_stay_outside_the_package(self):
        from forge_validate import Validador
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "README.md").write_text("# Projeto", encoding="utf-8")
            (root / ".git").mkdir()
            (root / ".git/HEAD").write_text("ref: refs/heads/main\n")
            validator = Validador(root)
            validator._validar_arquivos_indesejados()
            self.assertFalse(validator.avisos)
            self.assertFalse(recurso_publico(Path("README.md")))
            self.assertFalse(recurso_publico(Path(".git/HEAD")))
            (root / "dados.tmp").touch()
            validator._validar_arquivos_indesejados()
            self.assertTrue(any("dados.tmp" in aviso for aviso in validator.avisos))

    @unittest.skipUnless((ROOT / ".git").exists(), "Somente no checkout de desenvolvimento")
    def test_runtime_workspace_is_private_and_absent_from_install_source(self):
        result = subprocess.run(["git", "ls-files", "--", "workspace"], cwd=ROOT,
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, "", "Uma atualização não deve distribuir histórico local.")

    def test_shipped_archive_matches_sources_and_runs_after_moving(self):
        expected = {
            "skill-forge/" + p.relative_to(ROOT).as_posix(): p
            for p in ROOT.rglob("*")
            if p.is_file() and not p.is_symlink() and recurso_publico(p.relative_to(ROOT))
        }
        with tempfile.TemporaryDirectory() as temp, zipfile.ZipFile(ROOT / "skill-forge.skill") as archive:
            self.assertEqual(set(archive.namelist()), set(expected))
            for name, path in expected.items():
                self.assertEqual(hashlib.sha256(archive.read(name)).digest(),
                                 hashlib.sha256(path.read_bytes()).digest(), name)
            archive.extractall(temp)
            self.assertTrue(validar_habilidade(Path(temp) / "skill-forge")[0])
