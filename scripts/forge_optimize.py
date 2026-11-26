#!/usr/bin/env python3
"""
Forge Optimize — Otimiza descrição de habilidade para melhor ativação

Uso:
    forge_optimize.py --skill-path <caminho>

Exemplos:
    forge_optimize.py --skill-path ./minha-skill
    forge_optimize.py --skill-path ./skill --iterations 10 --queries 30

Fluxo:
    1. Gera queries de avaliação de trigger (positivas e negativas)
    2. Divide em treino (60%) e teste (40%) estratificado
    3. Para cada iteração:
       a. Testa descrição atual contra conjunto de treino
       b. Identifica falhas e chama claude para melhorar descrição
       c. Valida contra conjunto de teste
       d. Mantém melhor descrição pelo score de teste (evita overfitting)
    4. Gera relatório de otimização com resultados por iteração
"""

import argparse
import json
import random
import re
import sys
from forge_common import split_frontmatter
from forge_eval_runtime import run_session
from pathlib import Path
from typing import Optional


# Limite máximo de caracteres para a descrição
MAX_DESCRICAO_CHARS = 1024


class OtimizadorDeDescricao:
    """Otimiza descrição de habilidade via avaliação iterativa de trigger."""

    def __init__(self, skill_path: Path, iterations: int = 5, num_queries: int = 20, queries_file=None, model=None):
        """
        Inicializa o otimizador.

        Args:
            skill_path: Caminho para o diretório da habilidade
            iterations: Número de iterações de otimização
            num_queries: Número total de queries de avaliação a gerar
        """
        self.skill_path = skill_path.resolve()
        self.queries_file = queries_file or self.skill_path / "trigger_evals.json"
        self.model = model
        self.iterations = iterations
        self.num_queries = num_queries
        self.skill_name = ""
        self.descricao_atual = ""
        self.skill_md_content = ""
        self.queries: list[dict] = []
        self.train_set: list[dict] = []
        self.test_set: list[dict] = []

    def _extrair_frontmatter(self) -> bool:
        """Extrai nome e descrição do frontmatter do SKILL.md."""
        skill_md = self.skill_path / "SKILL.md"
        if not skill_md.exists():
            print(f"❌ SKILL.md não encontrado em: {self.skill_path}")
            return False

        self.skill_md_content = skill_md.read_text(encoding="utf-8")

        try:
            frontmatter, _ = split_frontmatter(self.skill_md_content)
        except ValueError as error:
            print(error)
            return False
        self.skill_name = frontmatter.get("name", self.skill_path.name)
        self.descricao_atual = frontmatter.get("description", "")

        if not self.descricao_atual:
            print("❌ Descrição vazia no frontmatter")
            return False

        return True

    def _chamar_claude(self, prompt: str, timeout: int = 120) -> str:
        """
        Chama claude -p com um prompt e retorna a saída.

        Args:
            prompt: Texto do prompt
            timeout: Timeout em segundos

        Returns:
            Saída do claude como string
        """
        return run_session(prompt, timeout=timeout, model=self.model)["output"]

    def gerar_queries(self) -> bool:
        """
        Gera queries de avaliação de trigger usando claude.

        Cria queries positivas (should_trigger=True) e negativas
        (should_trigger=False, near-miss) baseadas na descrição atual.
        """
        # Calcular proporção: 60% positivas, 40% negativas
        num_positivas = int(self.num_queries * 0.6)
        num_negativas = self.num_queries - num_positivas

        print(f"   ▶ Gerando {num_positivas} queries positivas e {num_negativas} negativas...")

        prompt = f"""Gere exatamente {self.num_queries} queries de avaliação para testar se uma skill é ativada corretamente.

Skill: {self.skill_name}
Descrição atual: {self.descricao_atual}

Gere {num_positivas} queries que DEVEM ativar a skill (should_trigger: true).
Gere {num_negativas} queries que NÃO devem ativar a skill (should_trigger: false) — use "near-miss" queries que são similares mas fora do escopo.

Responda APENAS com JSON válido no formato:
[
  {{"id": 1, "query": "texto da query", "should_trigger": true, "reason": "motivo curto"}},
  ...
]

IMPORTANTE: Retorne SOMENTE o JSON, sem texto adicional, sem markdown."""

        if self.queries_file.exists():
            saida = self.queries_file.read_text(encoding="utf-8-sig")
        else:
            saida = self._chamar_claude(prompt, timeout=180)

        try:
            self.queries = json.loads(saida)
        except ValueError:
            return False
        if isinstance(self.queries,dict):
            self.queries = self.queries.get("queries")
        if not isinstance(self.queries,list):
            return False
        for q in self.queries:
            if isinstance(q,dict) and "query" not in q:
                q["query"] = q.get("prompt")
            if not isinstance(q,dict) or type(q.get("should_trigger")) is not bool or not isinstance(q.get("query"),str) or not q["query"].strip():
                return False
        if len(set(q["query"].strip().casefold() for q in self.queries)) != len(self.queries):
            return False
        return all(sum(q["should_trigger"] == category for q in self.queries) >= 2 for category in (True,False))

    def dividir_treino_teste(self):
        """
        Divide queries em treino (60%) e teste (40%) com estratificação.

        Mantém proporção de should_trigger em ambos os conjuntos.
        """
        positivas = [q for q in self.queries if q.get("should_trigger", False)]
        negativas = [q for q in self.queries if not q.get("should_trigger", False)]

        random.shuffle(positivas)
        random.shuffle(negativas)

        # 60% treino, 40% teste
        split_pos = max(1, int(len(positivas) * 0.6))
        split_neg = max(1, int(len(negativas) * 0.6))

        self.train_set = positivas[:split_pos] + negativas[:split_neg]
        self.test_set = positivas[split_pos:] + negativas[split_neg:]

        random.shuffle(self.train_set)
        random.shuffle(self.test_set)

        print(f"   📊 Treino: {len(self.train_set)} queries "
              f"({sum(1 for q in self.train_set if q['should_trigger'])} pos, "
              f"{sum(1 for q in self.train_set if not q['should_trigger'])} neg)")
        print(f"   📊 Teste: {len(self.test_set)} queries "
              f"({sum(1 for q in self.test_set if q['should_trigger'])} pos, "
              f"{sum(1 for q in self.test_set if not q['should_trigger'])} neg)")

    def _avaliar_descricao(self, descricao: str, conjunto: list[dict]) -> dict:
        """
        Avalia uma descrição contra um conjunto de queries.

        Pergunta ao claude se cada query deveria ativar uma skill
        com a descrição dada, e compara com o resultado esperado.

        Returns:
            Dicionário com score, acertos, falhas e detalhes
        """
        acertos = 0
        falhas = []
        detalhes = []

        for query in conjunto:
            result = run_session(query["query"], skill=self.skill_path, description=descricao, model=self.model)
            respondeu_sim = result["skill_activated"]
            esperado = query["should_trigger"]
            correto = respondeu_sim == esperado

            if correto:
                acertos += 1
            else:
                falhas.append({
                    "query": query["query"],
                    "expected": esperado,
                    "got": respondeu_sim,
                    "reason": query.get("reason", ""),
                })

            detalhes.append({
                "query_id": query.get("id", 0),
                "query": query["query"],
                "should_trigger": esperado,
                "triggered": respondeu_sim,
                "correct": correto,
            })

        score = acertos / len(conjunto) if conjunto else 0.0
        return {
            "score": round(score, 4),
            "acertos": acertos,
            "total": len(conjunto),
            "falhas": falhas,
            "detalhes": detalhes,
        }

    def _melhorar_descricao(self, descricao_atual: str, falhas: list[dict]) -> str:
        """
        Chama claude para melhorar a descrição baseado nas falhas encontradas.

        Envia as falhas do treino e pede uma descrição melhorada
        que corrija os problemas mantendo o limite de caracteres.
        """
        falhas_texto = "\n".join(
            f"- Query: \"{f['query']}\" | Esperado: {'ativar' if f['expected'] else 'não ativar'} "
            f"| Resultado: {'ativou' if f['got'] else 'não ativou'}"
            for f in falhas[:10]  # Limitar para não exceder contexto
        )

        prompt = f"""Melhore a descrição desta skill para corrigir os erros de ativação.

Skill: {self.skill_name}

Descrição atual ({len(descricao_atual)} caracteres):
"{descricao_atual}"

Falhas encontradas:
{falhas_texto}

Regras:
1. Máximo {MAX_DESCRICAO_CHARS} caracteres
2. Deve explicar O QUE a skill faz e QUANDO usar
3. Inclua cenários específicos de ativação
4. Inclua cenários que NÃO devem ativar (para evitar falsos positivos)
5. Use linguagem clara e direta

Responda APENAS com a nova descrição, sem aspas, sem explicação adicional."""

        nova_descricao = self._chamar_claude(prompt, timeout=120)

        # Limpar e validar
        nova_descricao = nova_descricao.strip().strip('"').strip("'")

        # Truncar se exceder limite
        if len(nova_descricao) > MAX_DESCRICAO_CHARS:
            nova_descricao = nova_descricao[:MAX_DESCRICAO_CHARS - 3] + "..."

        # Fallback se resultado inválido
        if nova_descricao.casefold().startswith(("error","erro","not logged in")):
            raise ValueError("Resposta de erro recebida ao otimizar a descrição.")
        if len(nova_descricao) < 20:
            return descricao_atual

        return nova_descricao

    def executar(self) -> dict:
        """
        Executa o fluxo completo de otimização.

        Gera queries, divide em treino/teste, e itera melhorando
        a descrição com base nos erros do treino, validando no teste.
        """
        if self.iterations < 0 or self.num_queries < 4:
            return {"erro":"Use pelo menos quatro consultas e um número de iterações não negativo."}
        if not self._extrair_frontmatter():
            return {"erro": "Falha ao ler SKILL.md"}

        print(f"🔧 Forge Optimize — Otimizando habilidade: {self.skill_name}")
        print(f"   📂 Skill: {self.skill_path}")
        print(f"   📝 Descrição atual ({len(self.descricao_atual)} chars)")
        print(f"   🔄 Iterações: {self.iterations}")
        print(f"   📋 Queries: {self.num_queries}")

        # Gerar e dividir queries
        print(f"\n📋 Gerando queries de avaliação...")
        if not self.gerar_queries():
            return {"erro": "Falha ao gerar queries"}

        # Salvar queries geradas
        trigger_evals_path = self.queries_file
        if not trigger_evals_path.exists():
            trigger_evals_path.write_text(json.dumps(self.queries,indent=2,ensure_ascii=False),encoding="utf-8")
        print(f"   Casos usados: {trigger_evals_path}")

        # Dividir treino/teste
        print(f"\n📊 Dividindo em treino/teste...")
        self.dividir_treino_teste()

        # Iterar otimização
        melhor_descricao = self.descricao_atual
        original = self.descricao_atual
        original_train = self._avaliar_descricao(original, self.train_set)
        melhor_treino = original_train
        resultados_iteracoes = []
        for i in range(1,self.iterations + 1):
            if not melhor_treino["falhas"]:
                break
            candidate = self._melhorar_descricao(melhor_descricao,melhor_treino["falhas"])
            if candidate == melhor_descricao:
                break
            training = self._avaliar_descricao(candidate,self.train_set)
            resultados_iteracoes.append(dict(iteration=i,description=candidate,train_score=training["score"]))
            if training["score"] > melhor_treino["score"]:
                melhor_descricao, melhor_treino = candidate,training
        baseline = self._avaliar_descricao(original,self.test_set)
        challenger = self._avaliar_descricao(melhor_descricao,self.test_set) if melhor_descricao != original else baseline
        if challenger["score"] <= baseline["score"]:
            melhor_descricao = original
        melhor_score_teste = max(challenger["score"],baseline["score"])
        relatorio = dict(skill_name=self.skill_name,original_description=original,best_description=melhor_descricao,
                         original_test_score=baseline["score"],best_test_score=melhor_score_teste,
                         holdout_original=baseline,holdout_candidate=challenger,iterations=resultados_iteracoes,
                         total_queries=len(self.queries),train_size=len(self.train_set),test_size=len(self.test_set))

        # Salvar relatório
        relatorio_path = self.skill_path / "optimization_report.json"
        relatorio_path.write_text(
            json.dumps(relatorio, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # Exibir resumo final
        print(f"\n🏁 Otimização concluída!")
        print(f"   📊 Melhor score de teste: {melhor_score_teste:.2%}")
        print(f"   📝 Melhor descrição ({len(melhor_descricao)} chars):")
        print(f"   \"{melhor_descricao[:100]}{'...' if len(melhor_descricao) > 100 else ''}\"")
        print(f"   💾 Relatório salvo em: {relatorio_path}")
        print(f"   💾 Queries salvas em: {trigger_evals_path}")
        print(f"\n   ⚠️  Para aplicar a nova descrição, atualize manualmente o SKILL.md")

        return relatorio


def main():
    """Ponto de entrada principal do script."""
    parser = argparse.ArgumentParser(
        description="Forge Optimize — Otimiza descrição de skill para melhor ativação"
    )
    parser.add_argument(
        "--skill-path",
        required=True,
        help="Caminho para o diretório da habilidade",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=5,
        help="Número de iterações de otimização (padrão: 5)",
    )
    parser.add_argument(
        "--queries",
        type=int,
        default=20,
        help="Número total de queries de avaliação (padrão: 20)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Seed para reprodutibilidade (opcional)",
    )

    parser.add_argument("--queries-file", type=Path, help="Casos de ativação aprovados (JSON)")
    parser.add_argument("--model", help="Mesmo modelo em todas as consultas")
    args = parser.parse_args()
    if args.queries_file and not args.queries_file.is_file():
        parser.error("--queries-file precisa apontar para um arquivo existente")

    # Configurar seed se fornecida
    if args.seed is not None:
        random.seed(args.seed)

    otimizador = OtimizadorDeDescricao(
        skill_path=Path(args.skill_path),
        iterations=args.iterations,
        num_queries=args.queries, queries_file=args.queries_file, model=args.model,
    )

    try:
        resultado = otimizador.executar()
    except (RuntimeError, ValueError, OSError) as error:
        parser.exit(1, f"Otimização incompleta: {error}\n")

    if "erro" in resultado:
        print(f"\n❌ {resultado['erro']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
