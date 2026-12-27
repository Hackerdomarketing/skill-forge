"""Instalação e geração com perfis locais isolados e pastas redirecionadas."""
import os
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))


class Portabilidade(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve() / "Perfil de João"
        self.home.mkdir()
        self.documents = self.home / "Meus Documentos"
        self.env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
                    "XDG_CONFIG_HOME": str(self.home / ".config"), "PYTHONUTF8": "1"}

    def run_python(self, script, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", str(script), *map(str, args)],
                                cwd=self.home, env=self.env, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_native_probe_is_read_only(self):
        from forge_platform import detectar_sistema, pasta_documentos
        system = detectar_sistema()
        self.assertEqual(system, {"Darwin": "macOS", "Windows": "Windows", "Linux": "Linux"}[platform.system()])
        self.assertTrue(pasta_documentos(system).is_absolute())
        before = list(self.home.iterdir())
        output = self.run_python(SCRIPTS/"instalar_skills.py", "--dry-run", "--documents", self.documents)
        self.assertIn(system, output)
        self.assertIn(str(self.documents/"CRIADOR-DE-PROJETOS"), output)
        self.assertNotIn("VSCODE", output)
        self.assertEqual(before, list(self.home.iterdir()))

    def test_unknown_system_stops_before_any_installation(self):
        import instalar_skills
        with patch("platform.system", return_value=""), patch("pathlib.Path.home", return_value=self.home), \
                patch("subprocess.run") as run, self.assertRaisesRegex(RuntimeError, "sistema|Sistema"):
            instalar_skills.instalar()
        run.assert_not_called()
        self.assertEqual(list(self.home.iterdir()), [])

    def test_mac_localized_and_windows_redirection(self):
        import forge_platform as ports
        with patch("pathlib.Path.home", return_value=self.home):
            self.assertEqual(ports.pasta_documentos("macOS"), self.home/"Documents")
            (self.home/"Documentos").mkdir()
            with patch.dict(os.environ, self.env):
                self.assertEqual(ports.pasta_documentos("Linux"), self.home/"Documentos")
            redirected = self.home/"OneDrive pessoal"/"Documentos"
            with patch.object(ports, "_documentos_windows", return_value=redirected):
                self.assertEqual(ports.pasta_documentos("Windows"), redirected)
                self.assertFalse(redirected.exists())

    def test_linux_xdg_and_disabled_documents(self):
        from forge_platform import pasta_documentos
        config = self.home/"Configuração"
        config.mkdir()
        data = config/"user-dirs.dirs"
        with patch("pathlib.Path.home", return_value=self.home), patch.dict(os.environ, XDG_CONFIG_HOME=str(config)):
            for text in ('$HOME/Meus Documentos', self.documents.as_posix()):
                data.write_text(f'XDG_DOCUMENTS_DIR="{text}"\n', encoding="utf-8")
                self.assertEqual(pasta_documentos("Linux"), self.documents)
            data.write_text('XDG_DOCUMENTS_DIR="$HOME/"\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                pasta_documentos("Linux")
            self.assertEqual(pasta_documentos("Linux", self.documents), self.documents)
            data.write_text('XDG_DOCUMENTS_DIR="$(echo unsafe)"\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                pasta_documentos("Linux")
            self.assertFalse(self.documents.exists())

    def test_default_and_overrides(self):
        import forge_init
        with patch("pathlib.Path.home", return_value=self.home), patch("platform.system", return_value="Darwin"):
            self.assertEqual(forge_init.get_default_skills_path(), self.home/"Documents"/"Skill Forge"/"rascunhos")
        init = SCRIPTS/"forge_init.py"
        self.run_python(init, "minha", "--path", self.documents)
        self.run_python(init, "no-projeto", "--local")
        self.assertTrue((self.home/".claude/skills/no-projeto/SKILL.md").is_file())
        draft = self.documents/"minha"
        self.assertIn("sistema operacional", (draft/"SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(list((draft/"scripts").iterdir()), [])

    def test_keep_existing_project(self):
        legacy = self.documents/"VSCODE"/"CRIADOR-DE-PROJETOS"
        legacy.mkdir(parents=True)
        output = self.run_python(SCRIPTS/"instalar_skills.py", "--dry-run", "--documents", self.documents)
        self.assertIn(str(legacy), output)
        self.assertFalse((self.documents/"CRIADOR-DE-PROJETOS").exists())

    def test_generated_installers_survive_move(self):
        self.run_python(SCRIPTS/"forge_init.py", "relatorios", "--path", self.documents, "--with-installer")
        self.run_python(SCRIPTS/"forge_pipeline.py", "--topic", "outro", "--workspace", self.home/"fluxo",
                        "--path", "fast", "--with-installer")
        for draft in (self.documents/"relatorios", self.home/"fluxo/stage-c-forge/outro"):
            with self.subTest(draft=draft):
                moved = draft.rename(self.home / draft.name)
                self.assertIn("scripts/instalar.py", (moved/"SKILL.md").read_text(encoding="utf-8"))
                installer = moved/"scripts/instalar.py"
                parent = self.home/"Saídas dos clientes"
                output = self.run_python(installer, "--dry-run", "--documents", parent)
                self.assertIn(str(parent/draft.name), output)
                self.assertIn("incompleto", self.run_python(installer, "--documents", parent, ok=False))
                self.assertFalse(parent.exists())

    def test_install_and_repeat_with_local_sources(self):
        import instalar_skills
        import shutil

        def local_source(args):
            dest = Path(args[-1])
            dest.mkdir()
            (dest/"SKILL.md").write_text(dest.name, encoding="utf-8")
            if dest.name == "skill-forge":
                (dest/"scripts").mkdir()
                for module in ("forge_deploy.py", "forge_platform.py"):
                    shutil.copyfile(SCRIPTS/module, dest/"scripts"/module)

        with patch.dict(os.environ, self.env), patch.object(instalar_skills, "comando", side_effect=local_source):
            self.assertEqual(Path.home(), self.home)
            settings = self.home / ".claude/CLAUDE.md"
            settings.parent.mkdir()
            settings.write_bytes("Preferências\r\n".encode())
            for _ in range(2):
                instalar_skills.instalar(documentos=self.documents)
                self.assertTrue((self.documents/"CRIADOR-DE-PROJETOS/SKILL.md").is_file())
                self.assertTrue((self.home/".claude/skills/skill-forge/SKILL.md").is_file())
                self.assertTrue(settings.read_bytes().startswith("Preferências\r\n".encode()))
                self.assertEqual(settings.read_text(encoding="utf-8").count("### SKILL FORGE"), 1)
            self.assertFalse((self.documents/"VSCODE").exists())

    def test_check_hooks_and_incomplete_package(self):
        from forge_init import criar_habilidade
        from forge_validate import validar_habilidade
        from forge_package import empacotar_habilidade
        import zipfile

        skill = criar_habilidade("exemplo", self.home, author="Equipe", with_installer=True)
        manual = skill / "SKILL.md"
        header = ("---\nname: exemplo\ndescription: Usar quando o usuário solicitar um relatório de exemplo.\n"
                  "metadata:\n  author: Equipe\n  created: '2026-11-26'\n---\n# Exemplo\n")
        body = "Detecte o sistema operacional antes de instalar.\n"
        manual.write_text(header + body, encoding="utf-8")
        self.assertFalse(validar_habilidade(skill)[0])
        self.assertIsNone(empacotar_habilidade(skill, self.home))
        installer = skill/"scripts/instalar.py"
        code = installer.read_text(encoding="utf-8").replace(
            'raise RuntimeError("Instalador incompleto. Defina e teste os componentes antes de distribuir.")',
            'destino.mkdir(parents=True, exist_ok=True)')
        installer.write_text(code, encoding="utf-8")
        archive = empacotar_habilidade(skill, self.home)
        self.assertIsNotNone(archive)
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(self.home/"extraída")
        moved = self.home/"extraída/exemplo/scripts/instalar.py"
        for _ in range(2):
            self.run_python(moved, "--documents", self.documents)
        self.assertTrue((self.documents/"exemplo").is_dir())
        installer.write_text(code.replace("    sistema = detectar_sistema()",
                                           "    print('antes')\n    sistema = detectar_sistema()"), encoding="utf-8")
        self.assertFalse(validar_habilidade(skill)[0])
        installer.write_text(code, encoding="utf-8")
        (skill/"scripts/forge_platform.py").unlink()
        self.assertFalse(validar_habilidade(skill)[0])
        installer.unlink()
        manual.write_text(header.replace("metadata:", "hooks: {Stop: []}\nmetadata:") + "Só um exemplo.", encoding="utf-8")
        self.assertFalse(validar_habilidade(skill)[0])

    def test_reject_unsupported_system_before_hooks(self):
        import forge_deploy
        with patch.dict(os.environ, self.env), patch("platform.system", return_value="desconhecido"):
            with self.assertRaises(RuntimeError):
                forge_deploy.setup_global_triggers()
            self.assertFalse((self.home/".claude").exists())

    def test_inventory_explains_the_right_interpreter_and_preview(self):
        from forge_init import criar_habilidade
        from forge_inventory import escanear_pasta, render_tabela_scripts
        skill = criar_habilidade("nova", self.home, author="Equipe", with_installer=True)
        table = render_tabela_scripts(escanear_pasta(skill/"scripts", "python3 {path}"))
        self.assertIn("scripts/instalar.py --dry-run", table)
        self.assertIn("py -3", table)
        self.assertNotIn("python3 scripts/forge_platform.py", table)
        self.assertNotIn("EXECUTAR via Bash", table)
