#!/usr/bin/env python3
"""Roda os casos de evals/<skill>/evals.json em duas versões da skill e compara acerto e custo.

Uso: python3 -I evals/rodar.py --skill <nome> --saida <pasta> [--versoes base=origin/main,nova=.] [--sem]
                               [--casos a,b] [--execucoes 3] [--modelo claude-sonnet-5-5] [--paralelo 4] [--so-conferir]

--versoes: a primeira é a referência e a última é a candidata; ref do git, ou . para a pasta de trabalho
--sem:     inclui um braço sem a skill (obrigatório em skill nova)
As versões se alternam a cada execução (base, nova, nova, base...), num ambiente isolado (evals/comum.py).
Cada execução fica em <saida>/<caso>/<braço>/exec-<k>/: projeto/, registro.jsonl, medida.json e grading.json.
Grava <saida>/benchmark.json e imprime as tabelas do registro da versão (docs/avaliacoes/MODELO.md).
--so-conferir refaz as asserções e as tabelas, sem chamar o agente.
Gasta tokens da conta: rode sob demanda, nunca no CI.
Códigos de saída: 0 ok; 2 uso errado.
"""
import argparse
import concurrent.futures
import datetime
import importlib.util
import json
import pathlib
import shutil
import statistics
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # python3 -I não inclui a pasta do script
import comum  # noqa: E402

FERRAMENTAS = ["Bash", "Read", "Edit", "Write", "Glob", "Grep", "Task"]
TOLERANCIA_DE_CUSTO = 0.10
EXECUCOES_MINIMAS = 3  # por caso: a mesma versão já variou mais de 20% entre janelas


def carregar(skill: str):
    pasta = comum.RAIZ / "evals" / skill
    if not (pasta / "evals.json").is_file() or not (pasta / "assercoes.py").is_file():
        raise comum.ErroDeUso(f"falta evals/{skill}/evals.json ou assercoes.py")
    spec = importlib.util.spec_from_file_location("assercoes", pasta / "assercoes.py")
    assercoes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(assercoes)
    return pasta, assercoes, json.loads((pasta / "evals.json").read_text(encoding="utf-8"))["evals"]


def preparar_projeto(base: pathlib.Path, caso: dict, destino: pathlib.Path):
    """Copia as camadas do caso (caminhos a partir de evals/<skill>/) para um repositório git com um commit."""
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    for origem in caso["files"]:
        shutil.copytree(base / origem, destino, dirs_exist_ok=True)
    for cmd in (["git", "init", "-q", "-b", "main"], ["git", "add", "-A"],
                ["git", "-c", "user.name=eval", "-c", "user.email=eval@exemplo.invalid", "commit", "-qm", "inicial"]):
        subprocess.run(cmd, cwd=destino, capture_output=True)


def conferir(assercoes, caso: dict, pasta: pathlib.Path) -> float:
    resultado = []
    for a in caso["assertions"]:
        try:
            f = getattr(assercoes, "a_" + a["id"])
            ok, evid = f(pasta / "projeto", caso) if f.__code__.co_argcount == 2 else f(pasta / "projeto")
        except Exception as e:  # asserção que quebra conta como falha, com o motivo
            ok, evid = False, f"erro ao conferir: {e}"
        resultado.append({"id": a["id"], "text": a["text"], "passed": bool(ok), "evidence": evid})
    taxa = sum(r["passed"] for r in resultado) / len(resultado)
    (pasta / "grading.json").write_text(json.dumps({"pass_rate": taxa, "assertions": resultado}, indent=2, ensure_ascii=False), encoding="utf-8")
    return taxa


def ordem(bracos: list, rodada: int) -> list:
    """Alterna o sentido a cada rodada, para nenhuma versão ficar sempre na mesma posição da janela de tempo."""
    return bracos if rodada % 2 else bracos[::-1]


def media(valores):
    valores = [v for v in valores if v is not None]
    return statistics.mean(valores) if valores else None


def resumir(linhas: list) -> dict:
    """linhas: medidas com caso, braco e acerto. Execução inválida fica fora das médias e é contada."""
    validas = [l for l in linhas if not l["invalida"]]
    return {"execucoes": len(validas), "invalidas": len(linhas) - len(validas),
            **{k: media([l[k] for l in validas]) for k in ("acerto", "custo_usd", "tokens", "segundos")}}


def veredito(base: dict, nova: dict) -> str:
    if base["invalidas"] or nova["invalidas"] or not base["execucoes"] or not nova["execucoes"]:
        return "inconclusivo: há execução inválida; refaça antes de decidir"
    if nova["acerto"] < base["acerto"]:
        return "reprova: acerto menor que o da referência"
    if nova["custo_usd"] > base["custo_usd"] * (1 + TOLERANCIA_DE_CUSTO):
        return "só com exceção: custo mais de 10% acima da referência (registre o motivo e quem aprovou)"
    return "aceita"


def tabela(por_chave: dict) -> str:
    linhas = ["| | Execuções | Inválidas | Acerto | Custo médio (US$) | Tokens | Tempo (s) |", "|---|---|---|---|---|---|---|"]
    for nome, r in por_chave.items():
        num = lambda k, f: "—" if r[k] is None else f.format(r[k])
        linhas.append(f"| {nome} | {r['execucoes']} | {r['invalidas']} | {num('acerto', '{:.0%}')} | {num('custo_usd', '{:.3f}')} "
                      f"| {num('tokens', '{:.0f}')} | {num('segundos', '{:.0f}')} |")
    return "\n".join(linhas)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skill", required=True)
    ap.add_argument("--saida", required=True, type=pathlib.Path)
    ap.add_argument("--versoes", default="base=origin/main,nova=.")
    ap.add_argument("--sem", action="store_true")
    ap.add_argument("--casos")
    ap.add_argument("--execucoes", type=int, default=3)
    ap.add_argument("--modelo", default="claude-sonnet-5-5")
    ap.add_argument("--paralelo", type=int, default=4)
    ap.add_argument("--so-conferir", action="store_true")
    args = ap.parse_args()
    try:
        executar(args)
    except comum.ErroDeUso as erro:
        print(f"erro: {erro}", file=sys.stderr)
        sys.exit(2)


def executar(args):
    pasta_evals, assercoes, casos = carregar(args.skill)
    if args.casos:
        pedidos = args.casos.split(",")
        desconhecidos = set(pedidos) - {c["id"] for c in casos}
        if desconhecidos:
            raise comum.ErroDeUso(f"caso desconhecido: {', '.join(sorted(desconhecidos))}")
        casos = [c for c in casos if c["id"] in pedidos]
    saida = comum.conferir_saida(args.saida)
    versoes = comum.ler_versoes(args.versoes)
    bracos = [*versoes, *(["sem"] if args.sem else [])]
    destino = lambda caso, braco, k: saida / caso["id"] / braco / f"exec-{k}"

    if args.so_conferir:
        info = json.loads((saida / "benchmark.json").read_text(encoding="utf-8"))["versoes"]
    else:
        saida.mkdir(parents=True, exist_ok=True)
        info = comum.preparar_versoes(args.skill, versoes, saida)

        def rodar_um(caso, braco, k):
            pasta = destino(caso, braco, k)
            preparar_projeto(pasta_evals, caso, pasta / "projeto")
            opcoes = ["--permission-mode", "acceptEdits", "--allowedTools", *FERRAMENTAS]
            prompt = caso["prompt"]
            if braco != "sem":
                prompt = f"/{args.skill} {prompt}"
                opcoes += ["--add-dir", info[braco]["pasta"]]
            medida = comum.chamar(prompt, pasta / "projeto", args.modelo, opcoes, pasta / "registro.jsonl")
            (pasta / "medida.json").write_text(json.dumps(medida, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"rodou: {caso['id']} / {braco} / {k}" + (f" INVÁLIDA: {medida['invalida']}" if medida["invalida"] else ""), file=sys.stderr)

        with comum.reservar_config():
            for k in range(1, args.execucoes + 1):
                for braco in ordem(bracos, k):
                    with comum.instalada(args.skill, None if braco == "sem" else info[braco]["pasta"]), \
                            concurrent.futures.ThreadPoolExecutor(args.paralelo) as ex:
                        for f in [ex.submit(rodar_um, c, braco, k) for c in casos]:
                            f.result()

    linhas = []
    for caso in casos:
        for braco in bracos:
            for k in range(1, args.execucoes + 1):
                pasta = destino(caso, braco, k)
                if (pasta / "medida.json").exists():
                    medida = json.loads((pasta / "medida.json").read_text(encoding="utf-8"))
                    linhas.append({**medida, "caso": caso["id"], "braco": braco, "acerto": conferir(assercoes, caso, pasta)})
    por_braco = {b: resumir([l for l in linhas if l["braco"] == b]) for b in bracos}
    por_caso = {f"{c['id']} · {b}": resumir([l for l in linhas if l["caso"] == c["id"] and l["braco"] == b]) for c in casos for b in bracos}
    nomes = list(versoes)
    decisao = veredito(por_braco[nomes[0]], por_braco[nomes[-1]]) if len(nomes) > 1 else "sem referência: compare com o braço sem a skill"
    if args.execucoes < EXECUCOES_MINIMAS:
        decisao = f"inconclusivo: menos de {EXECUCOES_MINIMAS} execuções por caso (serve só de fumaça)"
    bench = {"skill": args.skill, "data": datetime.date.today().isoformat(), "versoes": info, "modelo": args.modelo,
             "modelos_usados": sorted({m for l in linhas for m in l["modelos"]}), "agente": sorted({l["agente"] for l in linhas if l["agente"]}),
             "execucoes_por_caso": args.execucoes, "custo_total_usd": sum(l["custo_usd"] or 0 for l in linhas),
             "bracos": por_braco, "casos": por_caso, "veredito": decisao}
    (saida / "benchmark.json").write_text(json.dumps(bench, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Modelo: {', '.join(bench['modelos_usados'])} · agente: {', '.join(bench['agente'])} · custo total: US$ {bench['custo_total_usd']:.2f}")
    print("\n" + tabela(por_braco) + "\n\n" + tabela(por_caso) + "\n")
    for l in linhas:
        if l["invalida"]:
            print(f"- inválida: {l['caso']} / {l['braco']}: {l['invalida']}")
    print(f"Veredito: {decisao}")


if __name__ == "__main__":
    main()
