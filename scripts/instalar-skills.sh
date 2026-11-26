#!/bin/bash
# Instala os três repositórios oficiais após conferir todos os downloads.
set -eu
command -v python3 >/dev/null || { echo "Instale Python 3 para continuar." >&2; exit 1; }
command -v git >/dev/null || { echo "Instale o Git para continuar." >&2; exit 1; }
exec python3 - <<'PY'
import contextlib
import filecmp
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile


def comando(args, *, cwd=None):
    try:
        result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, timeout=180,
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


def instalar():
    base = Path.home() / ".claude"
    skills = base / "skills"
    project = Path.home() / "Documents/VSCODE/CRIADOR-DE-PROJETOS"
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
        updates = []
        for repo, dest in (("skill-forge",skills/"skill-forge"), ("estudador",skills/"estudador"), ("CRIADOR-DE-PROJETOS",project)):
            source = stage / repo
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
        source_doc = stage / "CRIADOR-DE-PROJETOS/SKILL.md"
        local_doc = skills / "criador-de-projetos/SKILL.md"
        if local_doc.is_symlink() or local_doc.parent.is_symlink():
            raise ValueError(f"Manual instalado aponta para outro caminho: {local_doc}")
        doc_copy = stage / "manual-criador.md"
        if not local_doc.exists() or local_doc.read_bytes() != source_doc.read_bytes():
            shutil.copy2(source_doc, doc_copy)
            updates.append((doc_copy,local_doc))
        if not (stage / "skill-forge/scripts/forge_deploy.py").is_file():
            raise ValueError("Download da Forge sem configurador de instruções.")
        backup_dir = Path(tempfile.mkdtemp(dir=backups, prefix="versao-"))
        applied = []
        try:
            for i, (source, dest) in enumerate(updates):
                dest.parent.mkdir(parents=True, exist_ok=True)
                saved = backup_dir / str(i) / dest.name
                saved.parent.mkdir()
                if dest.exists():
                    dest.rename(saved)
                applied.append((dest, saved))
                source.rename(dest)
            setup = subprocess.run([sys.executable,str(skills/"skill-forge/scripts/forge_deploy.py"),
                                    "--setup","--companions"], timeout=60)
            if setup.returncode:
                raise RuntimeError("Falha ao configurar as instruções.")
        except BaseException:
            for i, (dest, saved) in enumerate(reversed(applied)):
                if dest.exists():
                    dest.rename(stage / f"revertido-{i}")
                if saved.exists():
                    saved.rename(dest)
            raise
        if any(p.is_file() for p in backup_dir.rglob("*")):
            print(f"Versões anteriores preservadas em {backup_dir}")
        else:
            shutil.rmtree(backup_dir)
        print("Instalação concluída.")


def interromper(signum, frame):
    raise KeyboardInterrupt


signal.signal(signal.SIGTERM, interromper)
try:
    import yaml
except ImportError:
    print("Aviso: PyYAML está ausente neste Python. Para validar e empacotar skills, execute:", file=sys.stderr)
    print('python3 -m venv "$HOME/.claude/forge-python"', file=sys.stderr)
    print('"$HOME/.claude/forge-python/bin/python" -m pip install -r "$HOME/.claude/skills/skill-forge/requirements.txt"', file=sys.stderr)
    print('Depois use "$HOME/.claude/forge-python/bin/python" no lugar de python3 nos comandos da Forge.', file=sys.stderr)
try:
    instalar()
except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
    sys.exit(f"Instalação interrompida: {exc}")
PY
