"""Partes comuns a rodar.py e ativacao.py: versões da skill, ambiente isolado e chamada ao agente.

O agente roda com uma configuração própria (EVALS_CONFIG, padrão ~/.claude-ensaios): sem o CLAUDE.md pessoal,
memória, hooks, plugins nem MCP de quem avalia. Só a skill em teste entra nela, por link, e o que havia volta no fim.
Na primeira vez: CLAUDE_CONFIG_DIR=~/.claude-ensaios claude auth login.
codex e agy rodam com uma home falsa (EVALS_HOME_CODEX, EVALS_HOME_AGY; padrão ~/.codex-ensaios e ~/.agy-ensaios), que
deixa de fora o AGENTS.md e o GEMINI.md pessoais, as skills de ~/.agents e os MCPs. Na primeira vez:
HOME=~/.codex-ensaios codex login e HOME=~/.agy-ensaios agy login.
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


AGENTES = ("claude", "codex", "agy")
MODELO_PADRAO = {"claude": "claude-sonnet-5-5", "codex": "gpt-6.2-sol", "agy": "gemini-4-neon-medium"}
PREFIXO_SKILL = {"claude": "/", "codex": "$", "agy": "/"}  # como cada agente chama uma skill pelo nome


def config(agente: str = "claude") -> pathlib.Path:
    """claude: a pasta de configuração; codex e agy: a home falsa."""
    if agente == "claude":
        return pathlib.Path(os.environ.get("EVALS_CONFIG") or pathlib.Path.home() / ".claude-ensaios")
    return pathlib.Path(os.environ.get(f"EVALS_HOME_{agente.upper()}") or pathlib.Path.home() / f".{agente}-ensaios")


def pastas_skills(agente: str) -> list:
    if agente == "claude":
        return [config() / "skills"]
    return [config(agente) / ".agents" / "skills"]  # codex e agy leem daqui (conferido com uma skill de sonda)


def ambiente(agente: str = "claude") -> dict:
    """Só o mínimo: variáveis CLAUDE_* da sessão de quem avalia mudariam esforço, modelo e permissões."""
    env = {k: os.environ[k] for k in ("HOME", "PATH", "LANG", "TMPDIR") if k in os.environ}
    if agente == "claude":
        return {**env, "CLAUDE_CONFIG_DIR": str(config())}
    return {**env, "HOME": str(config(agente))}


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
def reservar_config(agente: str = "claude"):
    """Uma avaliação por vez na configuração isolada."""
    trava = config(agente) / ".evals.lock"
    if not config(agente).is_dir():
        login = f"CLAUDE_CONFIG_DIR={config()} claude auth login" if agente == "claude" else f"HOME={config(agente)} {agente} login"
        raise ErroDeUso(f"falta {config(agente)}: rode {login}")
    try:
        os.close(os.open(trava, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        raise ErroDeUso(f"outra avaliação em andamento (ou interrompida): confira e apague {trava}")
    try:
        yield
    finally:
        trava.unlink(missing_ok=True)


@contextlib.contextmanager
def instalada(skill: str, pasta, agente: str = "claude"):
    """Deixa só a versão em teste (ou nenhuma, com pasta=None) na configuração isolada; no fim devolve o que havia."""
    with contextlib.ExitStack() as pilha:
        for i, pai in enumerate(pastas_skills(agente)):
            pilha.enter_context(_link(pai / skill, config(agente) / f".evals-antes-{skill}-{i}", pasta))
        yield


@contextlib.contextmanager
def _link(link: pathlib.Path, guardado: pathlib.Path, pasta):
    """guardado fica fora das pastas de skills, para o agente não carregar."""
    link.parent.mkdir(parents=True, exist_ok=True)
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


ESFORCOS = ("low", "medium", "high", "xhigh", "max")  # os níveis que os três agentes aceitam


def comando(agente: str, prompt: str, modelo: str, opcoes: list, esforco: str = None) -> list:
    """esforco None deixa o padrão do agente (no codex, o de cada modelo; no claude, o do Claude Code)."""
    if agente == "claude":
        return ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", modelo, "--strict-mcp-config",
                *(["--effort", esforco] if esforco else []), *opcoes]
    if agente == "codex":
        return ["codex", "exec", "--json", "--model", modelo, "--skip-git-repo-check", "--ephemeral",
                *(["-c", f"model_reasoning_effort={esforco}"] if esforco else []), *opcoes, prompt]
    return ["agy", "--print", prompt, "--output-format", "stream-json", "--model", modelo, *(["--effort", esforco] if esforco else []), *opcoes]


def chamar(prompt: str, cwd: pathlib.Path, modelo: str, opcoes: list, registro: pathlib.Path, tempo: int = 1800,
           agente: str = "claude", esforco: str = None) -> dict:
    """Roda o agente, grava o registro completo e devolve a medida. Execução com erro sai com 'invalida' preenchido."""
    cmd = comando(agente, prompt, modelo, opcoes, esforco)
    inicio = time.monotonic()
    try:
        saida = subprocess.run(cmd, cwd=cwd, env=ambiente(agente), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=tempo).stdout
    except subprocess.TimeoutExpired as e:
        saida = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else e.stdout or ""
    segundos = round(time.monotonic() - inicio, 1)  # relógio: o duration_ms do agente não conta os subagentes
    registro.write_text(saida, encoding="utf-8")
    return {"segundos": segundos, **ler_registro(saida, agente)}


# erro de cota ou crédito do agente: a execução não diz nada sobre a skill, e as próximas falhariam igual
COTA = re.compile(r"out of credits|quota|usage limit|rate limit|limit reached|reached its time limit|insufficient credit", re.IGNORECASE)


def ler_registro(texto: str, agente: str) -> dict:
    """A medida que o registro do agente sustenta (tudo menos o tempo); --so-conferir a refaz a partir do registro."""
    eventos = []
    for linha in texto.splitlines():
        with contextlib.suppress(json.JSONDecodeError):
            evento = json.loads(linha)
            if isinstance(evento, dict):
                eventos.append(evento)
    return {"claude": medir, "codex": medir_codex, "agy": medir_agy}[agente](eventos)


def custo_estimado(precos: dict, agente: str, modelo: str, uso: dict):
    """US$ pelo api.json do models.dev (preço por milhão de tokens, faixa base), ou None sem o modelo na tabela."""
    provedor = {"codex": "openai", "agy": "google"}.get(agente)
    base = re.sub(r"-(low|medium|high|xhigh)$", "", modelo) if agente == "agy" else modelo  # o agy põe o esforço no nome
    c = (((precos.get(provedor) or {}).get("models") or {}).get(base) or {}).get("cost")
    if not c or not uso:
        return None
    por_tipo = {"entrada": c["input"], "cache_leitura": c.get("cache_read", c["input"]),
                "cache_gravacao": c.get("cache_write") or c["input"], "saida": c["output"]}
    return sum(uso.get(k, 0) * p for k, p in por_tipo.items()) / 1e6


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


def medir_codex(eventos: list) -> dict:
    """codex exec --json: turn.completed traz o uso; turn.failed ou error invalida. Não informa custo em dólar."""
    fim = next((e for e in reversed(eventos) if e.get("type") in ("turn.completed", "turn.failed", "error")), {})
    turnos = [e for e in eventos if e.get("type") == "turn.completed"]
    u = lambda k: sum((t.get("usage") or {}).get(k, 0) for t in turnos)
    itens = [e["item"] for e in eventos if e.get("type") == "item.completed" and isinstance(e.get("item"), dict)]
    if not fim:
        invalida = "sem resultado (tempo esgotado ou falha ao iniciar)"
    elif fim.get("type") != "turn.completed":
        invalida = f"erro do agente: {str(fim.get('error') or fim.get('message'))[:200]}"
    elif any(i.get("type") == "mcp_tool_call" for i in itens):
        invalida = "ambiente não isolado: chamada a MCP"
    else:
        invalida = None
    return {"invalida": invalida, "fim": fim.get("type"), "custo_usd": None, "turnos": len(turnos),
            # input_tokens já inclui os em cache (cached_input_tokens): somar os dois contaria duas vezes
            "tokens": u("input_tokens") + u("output_tokens"),
            "uso": {"entrada": u("input_tokens") - u("cached_input_tokens") - u("cache_write_input_tokens"),
                    "cache_leitura": u("cached_input_tokens"), "cache_gravacao": u("cache_write_input_tokens"), "saida": u("output_tokens")},
            "modelos": [], "agente": None, "negadas": 0,
            "ferramentas": [{"nome": i.get("type"), "entrada": {k: v for k, v in i.items() if k in ("command", "changes")}} for i in itens]}


def medir_agy(eventos: list) -> dict:
    """agy --output-format stream-json: init, step_update e result (status, num_turns, usage). Não informa custo em dólar."""
    inicio = next((e["init"] for e in eventos if e.get("event") == "init" and isinstance(e.get("init"), dict)), {})
    fim = next((e["result"] for e in reversed(eventos) if e.get("event") == "result" and isinstance(e.get("result"), dict)), {})
    passos = [e["step_update"] for e in eventos if e.get("event") == "step_update" and isinstance(e.get("step_update"), dict)]
    if not fim:
        invalida = "sem resultado (tempo esgotado ou falha ao iniciar)"
    elif fim.get("status") != "SUCCESS":
        invalida = f"erro do agente: {str(fim.get('status'))} {str(fim.get('error') or fim.get('response'))[:180]}"
    else:
        invalida = None
    return {"invalida": invalida, "fim": fim.get("status"), "custo_usd": None, "turnos": fim.get("num_turns"),
            # no agy input_tokens não inclui o lido do cache (o total_tokens também não): somado, fica comparável aos outros
            "tokens": sum((fim.get("usage") or {}).get(k, 0) for k in ("input_tokens", "cache_read_tokens", "output_tokens")),
            # a saída do agy já inclui o raciocínio (thinking_tokens): uma sonda deu 55 de saída = 47 de raciocínio + 8 de resposta
            "uso": {"entrada": (fim.get("usage") or {}).get("input_tokens", 0), "cache_leitura": (fim.get("usage") or {}).get("cache_read_tokens", 0),
                    "cache_gravacao": 0, "saida": (fim.get("usage") or {}).get("output_tokens", 0)},
            "modelos": [inicio["model"]] if inicio.get("model") else [],
            "agente": None, "negadas": 0, "skills": [c.get("name") for c in inicio.get("expanded_commands") or []],
            "ferramentas": [{"nome": p.get("step_type"), "entrada": {}} for p in passos if p.get("state") == "DONE"]}
