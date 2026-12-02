"""Partes comuns a rodar.py e ativacao.py: versões da skill, ambiente isolado e chamada ao agente.

O agente roda com uma configuração própria (EVALS_CONFIG, padrão ~/.claude-ensaios): sem o CLAUDE.md pessoal,
memória, hooks, plugins nem MCP de quem avalia. Só a skill em teste entra nela, por link, e o que havia volta no fim.
Na primeira vez: CLAUDE_CONFIG_DIR=~/.claude-ensaios claude, e dentro dele /login.
"""
import contextlib
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import tarfile
import time

RAIZ = pathlib.Path(__file__).resolve().parent.parent


class ErroDeUso(Exception):
    pass


def config() -> pathlib.Path:
    return pathlib.Path(os.environ.get("EVALS_CONFIG") or pathlib.Path.home() / ".claude-ensaios")


def ambiente() -> dict:
    """Só o mínimo: variáveis CLAUDE_* da sessão de quem avalia mudariam esforço, modelo e permissões."""
    env = {k: os.environ[k] for k in ("HOME", "PATH", "LANG", "TMPDIR") if k in os.environ}
    return {**env, "CLAUDE_CONFIG_DIR": str(config())}


def conferir_saida(saida: pathlib.Path) -> pathlib.Path:
    saida = saida.resolve()
    if RAIZ in (saida, *saida.parents):
        raise ErroDeUso("a pasta de saída deve ficar fora do repositório")
    for pai in (saida, *saida.parents):
        achado = [n for n in ("CLAUDE.md", "AGENTS.md", "CLAUDE.local.md") if (pai / n).exists()]
        if achado:
            raise ErroDeUso(f"{pai / achado[0]} seria lido pelo agente: use uma saída sem instruções nas pastas acima")
    return saida


def ler_versoes(texto: str) -> dict:
    """'base=origin/main,nova=.' -> {'base': 'origin/main', 'nova': '.'}"""
    versoes = dict(v.split("=", 1) for v in texto.split(",") if "=" in v)
    if len(versoes) != len(texto.split(",")) or not all(re.fullmatch(r"[\w.-]+", n) and n != "sem" for n in versoes):
        raise ErroDeUso("--versoes: use nome=ref,nome=ref (ref do git, ou . para a pasta de trabalho)")
    return versoes


def preparar_versoes(skill: str, versoes: dict, saida: pathlib.Path) -> dict:
    """Copia cada versão da skill para <saida>/versoes/<nome>/<skill> e devolve o que identifica cada uma."""
    info = {}
    for nome, ref in versoes.items():
        destino = saida / "versoes" / nome / skill
        shutil.rmtree(destino, ignore_errors=True)
        if ref == ".":
            shutil.copytree(RAIZ / "skills" / skill, destino)
        else:
            r = subprocess.run(["git", "-C", str(RAIZ), "archive", ref, f"skills/{skill}"], capture_output=True)
            if r.returncode:
                raise ErroDeUso(f"versão {nome}: {r.stderr.decode(errors='replace').strip()}")
            with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
                tar.extractall(saida / "versoes" / nome / ".tar", filter="data")
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(saida / "versoes" / nome / ".tar" / "skills" / skill, destino)
            shutil.rmtree(saida / "versoes" / nome / ".tar")
        m = re.search(r'^  version: "?([\w.]+)', (destino / "SKILL.md").read_text(encoding="utf-8"), re.M)
        commit = subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "--short", "HEAD" if ref == "." else ref],
                                capture_output=True, text=True).stdout.strip()
        info[nome] = {"ref": ref, "commit": commit, "versao": m.group(1) if m else None, "pasta": str(destino)}
    return info


@contextlib.contextmanager
def reservar_config():
    """Uma avaliação por vez na configuração isolada."""
    trava = config() / ".evals.lock"
    if not config().is_dir():
        raise ErroDeUso(f"falta {config()}: rode CLAUDE_CONFIG_DIR={config()} claude e faça /login")
    try:
        os.close(os.open(trava, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        raise ErroDeUso(f"outra avaliação em andamento (ou interrompida): confira e apague {trava}")
    try:
        yield
    finally:
        trava.unlink(missing_ok=True)


@contextlib.contextmanager
def instalada(skill: str, pasta):
    """Deixa só a versão em teste (ou nenhuma, com pasta=None) na configuração isolada; no fim devolve o que havia."""
    link = config() / "skills" / skill
    guardado = config() / f".evals-antes-{skill}"  # fora de skills/, para o agente não carregar
    link.parent.mkdir(exist_ok=True)
    if os.path.lexists(guardado):
        raise ErroDeUso(f"sobrou {guardado} de uma avaliação interrompida: devolva para {link}")
    if os.path.lexists(link):
        link.rename(guardado)
    try:
        if pasta is not None:
            link.symlink_to(pasta)
        yield
    finally:
        if link.is_symlink():
            link.unlink()
        if os.path.lexists(guardado):
            guardado.rename(link)


def chamar(prompt: str, cwd: pathlib.Path, modelo: str, opcoes: list, registro: pathlib.Path, tempo: int = 1800) -> dict:
    """Roda o agente, grava o registro completo e devolve a medida. Execução com erro sai com 'invalida' preenchido."""
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", modelo, "--strict-mcp-config", *opcoes]
    inicio = time.monotonic()
    try:
        saida = subprocess.run(cmd, cwd=cwd, env=ambiente(), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=tempo).stdout
    except subprocess.TimeoutExpired as e:
        saida = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else e.stdout or ""
    segundos = round(time.monotonic() - inicio, 1)  # relógio: o duration_ms do agente não conta os subagentes
    registro.write_text(saida, encoding="utf-8")
    eventos = []
    for linha in saida.splitlines():
        with contextlib.suppress(json.JSONDecodeError):
            evento = json.loads(linha)
            if isinstance(evento, dict):
                eventos.append(evento)
    return {"segundos": segundos, **medir(eventos)}


def medir(eventos: list) -> dict:
    inicio = next((e for e in eventos if e.get("subtype") == "init"), {})
    fim = next((e for e in reversed(eventos) if e.get("type") == "result"), {})
    uso = fim.get("modelUsage") or {}
    ferramentas = {}
    for e in eventos:
        for b in (e["message"].get("content") or []) if e.get("type") == "assistant" else []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                ferramentas[b["id"]] = {"nome": b["name"], "entrada": b.get("input", {})}
    externos = [p.get("name") for p in inicio.get("plugins") or [] if p.get("path") != "builtin"]
    externos += [m.get("name") for m in inicio.get("mcp_servers") or []]
    if not fim:
        invalida = "sem resultado (tempo esgotado ou falha ao iniciar)"
    elif fim.get("is_error"):
        invalida = f"erro do agente: {str(fim.get('result') or fim.get('subtype'))[:200]}"
    elif externos:
        invalida = f"ambiente não isolado: {', '.join(map(str, externos))}"
    else:
        invalida = None
    return {"invalida": invalida, "fim": fim.get("subtype"), "custo_usd": fim.get("total_cost_usd"), "turnos": fim.get("num_turns"),
            "tokens": sum(m.get(k, 0) for m in uso.values()
                          for k in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")),
            "modelos": sorted(uso), "agente": inicio.get("claude_code_version"),
            "negadas": len(fim.get("permission_denials") or []), "ferramentas": list(ferramentas.values())}
