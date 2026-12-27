#!/usr/bin/env python3
"""Instale Forge, Estudador e Criador de Projetos. Use --dry-run para conferir os destinos."""
import argparse
import contextlib
import filecmp
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True  # A simulação não deve criar __pycache__.

from forge_platform import detectar_sistema, pasta_documentos


def comando(args, *, cwd=None):
    try:
        result = subprocess.run(args, cwd=cwd, text=True, errors="replace", capture_output=True, timeout=180,
                                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{args[0]} excedeu o limite de 180 segundos.") from None
    if result.returncode:
        # Evitar expor URLs com senhas nos erros de autenticação.
        raise RuntimeError(f"Falha ao executar {args[0]} (código {result.returncode}).")
    return result.stdout.strip()


def conservar_workspace(origem, destino):
    """Combina arquivos locais com o novo workspace sem seguir vínculos."""
    for path in [origem, destino]:
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f"Workspace inesperado: {path}")
    if not origem.exists():
        return
    destino.mkdir(exist_ok=True)
    for item in origem.iterdir():
        novo = destino / item.name
        if item.is_symlink() or novo.is_symlink():
            if item.is_symlink() and not novo.exists() and not novo.is_symlink():
                novo.symlink_to(os.readlink(item))
            elif not (item.is_symlink() and novo.is_symlink() and os.readlink(item) == os.readlink(novo)):
                raise ValueError(f"Conflito entre vínculos no workspace: {item.name}")
        elif item.is_dir():
            conservar_workspace(item, novo)
        elif not item.is_file():
            raise ValueError(f"Arquivo especial no workspace: {item.name}")
        elif not novo.exists() or item.name == "deploy-registry.json":
            if novo.exists() and not novo.is_file():
                raise ValueError(f"Conflito no workspace: {item.name}")
            shutil.copy2(item,novo)
        elif not novo.is_file() or not filecmp.cmp(item,novo,shallow=False):
            raise ValueError(f"Arquivo local diverge do download: {item}. Instalação anterior preservada.")


def instalar(simular=False, documentos=None):
    sistema = detectar_sistema()
    if sys.version_info < (3, 10):
        raise RuntimeError("Use Python 3.10 ou superior.")
    base = Path.home() / ".claude"
    skills = base / "skills"
    docs = pasta_documentos(sistema, documentos)
    project = docs / "CRIADOR-DE-PROJETOS"
    anterior = docs / "VSCODE" / project.name
    if not project.exists() and anterior.is_dir():
        project = anterior
    print(f"Sistema: {sistema}\nSkills: {skills}\nProjeto: {project}\nInstruções: {base / 'CLAUDE.md'}")
    if simular:
        return
    if not shutil.which("git"):
        raise RuntimeError(f"Instale o Git para {sistema} e tente novamente.")
    try:
        import yaml
    except ImportError:
        python = "py -3" if sistema == "Windows" else "python3"
        exe = "Scripts/python.exe" if sistema == "Windows" else "bin/python"
        prefix = "& " if sistema == "Windows" else ""
        print("Para validar e empacotar, prepare o PyYAML após instalar:", file=sys.stderr)
        print(f'{python} -m venv "$HOME/.claude/forge-python"', file=sys.stderr)
        print(f'{prefix}"$HOME/.claude/forge-python/{exe}" -m pip install -r '
              '"$HOME/.claude/skills/skill-forge/requirements.txt"', file=sys.stderr)
    skills.mkdir(parents=True, exist_ok=True)
    backups = base / "backups/instalacao-skills"
    backups.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = base / ".instalacao-skills.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise RuntimeError(f"Instalação em andamento. Após uma interrupção, confira {lock}") from None
    with contextlib.ExitStack() as cleanup:
        cleanup.callback(lock.rmdir)
        stage = Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=base, prefix="instalacao-")))
        # Documentos pode estar em outra unidade. Renomeie sempre no mesmo volume,
        # inclusive ao restaurar uma instalação interrompida.
        project.parent.mkdir(parents=True, exist_ok=True)
        project_stage = stage
        if project.parent.stat().st_dev != stage.stat().st_dev:
            project_stage = Path(cleanup.enter_context(
                tempfile.TemporaryDirectory(dir=project.parent, prefix=".instalacao-")))
        updates = []
        for repo, dest in (("skill-forge",skills/"skill-forge"), ("estudador",skills/"estudador"), ("CRIADOR-DE-PROJETOS",project)):
            source = (project_stage if dest == project else stage) / repo
            print(f"Preparando {repo}...", flush=True)
            cmd = (["gh","repo","clone",f"Hackerdomarketing/{repo}",str(source)] if shutil.which("gh")
                   else ["git","clone",f"https://github.com/Hackerdomarketing/{repo}.git",str(source)])
            comando(cmd)
            manual = source / "SKILL.md"
            if manual.is_symlink() or not manual.is_file() or not manual.stat().st_size:
                raise ValueError(f"Download de {repo} sem manual utilizável.")
            if dest.is_symlink():
                raise ValueError(f"A pasta instalada é um vínculo simbólico: {dest}")
            if (dest/".git").exists():
                old = comando(["git","rev-parse","HEAD"], cwd=dest)
                new = comando(["git","rev-parse","HEAD"], cwd=source)
                if old == new:
                    continue
                paths = ["--", ".", ":(exclude)workspace", ":(exclude)workspace/**"] if repo == "skill-forge" else []
                dirty = comando(["git","status","--porcelain",*paths], cwd=dest)
                if dirty:
                    raise ValueError(f"Há trabalho local em {dest}. Instalação anterior preservada.")
                # Barrar substituição de versões com commits locais exclusivos.
                comando(["git","merge-base","--is-ancestor",old,new], cwd=source)
            if repo == "skill-forge":
                conservar_workspace(dest/"workspace", source/"workspace")
            updates.append((source, dest))
        source_doc = project_stage / "CRIADOR-DE-PROJETOS/SKILL.md"
        local_doc = skills / "criador-de-projetos/SKILL.md"
        if local_doc.is_symlink() or local_doc.parent.is_symlink():
            raise ValueError(f"Manual instalado aponta para outro caminho: {local_doc}")
        doc_copy = stage / "manual-criador.md"
        if not local_doc.exists() or local_doc.read_bytes() != source_doc.read_bytes():
            shutil.copy2(source_doc, doc_copy)
            updates.append((doc_copy,local_doc))
        for nome in ("forge_deploy.py", "forge_platform.py"):
            if not (stage / "skill-forge/scripts" / nome).is_file():
                raise ValueError(f"Download da Forge sem {nome}.")
        backup_dir = Path(tempfile.mkdtemp(dir=backups, prefix="versao-"))
        applied = []
        backup_dirs = [backup_dir]
        try:
            for i, (source, dest) in enumerate(updates):
                dest.parent.mkdir(parents=True, exist_ok=True)
                if source.parent != stage and dest.exists():
                    other_backup = Path(tempfile.mkdtemp(dir=dest.parent, prefix=".backup-criador-"))
                    backup_dirs.append(other_backup)
                    saved = other_backup / dest.name
                else:
                    saved = backup_dir / str(i) / dest.name
                    saved.parent.mkdir()
                if dest.exists():
                    dest.rename(saved)
                applied.append((source, dest, saved))
                source.rename(dest)
            setup = subprocess.run([sys.executable, "-B", "-X", "utf8", str(skills/"skill-forge/scripts/forge_deploy.py"),
                                    "--setup", "--companions"], timeout=60)
            if setup.returncode:
                raise RuntimeError("Falha ao configurar as instruções.")
        except BaseException:
            for source, dest, saved in reversed(applied):
                if dest.exists():
                    dest.rename(source)
                if saved.exists():
                    saved.rename(dest)
            raise
        for directory in backup_dirs:
            if any(p.is_file() for p in directory.rglob("*")):
                print(f"Versões anteriores preservadas em {directory}")
            else:
                shutil.rmtree(directory)
        print("Instalação concluída.")


def interromper(signum, frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Mostrar os destinos sem baixar nem gravar")
    parser.add_argument("--documents", type=Path, help="Pasta de documentos escolhida pelo usuário")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, interromper)
    try:
        instalar(args.dry_run, args.documents)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
        parser.exit(1, f"Instalação interrompida: {exc}\n")


if __name__ == "__main__":
    main()
