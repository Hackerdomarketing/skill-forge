#!/usr/bin/env python3
"""
Forge Eval — Executa casos de teste de avaliação para uma habilidade

Uso:
    forge_eval.py --skill-path <caminho> --evals <evals.json>

Exemplos:
    forge_eval.py --skill-path ./minha-skill --evals ./evals.json
    forge_eval.py --skill-path ./skill --evals ./evals.json --iteration 2 --workspace ./workspace

Formato do evals.json:
    {
        "skill_name": "nome-da-skill",
        "evals": [
            {
                "id": 1,
                "prompt": "Faça X...",
                "expected_output": "Resultado esperado...",
                "files": [],
                "assertions": []
            }
        ]
    }

Executa cada avaliação em duas configurações:
    - with_skill: com a habilidade ativa
    - without_skill: baseline sem a habilidade
"""

import argparse
import filecmp
import json
import re
from forge_eval_runtime import run_session
import sys
import time
from pathlib import Path
from typing import Optional


class ExecutorDeEval:
    """Executa avaliações comparando desempenho com e sem habilidade."""

    def __init__(self, skill_path: Path, evals_path: Path, workspace: Path, iteration: int,
                 model: Optional[str] = None, baseline_skill=None, timeout=600, grade=False):
        """
        Inicializa o executor de avaliações.

        Args:
            skill_path: Caminho para o diretório da habilidade
            evals_path: Caminho para o arquivo evals.json
            workspace: Diretório base de saída
            iteration: Número da iteração atual
            model: Modelo a passar para claude -p (--model). None = herdar da config.
                   Necessário quando o modelo configurado no settings do usuário não é
                   aceito em modo não-interativo (ex: aliases como 'opus[1m]').
        """
        self.skill_path = skill_path.resolve()
        self.evals_path = evals_path.resolve()
        self.workspace = workspace.resolve()
        self.iteration = iteration
        self.baseline_skill = baseline_skill
        self.timeout = timeout
        self.grade = grade
        self.model = model
        self.dados_evals: dict = {}

    def carregar_evals(self) -> bool:
        """Carrega arquivo de avaliações e valida estrutura básica."""
        if not self.evals_path.exists():
            print(f"❌ Arquivo de evals não encontrado: {self.evals_path}")
            return False

        try:
            self.dados_evals = json.loads(self.evals_path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as e:
            print(f"❌ Erro ao ler JSON: {e}")
            return False

        # Validar campos obrigatórios
        if not isinstance(self.dados_evals,dict) or "evals" not in self.dados_evals or not isinstance(self.dados_evals["evals"], list):
            print("❌ Formato inválido: campo 'evals' deve ser uma lista")
            return False

        if not self.dados_evals["evals"]:
            print("❌ Lista de evals está vazia")
            return False

        ids = set()
        for ev in self.dados_evals["evals"]:
            if not isinstance(ev, dict):
                return False
            ident = str(ev.get("id", "")).removeprefix("eval-")
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,100}", ident) or ident in ids:
                print("Identificador de caso inválido ou duplicado.")
                return False
            from forge_grading import case_rubric
            try:
                ev["rubric"] = case_rubric(ev)
            except ValueError as error:
                print(error)
                return False
            ev["assertions"] = [c["text"] for c in ev["rubric"]["criteria"]]
            for key in ("assertions", "files"):
                entries = ev.get(key, [])
                if not isinstance(entries,list) or not all(isinstance(v,str) and v.strip() for v in entries):
                    return False
            for name in ev.get("files",[]):
                attachment = self.evals_path.parent / name
                if not attachment.is_file() or filecmp.cmp(attachment,self.evals_path,shallow=False):
                    print("Anexo ausente ou cópia dos casos de avaliação.")
                    return False
            if not isinstance(ev.get("prompt"),str) or not ev["prompt"].strip():
                return False
            ids.add(ident)
            ev["id"] = ident
        return True

    def validar_skill(self) -> bool:
        """Verifica se o diretório da habilidade contém SKILL.md."""
        if not self.skill_path.exists():
            print(f"❌ Diretório da habilidade não encontrado: {self.skill_path}")
            return False

        skill_md = self.skill_path / "SKILL.md"
        if not skill_md.exists():
            print(f"❌ SKILL.md não encontrado em: {self.skill_path}")
            return False

        return True

    def _criar_diretorio_saida(self, eval_id: int, config: str) -> Path:
        """Cria diretório de saída para um eval e configuração específicos."""
        diretorio = self.workspace / f"iteration-{self.iteration}" / f"eval-{eval_id}" / config
        diretorio.mkdir(parents=True, exist_ok=True)
        return diretorio

    def _executar_claude(self, prompt: str, usar_skill: bool, arquivos: list[str]) -> dict:
        """
        Executa claude -p com ou sem a habilidade e captura resultado.

        Args:
            prompt: Texto do prompt a enviar
            usar_skill: Se True, inclui a skill no comando
            arquivos: Lista de caminhos de arquivos de contexto

        Returns:
            Dicionário com output, stderr, duration_ms, total_tokens, exit_code
        """
        target = self.skill_path if usar_skill else self.baseline_skill
        try:
            attachments = [self.evals_path.parent / f for f in arquivos]
            return run_session(prompt, skill=target, files=attachments, model=self.model,
                               timeout=self.timeout, force_skill=bool(target), evaluation=True)
        except (RuntimeError, ValueError, OSError) as error:
            return dict(output="", stderr=str(error), duration_ms=0, total_tokens=None, exit_code=1)

    def _salvar_resultado(self, diretorio: Path, resultado: dict, eval_caso: dict):
        """Salva resultado de execução em arquivos no diretório de saída."""
        # Salvar saída completa
        (diretorio / "output.txt").write_text(resultado["output"], encoding="utf-8")

        # Salvar stderr se houver
        if resultado["stderr"]:
            (diretorio / "stderr.txt").write_text(resultado["stderr"], encoding="utf-8")

        # Salvar timing e métricas
        timing = {
            "duration_ms": resultado["duration_ms"],
            "total_tokens": resultado["total_tokens"],
            "exit_code": resultado["exit_code"],
            "eval_id": eval_caso["id"],
            "prompt": eval_caso["prompt"],
            "expected_output": eval_caso.get("expected_output", ""),
            "assertions": eval_caso.get("assertions", []),
            "rubric": eval_caso["rubric"],
            "skill_activated": resultado.get("skill_activated"),
            "skill_name": resultado.get("skill_name"),
            "skill_sha256": resultado.get("skill_sha256"),
            "snapshot_sha256": resultado.get("snapshot_sha256"),
            "usage": resultado.get("usage"),
            "available_skills": resultado.get("available_skills"),
            "available_tools": resultado.get("available_tools"),
        }
        (diretorio / "timing.json").write_text(
            json.dumps(timing, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        if self.grade and resultado["exit_code"] == 0:
            from forge_grading import grade_output
            try:
                grade_output(diretorio, timing, resultado["output"], self.model, self.timeout)
            except (ValueError,RuntimeError,OSError) as error:
                (diretorio/"stderr.txt").write_text(str(error), encoding="utf-8")
                resultado["exit_code"] = 1
                timing["review_error"] = str(error)
                (diretorio/"timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")

    def executar_eval(self, eval_caso: dict) -> dict:
        """
        Executa um caso de avaliação nas duas configurações (com e sem skill).

        Args:
            eval_caso: Dicionário com id, prompt, expected_output, files, assertions

        Returns:
            Dicionário com resultados de with_skill e without_skill
        """
        eval_id = eval_caso["id"]
        prompt = eval_caso["prompt"]
        arquivos = eval_caso.get("files", [])

        print(f"\n  📋 Eval #{eval_id}: {prompt[:60]}...")

        resultados = {}

        # Executar COM a habilidade
        print(f"    ▶ Executando with_skill...")
        dir_with = self._criar_diretorio_saida(eval_id, "with_skill")
        resultado_with = self._executar_claude(prompt, usar_skill=True, arquivos=arquivos)
        self._salvar_resultado(dir_with, resultado_with, eval_caso)
        resultados["with_skill"] = {
            "duration_ms": resultado_with["duration_ms"],
            "total_tokens": resultado_with["total_tokens"],
            "exit_code": resultado_with["exit_code"],
            "output_length": len(resultado_with["output"]),
        }
        status_with = "✅" if resultado_with["exit_code"] == 0 and resultado_with["output"] else "❌"
        print(f"    {status_with} with_skill: {resultado_with['duration_ms']}ms, "
              f"{resultado_with['total_tokens']} tokens (exit={resultado_with['exit_code']})")

        # Executar SEM a habilidade (baseline)
        print(f"    ▶ Executando without_skill...")
        dir_without = self._criar_diretorio_saida(eval_id, "without_skill")
        resultado_without = self._executar_claude(prompt, usar_skill=False, arquivos=arquivos)
        self._salvar_resultado(dir_without, resultado_without, eval_caso)
        resultados["without_skill"] = {
            "duration_ms": resultado_without["duration_ms"],
            "total_tokens": resultado_without["total_tokens"],
            "exit_code": resultado_without["exit_code"],
            "output_length": len(resultado_without["output"]),
        }
        status_without = "✅" if resultado_without["exit_code"] == 0 and resultado_without["output"] else "❌"
        print(f"    {status_without} without_skill: {resultado_without['duration_ms']}ms, "
              f"{resultado_without['total_tokens']} tokens (exit={resultado_without['exit_code']})")

        if not any(r["exit_code"] for r in resultados.values()):
            arms = [resultado_with,resultado_without]
            available = [set(r["available_skills"]) - {r["skill_name"]} for r in arms]
            if available[0] != available[1] or set(arms[0]["available_tools"]) != set(arms[1]["available_tools"]):
                (dir_with.parent/"review-error.txt").write_text("Inventários divergentes entre os braços.",encoding="utf-8")
                resultados["with_skill"]["exit_code"] = 1
        if self.grade and not any(r["exit_code"] for r in resultados.values()):
            from forge_grading import compare_outputs
            try:
                compare_outputs(dir_with.parent, eval_caso, self.model, self.timeout)
            except (ValueError, RuntimeError, OSError) as error:
                (dir_with.parent/"review-error.txt").write_text(str(error),encoding="utf-8")
                resultados["with_skill"]["exit_code"] = 1
        return resultados

    def grade_existing(self):
        """Resume grading completed isolated outputs, preserving responses and valid judgments."""
        from forge_grading import compare_outputs, grade_output, normalize_grade, output_digest, read_json, write_record
        from contextlib import contextmanager
        @contextmanager
        def review_lock(directory):
            import sys
            with (directory/".grading.lock").open("a+") as lock:
                if sys.platform == "win32":
                    import msvcrt
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
                yield

        if not self.carregar_evals():
            return {"erro":"Casos inválidos."}
        directory = self.workspace / f"iteration-{self.iteration}"
        summary = read_json(directory/"eval_summary.json",{})
        if not summary or not summary.get("isolated_evaluation") or Path(summary.get("skill_path") or ".").resolve() != self.skill_path:
            return {"erro":"A revisão requer o resumo de uma rodada isolada da mesma skill."}
        cases = self.dados_evals["evals"]
        if set(summary.get("results",{})) != {c["id"] for c in cases}:
            return {"erro":"Os casos não correspondem à rodada original."}
        try:
            with review_lock(directory):
                for case in cases:
                    case_dir = directory / ("eval-"+case["id"])
                    if (case_dir/"review-error.txt").exists():
                        raise ValueError("A comparação registrou uma falha anterior. Confira review-error.txt.")
                    for arm in ("with_skill","without_skill"):
                        location = case_dir/arm
                        timing = read_json(location/"timing.json",{}) or {}
                        if timing.get("exit_code") != 0 or timing.get("prompt") != case["prompt"]:
                            raise ValueError(f"Execução incompleta ou pedido divergente em {case['id']}/{arm}.")
                        output = (location/"output.txt").read_text(encoding="utf-8")
                        if not output.strip() or not case["assertions"]:
                            raise ValueError("Resposta ou critérios ausentes.")
                        if timing.get("assertions") and timing["assertions"] != case["assertions"]:
                            raise ValueError("Os critérios existentes divergem dos critérios fornecidos.")
                        saved = location/"grading.json"
                        if saved.exists():
                            previous = read_json(saved,{})
                            valid = normalize_grade(previous,case["assertions"],case["rubric"])
                            if not valid or previous.get("output_sha256") != output_digest(output) or previous.get("rubric") != case["rubric"]:
                                raise ValueError(f"Nota anterior incompatível em {saved}.")
                            continue
                        print(f"Avaliando {case['id']}/{arm}",flush=True)
                        grade_output(location, {**case,"expected_output":case.get("expected_output","")},output,self.model,self.timeout)
                    compare_outputs(case_dir,case,self.model,self.timeout)
                result = {"status":"complete","cases":len(cases)}
                write_record(directory/"grading-summary.json",result)
                return result
        except (ValueError,OSError,RuntimeError) as error:
            return {"erro":str(error)}

    def executar_todos(self) -> dict:
        """Executa todas as avaliações e retorna resumo consolidado."""
        if not self.carregar_evals():
            return {"erro": "Falha ao carregar evals"}

        if not self.validar_skill():
            return {"erro": "Habilidade inválida"}

        if self.iteration < 1 or self.timeout < 1:
            return {"erro":"Iteração e tempo limite devem ser positivos"}
        if self.baseline_skill and not (self.baseline_skill / "SKILL.md").is_file():
            return {"erro":"Versão de comparação inválida"}
        try:
            (self.workspace / f"iteration-{self.iteration}").mkdir(parents=True)
        except FileExistsError:
            return {"erro":"Esta rodada já existe. Escolha uma nova --iteration."}

        skill_name = self.dados_evals.get("skill_name", "desconhecida")
        evals = self.dados_evals["evals"]

        print(f"🔥 Forge Eval — Avaliando habilidade: {skill_name}")
        print(f"   📂 Skill: {self.skill_path}")
        print(f"   📄 Evals: {len(evals)} caso(s)")
        print(f"   🔄 Iteração: {self.iteration}")
        print(f"   💾 Workspace: {self.workspace}")

        todos_resultados = {}
        total_with_ms = 0
        total_without_ms = 0

        for eval_caso in evals:
            eval_id = eval_caso["id"]
            resultado = self.executar_eval(eval_caso)
            todos_resultados[str(eval_id)] = resultado
            total_with_ms += resultado["with_skill"]["duration_ms"]
            total_without_ms += resultado["without_skill"]["duration_ms"]

        # Salvar resumo consolidado da iteração
        resumo = {
            "skill_name": skill_name,
            "skill_path": str(self.skill_path),
            "baseline_skill": str(self.baseline_skill) if self.baseline_skill else None,
            "isolated_evaluation": True,
            "iteration": self.iteration,
            "total_evals": len(evals),
            "total_duration_with_ms": total_with_ms,
            "total_duration_without_ms": total_without_ms,
            "results": todos_resultados,
        }

        if any(r["exit_code"] for pair in todos_resultados.values() for r in pair.values()):
            resumo["erro"] = "Execução incompleta. Consulte stderr.txt na pasta do caso."
        dir_iteracao = self.workspace / f"iteration-{self.iteration}"
        dir_iteracao.mkdir(parents=True, exist_ok=True)
        (dir_iteracao / "eval_summary.json").write_text(
            json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        print("Avaliação incompleta" if "erro" in resumo else "Avaliação concluída")
        print(f"   📊 {len(evals)} eval(s) executado(s)")
        print(f"   ⏱️  Tempo total: with_skill={total_with_ms}ms | "
              f"without_skill={total_without_ms}ms")
        print(f"   💾 Resultados em: {dir_iteracao}")

        return resumo


def main():
    """Ponto de entrada principal do script."""
    parser = argparse.ArgumentParser(
        description="Forge Eval — Executa avaliações comparativas de habilidades"
    )
    parser.add_argument(
        "--skill-path",
        required=True,
        help="Caminho para o diretório da habilidade",
    )
    parser.add_argument(
        "--evals",
        required=True,
        help="Caminho para o arquivo evals.json",
    )
    parser.add_argument(
        "--workspace",
        default="./workspace",
        help="Diretório de saída para resultados (padrão: ./workspace)",
    )
    parser.add_argument(
        "--iteration",
        type=int,
        default=1,
        help="Número da iteração (padrão: 1)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Modelo para claude -p (ex: sonnet, opus). Padrão do Claude em modo restrito.",
    )

    parser.add_argument("--baseline-skill", type=Path, help="Versão anterior para comparação")
    parser.add_argument("--timeout", type=int, default=600, help="Limite em segundos por chamada")
    parser.add_argument("--grade", action="store_true", help="Avaliar cada resposta pelos critérios")
    parser.add_argument("--grade-existing", action="store_true", help="Avaliar respostas já salvas nesta rodada isolada")
    args = parser.parse_args()

    executor = ExecutorDeEval(
        skill_path=Path(args.skill_path),
        evals_path=Path(args.evals),
        workspace=Path(args.workspace),
        iteration=args.iteration,
        model=args.model, baseline_skill=args.baseline_skill, timeout=args.timeout, grade=args.grade,
    )

    resultado = executor.grade_existing() if args.grade_existing else executor.executar_todos()

    if "erro" in resultado:
        print(f"\n❌ {resultado['erro']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
