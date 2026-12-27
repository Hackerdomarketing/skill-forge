import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import forge_deploy as deploy


class SafeDeploy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.registry = self.base / "registry.json"
        self.registry_patch = patch.object(deploy, "REGISTRY_PATH", self.registry)
        self.registry_patch.start()
        self.addCleanup(self.registry_patch.stop)
        self.project = self.base / "project"
        self.project.mkdir()
        self.doc = self.project / "CLAUDE.md"
        self.doc.write_text("hello\n")
        self.agent = self.project / ".claude/agents/builder.md"
        self.agent.parent.mkdir(parents=True)
        self.agent.write_text("---\nname: builder\nskills:\n  - alpha\n---\nBody mentions skill-forge\n")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.project, text=True).strip()

    def init_git(self):
        self.git("init", "-q", "-b", "feature")
        self.git("config", "user.name", "Local Test")
        self.git("config", "user.email", "test@localhost")
        self.git("add", ".")
        self.git("commit", "-qm", "first")

    def test_setup_preserves_variants_and_custom_sections(self):
        settings = self.base / ".claude/CLAUDE.md"
        settings.parent.mkdir()
        initial = "# SKILL FORGE V4\nkeep me\n### SKILL FORGE V4\nkeep this too\n"
        settings.write_text(initial)
        with patch.object(Path, "home", return_value=self.base):
            deploy.setup_global_triggers()
            self.assertTrue(settings.read_text().startswith(initial))
            self.assertFalse(deploy.setup_global_triggers()[0])
            self.assertTrue(any(p.is_file() and p.read_text() == initial for p in self.base.rglob("*") if p != settings))

    def test_setup_preserves_existing_user_heading(self):
        settings = self.base / ".claude/CLAUDE.md"
        settings.parent.mkdir()
        initial = "# SKILL FORGE\nRegras personalizadas\n"
        settings.write_text(initial)
        with patch.object(Path, "home", return_value=self.base):
            self.assertFalse(deploy.setup_global_triggers()[0])
            self.assertEqual(initial, settings.read_text())

    def test_local_deploy_never_commits_and_updates_actual_skills_field(self):
        self.init_git()
        before = self.git("rev-parse", "HEAD")
        deploy.deploy_projeto(self.project)
        self.assertEqual(before, self.git("rev-parse", "HEAD"))
        self.assertIn("  - skill-forge\n", self.agent.read_text())
        self.assertEqual(deploy.deploy_projeto(self.project), 0)

    def test_push_keeps_staged_work_and_omits_remote_secrets(self):
        self.init_git()
        remote = self.base / "bare.git"
        self.git("init","--bare","-q",str(remote))
        self.git("remote","add","origin",str(remote))
        self.git("push","-qu","origin","feature")
        work = self.project / "unrelated"
        work.write_text("private work\n")
        self.git("add", "unrelated")
        deploy.deploy_projeto(self.project, git_push=True)
        self.assertEqual("unrelated", self.git("diff","--cached","--name-only"))
        self.assertNotIn("unrelated", self.git("diff-tree","--no-commit-id","--name-only","-r","HEAD").splitlines())
        self.assertNotIn("git_remote", self.registry.read_text())

    def test_invalid_registry_stops_before_edit(self):
        self.registry.write_text("{")
        with self.assertRaises(ValueError):
            deploy.deploy_projeto(self.project)
        self.assertEqual(self.doc.read_text(),"hello\n")

    def test_protected_branch_dry_run_and_real_both_fail_before_edits(self):
        self.init_git()
        self.git("branch","-M","main")
        for dry in [True, False]:
            with self.assertRaises(RuntimeError):
                deploy.deploy_projeto(self.project,git_push=True,dry_run=dry)
        self.assertEqual(self.doc.read_text(),"hello\n")

    def test_installer_download_failure_preserves_old_skill(self):
        dest = self.base / ".claude/skills/skill-forge"
        dest.mkdir(parents=True)
        original = dest / "old"
        original.write_text("original")
        bindir = self.base / "bin"
        bindir.mkdir()
        for cmd in ["gh", "git"]:
            exe = bindir/cmd
            exe.write_text("#!/bin/sh\nexit 1\n")
            exe.chmod(0o755)
        result = subprocess.run(["bash",str(SCRIPTS/"instalar-skills.sh")],env={**os.environ,"HOME":str(self.base),"PATH":str(bindir)+":"+os.environ["PATH"]},capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertTrue(original.exists())

    def test_remote_main_rejected_before_writes(self):
        self.init_git()
        remote = self.base / "bare.git"
        self.git("init","--bare","-q",str(remote))
        self.git("remote","add","origin",str(remote))
        self.git("push","-qu","origin","feature:main")
        before = self.git("rev-parse","HEAD")
        with self.assertRaises(RuntimeError):
            deploy.deploy_projeto(self.project,git_push=True)
        self.assertEqual(before,self.git("rev-parse","HEAD"))
        self.assertEqual(self.doc.read_text(),"hello\n")

    def test_companion_install_complete_and_idempotent(self):
        fixture = self.base / "src"
        fixture.mkdir()
        for name in ["skill-forge","estudador","CRIADOR-DE-PROJETOS"]:
            source = fixture/name
            source.mkdir()
            (source/"SKILL.md").write_text("documento "+name)
            if name == "skill-forge":
                import shutil
                (source/"scripts").mkdir()
                shutil.copy2(SCRIPTS/"forge_deploy.py",source/"scripts/forge_deploy.py")
                shutil.copy2(SCRIPTS/"forge_platform.py",source/"scripts/forge_platform.py")
        bindir = self.base/"bin"
        bindir.mkdir()
        clone = bindir/"gh"
        clone.write_text('#!/bin/bash\ncp -R "$FIXTURE/${3##*/}" "$4"\n')
        clone.chmod(0o755)
        original = self.base/".claude/skills/criador-de-projetos/SKILL.md"
        original.parent.mkdir(parents=True)
        original.write_text("personalizado")
        settings = self.base/".claude/CLAUDE.md"
        settings.write_text("# ESTUDADOR\nmeu bloco\n## CRIADOR DE PROJETOS\nmeus projetos\n")
        env = {**os.environ,"HOME":str(self.base),"PATH":str(bindir)+":"+os.environ["PATH"],"FIXTURE":str(fixture)}
        result = subprocess.run(["bash",str(SCRIPTS/"instalar-skills.sh")],env=env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(settings.read_text().count("ESTUDADOR"),1)
        self.assertEqual(settings.read_text().count("CRIADOR DE PROJETOS"),1)
        self.assertTrue(any(p.read_text()=="personalizado" for p in (self.base/".claude").rglob("SKILL.md") if "skills" not in p.parts))
        self.assertIn("SKILL FORGE",settings.read_text())
        original_settings = settings.read_bytes()
        (fixture/"skill-forge/scripts/forge_deploy.py").write_text("raise SystemExit(1)")
        result = subprocess.run(["bash",str(SCRIPTS/"instalar-skills.sh")],env=env,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(settings.read_bytes(),original_settings)
        self.assertEqual((self.base/".claude/skills/skill-forge/scripts/forge_deploy.py").read_bytes(),
                         (SCRIPTS/"forge_deploy.py").read_bytes())
        self.assertEqual(original.read_text(),"documento CRIADOR-DE-PROJETOS")


    def test_failed_push_fails_visibly_without_registering(self):
        self.init_git()
        remote = self.base / "bare.git"
        self.git("init", "--bare", "-q", str(remote))
        self.git("remote", "add", "origin", str(remote))
        self.git("push", "-qu", "origin", "feature")
        hook = remote/"hooks/pre-receive"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        with self.assertRaisesRegex(RuntimeError, "Envio pendente"):
            deploy.deploy_projeto(self.project, git_push=True)
        self.assertFalse(self.registry.exists())
        self.assertNotEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "@{upstream}"))
        pending = self.git("rev-parse","HEAD")
        hook.unlink()
        self.assertEqual(0, deploy.deploy_projeto(self.project, git_push=True))
        self.assertEqual(pending,self.git("rev-parse","@{upstream}"))
        self.assertTrue(self.registry.exists())

    def test_all_needs_explicit_confirmation(self):
        from contextlib import redirect_stdout
        from io import StringIO
        self.registry.write_text(json.dumps({"deployed_at":{str(self.project):{}}}))
        for options in [[], ["--dry-run"], ["--confirm-all"]]:
            with patch.object(sys,"argv",["forge_deploy","--all",*options]), redirect_stdout(StringIO()):
                if not options:
                    with self.assertRaisesRegex(ValueError, "confirm-all"):
                        deploy.main()
                else:
                    with self.assertRaises(SystemExit) as result:
                        deploy.main()
                    self.assertEqual(result.exception.code,0)
            self.assertEqual("SKILL FORGE" in self.doc.read_text(), options == ["--confirm-all"])

    def test_remote_errors_do_not_echo_password(self):
        result = subprocess.CompletedProcess([],1,"","authentication failed: FAKE_SECRET")
        with patch.object(subprocess,"run",return_value=result) as runner:
            with self.assertRaises(RuntimeError) as failure:
                deploy.git(self.project, "push")
        self.assertNotIn("FAKE_SECRET",str(failure.exception))
        self.assertGreater(runner.call_args.kwargs["timeout"], 0)

    def test_checkout_with_uncommitted_target_is_untouched(self):
        self.init_git()
        remote = self.base/"bare.git"
        self.git("init","--bare","-q",str(remote))
        self.git("remote","add","origin",str(remote))
        self.git("push","-qu","origin","feature")
        self.doc.write_text("alteração do usuário")
        self.git("add","CLAUDE.md")
        before = self.git("diff","--cached")
        with self.assertRaisesRegex(RuntimeError,"trabalho anterior"):
            deploy.deploy_projeto(self.project,git_push=True)
        self.assertEqual(self.doc.read_text(),"alteração do usuário")
        self.assertEqual(before,self.git("diff","--cached"))

    def test_does_not_claim_unsaved_local_integration_was_published(self):
        self.init_git()
        remote = self.base / "bare.git"
        self.git("init","--bare","-q",str(remote))
        self.git("remote","add","origin",str(remote))
        self.git("push","-qu","origin","feature")
        deploy.deploy_projeto(self.project)
        self.doc.write_text(self.doc.read_text() + "edição particular")
        with self.assertRaisesRegex(RuntimeError, "alterações locais"):
            deploy.deploy_projeto(self.project,git_push=True)

    def test_push_can_publish_previous_local_integration_alone(self):
        self.init_git()
        remote = self.base / "bare.git"
        self.git("init","--bare","-q",str(remote))
        self.git("remote","add","origin",str(remote))
        self.git("push","-qu","origin","feature")
        before = self.git("rev-parse","HEAD")
        deploy.deploy_projeto(self.project)
        deploy.deploy_projeto(self.project, git_push=True)
        self.assertNotEqual(before,self.git("rev-parse","HEAD"))
        self.assertEqual(self.git("rev-parse","HEAD"),self.git("rev-parse","@{upstream}"))

    def test_file_write_failure_restores_preceding_files(self):
        original = self.doc.read_bytes()
        agent_original = self.agent.read_bytes()
        real_write = deploy.gravar
        def fail_agent(path, content):
            if path == self.agent.resolve():
                raise OSError("falha simulada")
            return real_write(path,content)
        with patch.object(deploy,"gravar",side_effect=fail_agent):
            with self.assertRaises(OSError):
                deploy.deploy_projeto(self.project)
        self.assertEqual(self.doc.read_bytes(),original)
        self.assertEqual(self.agent.read_bytes(),agent_original)
        self.assertFalse(self.registry.exists())

    def test_install_preserves_user_workspace_including_modified_registry(self):
        import shutil
        sources = self.base/"repos"
        sources.mkdir()
        for name in ["skill-forge","estudador","CRIADOR-DE-PROJETOS"]:
            source = sources/name
            source.mkdir()
            (source/"SKILL.md").write_text(name)
            if name == "skill-forge":
                (source/"scripts").mkdir()
                shutil.copy2(SCRIPTS/"forge_deploy.py",source/"scripts/forge_deploy.py")
                shutil.copy2(SCRIPTS/"forge_platform.py",source/"scripts/forge_platform.py")
                (source/"workspace").mkdir()
                (source/"workspace/deploy-registry.json").write_text("{}")
                (source/".gitignore").write_text("workspace/*\n!workspace/deploy-registry.json\n")
            for cmd in [["init","-q"],["add","."],["-c","user.name=Teste","-c","user.email=t@test.local","commit","-qm","base"]]:
                subprocess.run(["git",*cmd],cwd=source,check=True,capture_output=True)
        binpath=self.base/"bin"
        binpath.mkdir()
        gh = binpath/"gh"
        gh.write_text('#!/bin/bash\nexec git clone -q "$FIXTURE/${3##*/}" "$4"\n')
        gh.chmod(0o755)
        env = {**os.environ,"HOME":str(self.base),"PATH":str(binpath)+":"+os.environ["PATH"],"FIXTURE":str(sources)}
        install = ["bash",str(SCRIPTS/"instalar-skills.sh")]
        first = subprocess.run(install,env=env,capture_output=True,text=True)
        self.assertEqual(first.returncode,0,first.stderr)
        installed = self.base/".claude/skills/skill-forge"
        work = installed/"workspace"
        (work/"estudo.md").write_text("meu estudo")
        (work/"deploy-registry.json").write_text('{"deployed_at":{"/local":{}}}')
        upstream=sources/"skill-forge"
        (upstream/"change.txt").write_text("correção")
        for cmd in [["add","."],["-c","user.name=Teste","-c","user.email=t@test.local","commit","-qm","nova versão"]]:
            subprocess.run(["git",*cmd],cwd=upstream,check=True,capture_output=True)
        second = subprocess.run(install,env=env,capture_output=True,text=True)
        self.assertEqual(second.returncode,0,second.stderr)
        self.assertEqual((installed/"change.txt").read_text(),"correção")
        self.assertEqual((work/"estudo.md").read_text(),"meu estudo")
        self.assertIn("/local",(work/"deploy-registry.json").read_text())
