"""Testes de evals/comum.py, rodar.py e ativacao.py com um agente falso: nenhum token é gasto."""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import tempfile
import types
import unittest
from unittest import mock

RAIZ = pathlib.Path(__file__).resolve().parents[2]


def carregar(nome):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / "evals" / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


rodar, ativacao = carregar("rodar"), carregar("ativacao")
comum = rodar.comum

# O agente falso anota o ambiente e a skill instalada e responde no formato stream-json.
FALSO = r'''#!/usr/bin/env python3
import json, os, pathlib, sys
cfg = pathlib.Path(os.environ["CLAUDE_CONFIG_DIR"])
link = cfg / "skills" / "dev-ai-first"
modo = (cfg / "modo").read_text() if (cfg / "modo").exists() else ""
with open(cfg / "chamadas.jsonl", "a") as f:
    f.write(json.dumps({"prompt": sys.argv[2], "skill": os.readlink(link) if link.is_symlink() else None,
                        "extras": sorted(k for k in os.environ if k.startswith("CLAUDE") and k != "CLAUDE_CONFIG_DIR")}) + "\n")
mcp = [{"name": "pessoal"}] if modo == "mcp" else []
print(json.dumps({"type": "system", "subtype": "init", "claude_code_version": "9.9", "mcp_servers": mcp,
                  "plugins": [{"name": "interno", "path": "builtin"}] + ([{"name": "ponytail", "path": "/p"}] if modo == "plugin" else [])}))
print(json.dumps({"type": "system", "subtype": "aviso", "message": "texto solto"}))
print("linha que não é JSON")
print(json.dumps(["não é objeto"]))
if "cupom" in sys.argv[2] or "Bug" in sys.argv[2]:
    print(json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": "dev-ai-first"}}]}}))
if modo != "sem-resultado":
    print(json.dumps({"type": "result", "subtype": "error_max_turns" if modo == "turnos" else "success", "is_error": modo in ("erro", "turnos"), "result": "Please run /login", "num_turns": 2,
                      "total_cost_usd": 0.5, "modelUsage": {"modelo-x": {"inputTokens": 10, "outputTokens": 5}}}))
'''


class Motor(unittest.TestCase):
    def setUp(self):
        self.pasta = pathlib.Path(tempfile.mkdtemp())
        self.config, binario = self.pasta / "config", self.pasta / "bin"
        (self.config / "skills").mkdir(parents=True)
        binario.mkdir()
        (binario / "claude").write_text(FALSO, encoding="utf-8")
        (binario / "claude").chmod(0o755)
        self.env = mock.patch.dict(os.environ, {"EVALS_CONFIG": str(self.config), "PATH": f"{binario}:{os.environ['PATH']}",
                                                "CLAUDE_EFFORT": "max", "CLAUDECODE": "1"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.pasta)

    def chamadas(self):
        return [json.loads(l) for l in (self.config / "chamadas.jsonl").read_text(encoding="utf-8").splitlines()]

    def rodar(self, **extra):
        args = types.SimpleNamespace(**{"skill": "dev-ai-first", "saida": self.pasta / "saida", "versoes": "base=HEAD,nova=.", "sem": False,
                                        "casos": "entregar-bug", "execucoes": 3, "modelo": "m", "paralelo": 2, "so_conferir": False, **extra})
        with contextlib.redirect_stdout(io.StringIO()) as saida, contextlib.redirect_stderr(io.StringIO()):
            rodar.executar(args)
        return saida.getvalue(), json.loads((self.pasta / "saida" / "benchmark.json").read_text(encoding="utf-8"))

    def test_ambiente_isolado_versoes_alternadas_e_config_devolvida(self):
        antigo = self.config / "skills" / "dev-ai-first"
        antigo.symlink_to("/alguma/skill")
        texto, bench = self.rodar()
        chamadas = self.chamadas()
        self.assertEqual([c["extras"] for c in chamadas], [[]] * 6)
        self.assertEqual([pathlib.Path(c["skill"]).parent.name for c in chamadas], ["base", "nova", "nova", "base", "base", "nova"])
        self.assertEqual(os.readlink(antigo), "/alguma/skill")
        self.assertEqual(sorted(p.name for p in self.config.iterdir()), ["chamadas.jsonl", "skills"])
        self.assertEqual(bench["modelos_usados"], ["modelo-x"])
        self.assertEqual(bench["custo_total_usd"], 3.0)
        self.assertEqual(bench["veredito"], "aceita")
        self.assertIn("| base | 3 | 0 |", texto)
        self.assertTrue(bench["versoes"]["base"]["versao"])

    def test_braco_sem_nao_tem_skill_nem_comando(self):
        _, bench = self.rodar(versoes="nova=.", sem=True)
        com, *_, sem = sorted(self.chamadas(), key=lambda c: c["skill"] is None)
        self.assertTrue(com["prompt"].startswith("/dev-ai-first "))
        self.assertIsNone(sem["skill"])
        self.assertFalse(sem["prompt"].startswith("/"))
        self.assertIn("sem referência", bench["veredito"])

    def test_execucao_invalida_nao_entra_na_media_e_impede_o_veredito(self):
        for modo, motivo in (("erro", "Please run /login"), ("mcp", "não isolado: pessoal"), ("plugin", "não isolado: ponytail"), ("sem-resultado", "sem resultado")):
            with self.subTest(modo):
                (self.config / "modo").write_text(modo, encoding="utf-8")
                texto, bench = self.rodar()
                self.assertEqual(bench["bracos"]["nova"], {"execucoes": 0, "invalidas": 3, "acerto": None, "custo_usd": None, "tokens": None, "segundos": None})
                self.assertIn("inconclusivo", bench["veredito"])
                self.assertIn(motivo, texto)

    def test_menos_de_tres_execucoes_nao_decide(self):
        self.assertIn("menos de 3", self.rodar(execucoes=2)[1]["veredito"])

    def test_config_volta_mesmo_com_falha_e_trava_segunda_avaliacao(self):
        antigo = self.config / "skills" / "dev-ai-first"
        antigo.symlink_to("/alguma/skill")
        with mock.patch.object(rodar.comum, "chamar", side_effect=RuntimeError("caiu")), self.assertRaises(RuntimeError):
            self.rodar()
        self.assertEqual(os.readlink(antigo), "/alguma/skill")
        with comum.reservar_config(), self.assertRaisesRegex(comum.ErroDeUso, "outra avaliação"):
            self.rodar()

    def test_saida_invalida(self):
        with self.assertRaisesRegex(comum.ErroDeUso, "fora do repositório"):
            comum.conferir_saida(RAIZ / "x")
        (self.pasta / "AGENTS.md").write_text("x", encoding="utf-8")
        with self.assertRaisesRegex(comum.ErroDeUso, "seria lido pelo agente"):
            comum.conferir_saida(self.pasta / "saida")

    def test_versoes(self):
        self.assertEqual(comum.ler_versoes("base=origin/main,nova=."), {"base": "origin/main", "nova": "."})
        for ruim in ("base", "sem=.", "a=.,a=HEAD", "a/b=."):
            with self.assertRaises(comum.ErroDeUso, msg=ruim):
                comum.ler_versoes(ruim)
        with self.assertRaisesRegex(comum.ErroDeUso, "versão x"):
            comum.preparar_versoes("dev-ai-first", {"x": "ref-que-nao-existe"}, self.pasta)

    def test_veredito(self):
        r = lambda acerto, custo, invalidas=0: {"execucoes": 3, "invalidas": invalidas, "acerto": acerto, "custo_usd": custo}
        self.assertEqual(rodar.veredito(r(1, 1), r(1, 1.1)), "aceita")
        self.assertIn("exceção", rodar.veredito(r(1, 1), r(1, 1.11)))
        self.assertIn("reprova", rodar.veredito(r(1, 1), r(0.9, 0.5)))
        self.assertIn("inconclusivo", rodar.veredito(r(1, 1), r(1, 1, invalidas=1)))

    def test_ativacao_conta_a_skill_e_recusa_execucao_invalida(self):
        args = types.SimpleNamespace(skill="dev-ai-first", saida=self.pasta / "at", versoes="nova=.", repeticoes=1, modelo="m", paralelo=4)
        with contextlib.redirect_stdout(io.StringIO()):
            ativacao.executar(args)
        r = json.loads((self.pasta / "at" / "ativacao.json").read_text(encoding="utf-8"))["resultado"]["nova"]["pedidos"]
        taxa = {p["texto"]: p["taxa"] for p in r}
        self.assertEqual(taxa["tem um bug: o total do carrinho fica negativo com cupom, corrige"], 1.0)
        self.assertEqual(taxa["make this repo agent-ready"], 0.0)
        (self.config / "modo").write_text("turnos", encoding="utf-8")  # parar no limite de turnos é o normal na ativação
        with contextlib.redirect_stdout(io.StringIO()):
            ativacao.executar(args)
        (self.config / "modo").write_text("erro", encoding="utf-8")
        with self.assertRaisesRegex(ativacao.comum.ErroDeUso, "inválidas"):
            ativacao.executar(args)


if __name__ == "__main__":
    unittest.main()
