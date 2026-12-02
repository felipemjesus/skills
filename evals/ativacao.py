#!/usr/bin/env python3
"""Teste de ativação da description (agentskills.io, "Optimizing descriptions"), comparando versões da skill.

Uso: python3 -I evals/ativacao.py --skill <nome> --saida <pasta> [--versoes base=origin/main,nova=.]
                                  [--repeticoes 3] [--modelo claude-sonnet-5-5] [--paralelo 4]

Cada pedido de evals/<skill>/ativacao.json roda N vezes em cada versão, numa pasta vazia e num ambiente isolado
(evals/comum.py), só com ferramentas de leitura. Conta como ativada a execução que chama a ferramenta Skill com a skill.
Grava <saida>/ativacao.json e imprime acerto por grupo (treino, validacao) e a taxa de cada pedido por versão.
Gasta tokens da conta: rode sob demanda, nunca no CI.
Códigos de saída: 0 ok; 2 uso errado.
"""
import argparse
import concurrent.futures
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # python3 -I não inclui a pasta do script
import comum  # noqa: E402

OPCOES = ["--max-turns", "3", "--allowedTools", "Skill", "Read", "Glob", "Grep", "--disallowedTools", "Bash", "Edit", "Write"]


def ativou(medida: dict, skill: str) -> bool:
    return any(f["nome"] == "Skill" and skill in json.dumps(f["entrada"]) for f in medida["ferramentas"])


def apurar(pedidos: list, medidas: dict, versao: str, skill: str) -> dict:
    """medidas: (versao, índice do pedido) -> lista de medidas."""
    linhas, grupos = [], {}
    for i, p in enumerate(pedidos):
        ms = medidas[(versao, i)]
        taxa = sum(ativou(m, skill) for m in ms) / len(ms)
        acertou = (taxa > 0.5) == p["ativar"]
        linhas.append({**p, "taxa": round(taxa, 2), "acertou": acertou})
        g = grupos.setdefault(p["grupo"], [0, 0])
        g[0] += acertou
        g[1] += 1
    return {"acerto": {g: f"{a}/{n}" for g, (a, n) in grupos.items()}, "pedidos": linhas}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skill", required=True)
    ap.add_argument("--saida", required=True, type=pathlib.Path)
    ap.add_argument("--versoes", default="base=origin/main,nova=.")
    ap.add_argument("--repeticoes", type=int, default=3)
    ap.add_argument("--modelo", default="claude-sonnet-5-5")
    ap.add_argument("--paralelo", type=int, default=4)
    args = ap.parse_args()
    try:
        executar(args)
    except comum.ErroDeUso as erro:
        print(f"erro: {erro}", file=sys.stderr)
        sys.exit(2)


def executar(args):
    arquivo = comum.RAIZ / "evals" / args.skill / "ativacao.json"
    if not arquivo.is_file():
        raise comum.ErroDeUso(f"falta {arquivo}")
    pedidos = json.loads(arquivo.read_text(encoding="utf-8"))["pedidos"]
    saida = comum.conferir_saida(args.saida)
    versoes = comum.ler_versoes(args.versoes)
    vazia, registros = saida / "pasta-vazia", saida / "registros"
    vazia.mkdir(parents=True, exist_ok=True)
    registros.mkdir(exist_ok=True)
    info = comum.preparar_versoes(args.skill, versoes, saida)

    medidas = {}
    with comum.reservar_config():
        for k in range(1, args.repeticoes + 1):
            for nome in list(versoes) if k % 2 else list(versoes)[::-1]:
                with comum.instalada(args.skill, info[nome]["pasta"]), concurrent.futures.ThreadPoolExecutor(args.paralelo) as ex:
                    futuros = {i: ex.submit(comum.chamar, p["texto"], vazia, args.modelo, OPCOES, registros / f"{nome}-{i}-{k}.jsonl", 600)
                               for i, p in enumerate(pedidos)}
                    for i, f in futuros.items():
                        medidas.setdefault((nome, i), []).append(f.result())
    invalidas = [m["invalida"] for ms in medidas.values() for m in ms if m["invalida"] and m["fim"] != "error_max_turns"]
    if invalidas:  # contar falha de login ou ambiente como "não ativou" daria um número falso
        raise comum.ErroDeUso(f"{len(invalidas)} execuções inválidas (veja registros/): {invalidas[0]}")
    resultado = {"skill": args.skill, "versoes": info, "modelo": args.modelo, "repeticoes": args.repeticoes,
                 "custo_total_usd": sum(m["custo_usd"] or 0 for ms in medidas.values() for m in ms),
                 "resultado": {n: apurar(pedidos, medidas, n, args.skill) for n in versoes}}
    (saida / "ativacao.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")
    print("| Pedido | Deve ativar | " + " | ".join(versoes) + " |\n|---|---|" + "---|" * len(versoes))
    for i, p in enumerate(pedidos):
        taxas = " | ".join(str(resultado["resultado"][n]["pedidos"][i]["taxa"]) for n in versoes)
        print(f"| {p['texto']} ({p['grupo']}) | {'sim' if p['ativar'] else 'não'} | {taxas} |")
    for n in versoes:
        print(f"{n}: {resultado['resultado'][n]['acerto']}")
    print(f"custo total: US$ {resultado['custo_total_usd']:.2f}")


if __name__ == "__main__":
    main()
