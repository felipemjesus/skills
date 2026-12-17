#!/usr/bin/env python3
"""Roda os casos de evals/<skill>/evals.json em duas versões da skill e compara acerto e custo.

Uso: python3 -I evals/rodar.py --skill <nome> --saida <pasta> [--versoes base=origin/main,nova=.] [--sem]
                               [--casos a,b] [--execucoes 3] [--agente claude] [--modelo <do agente>] [--esforco medium]
                               [--paralelo 4] [--so-conferir] [--precos <api.json>]

--versoes: a primeira é a referência e a última é a candidata; ref do git, ou . para a pasta de trabalho
--sem:     inclui um braço sem a skill (obrigatório em skill nova)
--agente:  claude (padrão), codex ou agy; cada um no seu ambiente isolado
--esforco: low, medium, high, xhigh ou max, o mesmo nível nos três agentes; sem ele, vale o padrão de cada agente e modelo
--precos:  o api.json do models.dev (curl -o precos.json https://models.dev/api.json): codex e agy não informam custo em
           dólar, e com ele o custo é estimado pelos tokens do registro (marcado com ~ na tabela); sem ele, fica vazio e o
           veredito compara só acerto e bugs pegos
As versões se alternam a cada execução (base, nova, nova, base...), num ambiente isolado (evals/comum.py).
Cada execução fica em <saida>/<caso>/<braço>/exec-<k>/: projeto/, registro.jsonl, medida.json e grading.json.
Grava <saida>/benchmark.json e imprime as tabelas do registro da versão (docs/avaliacoes/MODELO.md).
--retomar: não roda de novo a execução que já tem medida válida (refaz só as inválidas e as que faltam). Quando o agente
           responde que a cota ou os créditos acabaram, as execuções seguintes param; recarregue e rode de novo com --retomar.
--so-conferir refaz as asserções, a medida (a partir do registro) e as tabelas, sem chamar o agente.
Caso com "bugs" (regras da demanda): os bugs plantados nessas regras pela função bugs_pegos de assercoes.py rodam contra
a suíte que o agente deixou; a coluna Bugs pegos é a fração que ela pegou (bugs.json em cada execução).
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
import threading

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # python3 -I não inclui a pasta do script
import comum  # noqa: E402

FERRAMENTAS = ["Bash", "Read", "Edit", "Write", "Glob", "Grep", "Task"]
# permissões para o agente editar e rodar os testes na cópia do projeto, sem perguntar
OPCOES = {"claude": ["--permission-mode", "acceptEdits", "--allowedTools", *FERRAMENTAS],
          "codex": ["--sandbox", "workspace-write"],
          "agy": ["--dangerously-skip-permissions"]}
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


def contar_bugs(assercoes, caso: dict, pasta: pathlib.Path):
    """Fração dos bugs plantados que a suíte pega, ou None quando o caso não tem bugs ou a medida não vale."""
    if not caso.get("bugs"):
        return None
    try:
        r = assercoes.bugs_pegos(pasta / "projeto", caso["bugs"])
    except Exception as e:  # medida que quebra não vale, com o motivo
        r = {"invalida": f"erro ao contar: {e}"}
    (pasta / "bugs.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    return None if "invalida" in r else r["pegos"] / r["total"]


def ordem(bracos: list, rodada: int) -> list:
    """Alterna o sentido a cada rodada, para nenhuma versão ficar sempre na mesma posição da janela de tempo."""
    return bracos if rodada % 2 else bracos[::-1]


def media(valores):
    valores = [v for v in valores if v is not None]
    return statistics.mean(valores) if valores else None


def resumir(linhas: list) -> dict:
    """linhas: medidas com caso, braco e acerto. Execução inválida fica fora das médias e é contada."""
    validas = [l for l in linhas if not l["invalida"]]
    return {"execucoes": len(validas), "invalidas": len(linhas) - len(validas), "custo_estimado": any(l.get("custo_estimado") for l in validas),
            **{k: media([l[k] for l in validas]) for k in ("acerto", "bugs", "custo_usd", "tokens", "segundos")}}


def veredito(base: dict, nova: dict) -> str:
    if base["invalidas"] or nova["invalidas"] or not base["execucoes"] or not nova["execucoes"]:
        return "inconclusivo: há execução inválida; refaça antes de decidir"
    if nova["acerto"] < base["acerto"]:
        return "reprova: acerto menor que o da referência"
    if None not in (base.get("bugs"), nova.get("bugs")) and nova["bugs"] < base["bugs"]:
        return "reprova: os testes pegam menos bugs plantados que os da referência"
    if None not in (base["custo_usd"], nova["custo_usd"]) and nova["custo_usd"] > base["custo_usd"] * (1 + TOLERANCIA_DE_CUSTO):
        return "só com exceção: custo mais de 10% acima da referência (registre o motivo e quem aprovou)"
    return "aceita"


def tabela(por_chave: dict) -> str:
    linhas = ["| | Execuções | Inválidas | Acerto | Bugs pegos | Custo médio (US$) | Tokens | Tempo (s) |", "|---|---|---|---|---|---|---|---|"]
    for nome, r in por_chave.items():
        num = lambda k, f: "—" if r[k] is None else ("~" if k == "custo_usd" and r.get("custo_estimado") else "") + f.format(r[k])
        linhas.append(f"| {nome} | {r['execucoes']} | {r['invalidas']} | {num('acerto', '{:.0%}')} | {num('bugs', '{:.0%}')} | {num('custo_usd', '{:.3f}')} "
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
    ap.add_argument("--agente", default="claude", choices=comum.AGENTES)
    ap.add_argument("--modelo")
    ap.add_argument("--esforco", choices=comum.ESFORCOS)
    ap.add_argument("--paralelo", type=int, default=4)
    ap.add_argument("--so-conferir", action="store_true")
    ap.add_argument("--retomar", action="store_true")
    ap.add_argument("--precos", type=pathlib.Path)
    args = ap.parse_args()
    try:
        executar(args)
    except comum.ErroDeUso as erro:
        print(f"erro: {erro}", file=sys.stderr)
        sys.exit(2)


def executar(args):
    agente = getattr(args, "agente", "claude")
    args.modelo = args.modelo or comum.MODELO_PADRAO[agente]
    precos = None
    if getattr(args, "precos", None):
        try:
            precos = json.loads(args.precos.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise comum.ErroDeUso(f"--precos: {e}")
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
        anterior = json.loads((saida / "benchmark.json").read_text(encoding="utf-8"))
        info, agente, args.modelo = anterior["versoes"], anterior.get("agente_cli", agente), anterior.get("modelo", args.modelo)
        args.esforco = None if anterior.get("esforco", "padrão do agente") == "padrão do agente" else anterior["esforco"]
    else:
        saida.mkdir(parents=True, exist_ok=True)
        info = comum.preparar_versoes(args.skill, versoes, saida)
        cota = threading.Event()

        def rodar_um(caso, braco, k):
            pasta = destino(caso, braco, k)
            if getattr(args, "retomar", False) and (pasta / "medida.json").exists() \
                    and not json.loads((pasta / "medida.json").read_text(encoding="utf-8"))["invalida"]:
                return
            if cota.is_set():
                shutil.rmtree(pasta, ignore_errors=True)  # sem medida: conta como "não rodou", e o --retomar a refaz
                return
            preparar_projeto(pasta_evals, caso, pasta / "projeto")
            opcoes = list(OPCOES[agente])
            prompt = caso["prompt"]
            if braco != "sem":
                prompt = f"{comum.PREFIXO_SKILL[agente]}{args.skill} {prompt}"
                opcoes += ["--add-dir", info[braco]["pasta"]]
            medida = comum.chamar(prompt, pasta / "projeto", args.modelo, opcoes, pasta / "registro.jsonl", agente=agente,
                                  esforco=getattr(args, "esforco", None))
            (pasta / "medida.json").write_text(json.dumps(medida, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"rodou: {caso['id']} / {braco} / {k}" + (f" INVÁLIDA: {medida['invalida']}" if medida["invalida"] else ""), file=sys.stderr)
            if medida["invalida"] and comum.COTA.search(medida["invalida"]):
                cota.set()

        with comum.reservar_config(agente):
            for k in range(1, args.execucoes + 1):
                for braco in ordem(bracos, k):
                    with comum.instalada(args.skill, None if braco == "sem" else info[braco]["pasta"], agente), \
                            concurrent.futures.ThreadPoolExecutor(args.paralelo) as ex:
                        for f in [ex.submit(rodar_um, c, braco, k) for c in casos]:
                            f.result()

    linhas, faltam = [], []
    for caso in casos:
        for braco in bracos:
            for k in range(1, args.execucoes + 1):
                pasta = destino(caso, braco, k)
                if (pasta / "medida.json").exists():
                    medida = json.loads((pasta / "medida.json").read_text(encoding="utf-8"))
                    if args.so_conferir and (pasta / "registro.jsonl").exists():
                        medida.update(comum.ler_registro((pasta / "registro.jsonl").read_text(encoding="utf-8"), agente))
                    if medida.get("custo_usd") is None and precos and not medida["invalida"]:
                        medida["custo_usd"] = comum.custo_estimado(precos, agente, args.modelo, medida.get("uso"))
                        medida["custo_estimado"] = medida["custo_usd"] is not None
                    linhas.append({**medida, "caso": caso["id"], "braco": braco, "acerto": conferir(assercoes, caso, pasta),
                                   "bugs": None if medida["invalida"] else contar_bugs(assercoes, caso, pasta)})
                else:
                    faltam.append(f"{caso['id']} / {braco} / {k}")
    por_braco = {b: resumir([l for l in linhas if l["braco"] == b]) for b in bracos}
    por_caso = {f"{c['id']} · {b}": resumir([l for l in linhas if l["caso"] == c["id"] and l["braco"] == b]) for c in casos for b in bracos}
    nomes = list(versoes)
    decisao = veredito(por_braco[nomes[0]], por_braco[nomes[-1]]) if len(nomes) > 1 else "sem referência: compare com o braço sem a skill"
    if faltam:
        decisao = "inconclusivo: há execução que não rodou; rode de novo com --retomar"
    if args.execucoes < EXECUCOES_MINIMAS:
        decisao = f"inconclusivo: menos de {EXECUCOES_MINIMAS} execuções por caso (serve só de fumaça)"
    bench = {"skill": args.skill, "data": datetime.date.today().isoformat(), "versoes": info, "agente_cli": agente, "modelo": args.modelo,
             "esforco": getattr(args, "esforco", None) or "padrão do agente",
             "modelos_usados": sorted({m for l in linhas for m in l["modelos"]}), "agente": sorted({l["agente"] for l in linhas if l["agente"]}),
             "execucoes_por_caso": args.execucoes, "custo_total_usd": sum(l["custo_usd"] or 0 for l in linhas),
             "bracos": por_braco, "casos": por_caso, "veredito": decisao}
    (saida / "benchmark.json").write_text(json.dumps(bench, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Agente: {agente} {', '.join(bench['agente'])} · modelo: {', '.join(bench['modelos_usados']) or args.modelo} · esforço: {bench['esforco']} · custo total: US$ {bench['custo_total_usd']:.2f}{' (estimado pelo models.dev)' if any(l.get('custo_estimado') for l in linhas) else ''}")
    print("\n" + tabela(por_braco) + "\n\n" + tabela(por_caso) + "\n")
    com_bugs = {c["id"] for c in casos if c.get("bugs")}
    for l in linhas:
        if l["invalida"]:
            print(f"- inválida: {l['caso']} / {l['braco']}: {l['invalida']}")
        elif l["caso"] in com_bugs and l["bugs"] is None:
            print(f"- bugs não contados: {l['caso']} / {l['braco']} (motivo em bugs.json)")
    if faltam:
        print(f"- não rodaram ({len(faltam)}): {', '.join(faltam)}")
    if any(l["invalida"] and comum.COTA.search(l["invalida"]) for l in linhas) or faltam:
        print("A cota ou os créditos do agente acabaram: recarregue e rode de novo com --retomar.")
    print(f"Veredito: {decisao}")


if __name__ == "__main__":
    main()
