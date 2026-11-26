"""Run a single read-only Claude session and inspect native Skill events."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

import yaml
from forge_common import PUBLIC_DIRECTORIES, PUBLIC_FILES, recurso_publico, split_frontmatter

# Inventário nativo observado com Claude Code 2.1.332 no modo restrito.
# Um novo nome precisa ser conferido antes de ser aceito como parte do controle.
BUILTIN_SKILLS = frozenset("""
deep-research design design-sync dataviz update-config verify debug code-review simplify
batch fewer-permission-prompts doctor claude-approvals loop schedule claude-api
workflow-authoring run run-skill-generator plugin-authoring
""".split())


def snapshot_digest(directory):
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            name = path.relative_to(directory).as_posix().encode()
            digest.update(len(name).to_bytes(8, "big"))
            digest.update(name)
            with path.open("rb") as source:
                content_hash = hashlib.sha256()
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    content_hash.update(chunk)
                digest.update(content_hash.digest())
    return digest.hexdigest()


def install_snapshot(skill, plugin, description=None):
    manual = skill / "SKILL.md"
    if manual.is_symlink():
        raise ValueError("O manual da candidata precisa estar na pasta selecionada.")
    original = manual.read_bytes()
    source = original.decode("utf-8-sig")
    metadata, body = split_frontmatter(source)
    name = metadata.get("name") if isinstance(metadata, dict) else None
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", name):
        raise ValueError("Nome da skill inválido.")
    tick = chr(96)
    if re.search(r"(?<!\S)!" + tick + "|" + tick * 3 + "!", body):
        raise ValueError(
            "Essa skill injeta comandos dinâmicos e exige um teste funcional autorizado."
        )
    if metadata.get("hooks") or metadata.get("context") == "fork":
        raise ValueError("Esta skill requer execução externa ao teste de leitura.")
    if description is not None:
        metadata["description"] = description
        source = "---\n" + yaml.safe_dump(metadata, allow_unicode=True) + "---\n" + body
    target = plugin / "skills" / name
    target.mkdir(parents=True)
    (target / "SKILL.md").write_bytes(original if description is None else source.encode("utf-8"))
    candidates = [skill / name for name in PUBLIC_FILES if name != "SKILL.md"]
    for directory in PUBLIC_DIRECTORIES:
        src = skill / directory
        if src.is_dir() and not src.is_symlink():
            candidates.extend(src.rglob("*"))
    for path in candidates:
        rel = path.relative_to(skill)
        if (
            not recurso_publico(rel)
            or not path.is_file()
            or path.is_symlink()
            or any(p.is_symlink() for p in path.parents if p != skill and skill in p.parents)
        ):
            continue
        destination = target / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
    manifest = plugin / ".claude-plugin" / "plugin.json"
    manifest.parent.mkdir()
    manifest.write_text('{"name":"forge-test","version":"1.0.0"}', encoding="utf-8")
    return "forge-test:" + name


def run_session(
    prompt,
    skill=None,
    files=(),
    model=None,
    timeout=600,
    description=None,
    force_skill=False,
    evaluation=False,
):
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="skill-forge-eval-") as tmp:
        root = Path(tmp)
        work = root / "work"
        work.mkdir()
        cmd = [
            os.environ.get("CLAUDE_BIN", "claude"),
            "-p",
            "--restricted",
            "--setting-sources",
            "",
            "--strict-mcp-config",
            "--mcp-config",
            '{"mcpServers":{}}',
            "--settings",
            json.dumps(
                {
                    "disableAllHooks": True,
                    "permissions": {"deny": ["Read(./plugin/skills/*/evals/**)"]},
                }
            ),
            "--no-session-persistence",
            "--permission-mode",
            "dontAsk",
            "--output-format",
            "stream-json",
            "--verbose",
        ]
        allowed = ["Read", "Skill"] if skill or evaluation else []
        qualified = digest = manual_digest = None
        if skill:
            plugin = work / "plugin"
            qualified = install_snapshot(skill, plugin, description)
            snapshot = plugin / "skills" / qualified.split(":", 1)[1]
            digest = snapshot_digest(snapshot)
            manual_digest = hashlib.sha256((snapshot / "SKILL.md").read_bytes()).hexdigest()
            cmd += ["--plugin-dir", str(plugin)]
            if force_skill:
                prompt = f"Use the Skill tool to invoke {qualified} before completing this request.\n\n{prompt}"
        elif not evaluation:
            cmd.append("--disable-slash-commands")
        cmd += ["--tools", ",".join(allowed), "--allowedTools", ",".join(allowed)]
        if model:
            cmd += ["--model", model]
        for i, src in enumerate(files):
            dest = Path("inputs") / str(i) / src.name
            (work / dest.parent).mkdir(parents=True)
            shutil.copyfile(src, work / dest)
            prompt += f"\nArquivo fornecido: {dest}"
        cmd.append("--")
        cmd.append(prompt)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
        env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1"
        env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1"
        try:
            proc = subprocess.run(
                cmd, cwd=work, env=env, capture_output=True, text=True, timeout=timeout
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise RuntimeError(f"Claude indisponível: {error.__class__.__name__}") from error
        result = None
        inventory = None
        requested = set()
        answer_reads = set()
        activated = False
        for line in proc.stdout.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("subtype") == "init":
                inventory = {
                    k: event.get(k, []) for k in ("tools", "skills", "plugins", "mcp_servers")
                }
            if event.get("type") == "assistant":
                for item in event.get("message", {}).get("content", []):
                    if item.get("name") == "Read":
                        read_path = Path(item.get("input", {}).get("file_path", ""))
                        if read_path.parts[-2:] == ("evals", "evals.json"):
                            answer_reads.add(item.get("id"))
                    if (
                        item.get("name") == "Skill"
                        and qualified
                        and item.get("input", {}).get("skill") == qualified
                    ):
                        if item.get("id"):
                            requested.add(item["id"])
            elif event.get("type") == "user":
                for item in event.get("message", {}).get("content", []):
                    if (
                        isinstance(item, dict)
                        and item.get("type") == "tool_result"
                        and item.get("tool_use_id") in (requested | answer_reads)
                        and not item.get("is_error")
                    ):
                        if item.get("tool_use_id") in answer_reads:
                            raise RuntimeError("A resposta consultou o gabarito e foi excluída.")
                        activated = True
            elif event.get("type") == "result":
                result = event
        if proc.returncode or not result or result.get("is_error") or not result.get("result"):
            message = (result or {}).get("result") or proc.stderr.strip() or "Claude sem resultado"
            raise RuntimeError(str(message)[:2000])
        if inventory is None:
            raise RuntimeError("O Claude não informou o inventário da sessão.")
        for item in inventory["plugins"]:
            if item.get("path") != "builtin" and not (
                qualified
                and item.get("name") == "forge-test"
                and Path(item["path"]).resolve() == plugin.resolve()
            ):
                raise RuntimeError("O Claude carregou um plugin externo ao teste.")
        if inventory["mcp_servers"] or set(inventory["tools"]) - set(allowed):
            raise RuntimeError("O Claude disponibilizou ferramentas externas ao teste.")
        unexpected = set(inventory["skills"]) - BUILTIN_SKILLS - {qualified}
        if unexpected:
            raise RuntimeError(
                "O Claude carregou uma skill externa ao inventário verificado: "
                + ", ".join(sorted(unexpected))
            )
        if qualified and qualified not in inventory["skills"]:
            raise RuntimeError("A skill testada não apareceu no inventário da sessão.")
        if force_skill and not activated:
            raise RuntimeError(f"O Claude não confirmou a ativação de {qualified}")
        usage = result.get("usage") or {}
        keys = (
            "input_tokens",
            "output_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
        )
        total = sum(usage.get(k, 0) for k in keys) if any(k in usage for k in keys) else None
        return dict(
            output=result["result"],
            stderr=proc.stderr,
            exit_code=0,
            duration_ms=int(1000 * (time.monotonic() - start)),
            total_tokens=total,
            skill_activated=activated,
            usage=usage,
            skill_name=qualified,
            available_skills=inventory["skills"],
            available_tools=inventory["tools"],
            skill_sha256=manual_digest,
            snapshot_sha256=digest,
        )
