"""Mostra a nota (TrustScore) de cada skill com o skill-validator da Tech Leads Club, em versão fixa.

Baixa uma vez o score_skill.py (https://github.com/tech-leads-club/agent-skills, autoria e licença da TLC),
confere o hash e guarda fora do repositório. Precisa de rede na primeira vez. Não bloqueia: a nota é consulta,
e as regras que bloqueiam estão em validar-skills.py (docs/avaliacao.md, camadas 0 e 1).

Uso: python3 -I scripts/nota.py [--juiz 0-100] [skill ...]   (padrão: todas as de skills/)
  --juiz: média dos oito critérios, dada por quem não escreveu a skill (docs/avaliacao.md, "Juiz")
Códigos de saída: 0 ok; 2 não foi possível baixar ou conferir o script.
Para atualizar a versão: mude COMMIT e SHA256 juntos e registre as notas antes e depois.
"""
import argparse
import hashlib
import os
import pathlib
import subprocess
import sys
import urllib.parse
import urllib.request

COMMIT = "4a60910769fe8c977657c4e0caa435c99b02593e"
SHA256 = "471d49deb0047f7c83b9dfa328570116ca6ffdfe5d21f0fa8e5f4b8b30ddf05f"
CAMINHO = "packages/skills-catalog/skills/(creation)/skill-validator/scripts/score_skill.py"
URL = f"https://raw.githubusercontent.com/tech-leads-club/agent-skills/{COMMIT}/{urllib.parse.quote(CAMINHO)}"
RAIZ = pathlib.Path(__file__).resolve().parent.parent


def conferido(dados: bytes) -> bool:
    return hashlib.sha256(dados).hexdigest() == SHA256


def obter(pasta: pathlib.Path) -> pathlib.Path:
    """Caminho do score_skill.py conferido; baixa só se não houver um com o hash certo."""
    arquivo = pasta / f"score_skill-{SHA256[:12]}.py"
    if arquivo.is_file() and conferido(arquivo.read_bytes()):
        return arquivo
    try:
        with urllib.request.urlopen(URL, timeout=30) as resposta:
            dados = resposta.read()
    except OSError as erro:
        sys.exit(f"erro: não baixou o skill-validator: {erro}")
    if not conferido(dados):
        sys.exit("erro: o skill-validator baixado não confere com o hash fixado; nada foi executado")
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo.write_bytes(dados)
    return arquivo


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("skills", nargs="*")
    ap.add_argument("--juiz", type=int, choices=range(101), metavar="0-100")
    args = ap.parse_args()
    cache = pathlib.Path(os.environ.get("XDG_CACHE_HOME") or pathlib.Path.home() / ".cache") / "felipemjesus-skills"
    try:
        script = obter(cache)
    except SystemExit as erro:
        print(erro, file=sys.stderr)
        sys.exit(2)
    for nome in args.skills or sorted(p.parent.name for p in (RAIZ / "skills").glob("*/SKILL.md")):
        print(f"== {nome}", flush=True)
        juiz = ["--ai-quality-score", str(args.juiz)] if args.juiz is not None else []
        subprocess.run([sys.executable, "-I", str(script), str(RAIZ / "skills" / nome), *juiz])


if __name__ == "__main__":
    main()
