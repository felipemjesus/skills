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
    print(json.dumps({"type": "result", "subtype": "error_max_turns" if modo == "turnos" else "success", "is_error": modo in ("erro", "turnos", "cota"), "result": "Your workspace is out of credits" if modo == "cota" else "Please run /login", "num_turns": 2,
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

    def test_cota_esgotada_para_e_retomar_refaz_so_o_que_falta(self):
        (self.config / "modo").write_text("cota", encoding="utf-8")
        texto, bench = self.rodar(paralelo=1)
        self.assertEqual(len(self.chamadas()), 1)  # a primeira bateu na cota; as outras cinco nem chamaram o agente
        self.assertIn("não rodaram (5)", texto)
        self.assertIn("--retomar", texto)
        self.assertTrue(bench["veredito"].startswith("inconclusivo"))
        (self.config / "modo").unlink()
        _, bench = self.rodar(paralelo=1, retomar=True)
        self.assertEqual(len(self.chamadas()), 7)  # refez a inválida e as cinco que faltavam
        self.assertEqual((bench["bracos"]["base"]["execucoes"], bench["bracos"]["nova"]["execucoes"]), (3, 3))
        _, bench = self.rodar(paralelo=1, retomar=True)
        self.assertEqual(len(self.chamadas()), 7)  # tudo válido: nada roda de novo
        self.assertEqual(bench["veredito"], "aceita")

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
                self.assertEqual(bench["bracos"]["nova"], {"execucoes": 0, "invalidas": 3, "custo_estimado": False, "acerto": None, "bugs": None, "custo_usd": None, "tokens": None, "segundos": None})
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
        b = lambda bugs: {**r(1, 1), "bugs": bugs}
        self.assertIn("bugs plantados", rodar.veredito(b(0.9), b(0.8)))
        self.assertEqual(rodar.veredito(b(0.8), b(0.9)), "aceita")
        self.assertEqual(rodar.veredito(r(1, 1), b(0.1)), "aceita")  # referência sem a medida: não compara

    def test_caso_com_bugs_conta_os_que_a_suite_pega(self):
        texto, bench = self.rodar(casos="entregar-validade,entregar-bug")
        self.assertIn("| Bugs pegos |", texto)
        self.assertEqual(bench["casos"]["entregar-validade · nova"]["bugs"], 0)  # o agente falso não escreve teste
        self.assertIsNone(bench["casos"]["entregar-bug · nova"]["bugs"])
        r = json.loads((self.pasta / "saida" / "entregar-validade" / "nova" / "exec-1" / "bugs.json").read_text(encoding="utf-8"))
        self.assertEqual((r["pegos"], r["total"]), (0, len(r["escaparam"])))  # nenhum pego: todos os bugs da validade escaparam
        self.assertGreater(r["total"], 0)

    def test_medir_codex_e_agy(self):
        codex = [{"type": "thread.started"}, {"type": "item.completed", "item": {"type": "command_execution", "command": "ls"}},
                 {"type": "turn.completed", "usage": {"input_tokens": 100, "cached_input_tokens": 80, "output_tokens": 10}}]
        m = comum.medir_codex(codex)
        self.assertEqual((m["invalida"], m["tokens"], m["custo_usd"], m["ferramentas"][0]["nome"]), (None, 110, None, "command_execution"))
        self.assertIn("erro do agente", comum.medir_codex([{"type": "turn.failed", "error": {"message": "quota"}}])["invalida"])
        self.assertIn("sem resultado", comum.medir_codex([{"type": "thread.started"}])["invalida"])
        agy = [{"event": "init", "init": {"model": "m-x", "expanded_commands": [{"name": "dev-ai-first", "type": "skill"}]}},
               {"event": "step_update", "step_update": {"state": "DONE", "step_type": "run_command"}},
               {"event": "result", "result": {"status": "SUCCESS", "num_turns": 3, "usage": {"input_tokens": 100, "cache_read_tokens": 380, "output_tokens": 20, "total_tokens": 120}}}]
        m = comum.medir_agy(agy)
        self.assertEqual((m["invalida"], m["tokens"], m["modelos"], m["skills"]), (None, 500, ["m-x"], ["dev-ai-first"]))
        self.assertIn("erro do agente", comum.medir_agy([{"event": "result", "result": {"status": "ERROR"}}])["invalida"])

    def test_custo_estimado_pelo_models_dev(self):
        precos = {"openai": {"models": {"gpt-x": {"cost": {"input": 2, "output": 10, "cache_read": 0.1, "cache_write": 2.5}}}},
                  "google": {"models": {"gemini-y": {"cost": {"input": 1, "output": 5, "cache_read": 0.1}}}}}
        uso = {"entrada": 1_000_000, "cache_leitura": 2_000_000, "cache_gravacao": 0, "saida": 100_000}
        self.assertAlmostEqual(comum.custo_estimado(precos, "codex", "gpt-x", uso), 2 + 0.2 + 1.0)
        self.assertAlmostEqual(comum.custo_estimado(precos, "agy", "gemini-y-medium", uso), 1 + 0.2 + 0.5)  # esforço sai do nome
        self.assertIsNone(comum.custo_estimado(precos, "codex", "fora-da-tabela", uso))
        self.assertIsNone(comum.custo_estimado(precos, "codex", "gpt-x", None))

    def test_codex_com_precos_estima_o_custo(self):
        binario = self.pasta / "bin" / "codex"
        binario.write_text("#!/usr/bin/env python3\nimport json\n"
                           "print(json.dumps({'type': 'thread.started'}))\n"
                           "print(json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 1000000, 'cached_input_tokens': 0, "
                           "'output_tokens': 100000}}))\n", encoding="utf-8")
        binario.chmod(0o755)
        (self.pasta / "home-codex").mkdir()
        precos = self.pasta / "precos.json"
        precos.write_text(json.dumps({"openai": {"models": {"m": {"cost": {"input": 2, "output": 10}}}}}), encoding="utf-8")
        with mock.patch.dict(os.environ, {"EVALS_HOME_CODEX": str(self.pasta / "home-codex")}):
            texto, bench = self.rodar(agente="codex", execucoes=1, versoes="nova=.", precos=precos)
            self.assertAlmostEqual(bench["bracos"]["nova"]["custo_usd"], 3.0)
            self.assertIn("| ~3.000 |", texto)
            self.assertIn("estimado pelo models.dev", texto)
            _, sem_precos = self.rodar(agente="codex", execucoes=1, versoes="nova=.", so_conferir=True)
            self.assertIsNone(sem_precos["bracos"]["nova"]["custo_usd"])

    def test_codex_e_agy_usam_home_falsa_com_a_skill_em_agents(self):
        for agente in ("codex", "agy"):
            with self.subTest(agente), mock.patch.dict(os.environ, {f"EVALS_HOME_{agente.upper()}": str(self.pasta / agente)}):
                (self.pasta / agente).mkdir()
                self.assertEqual(comum.ambiente(agente)["HOME"], str(self.pasta / agente))
                with comum.instalada("dev-ai-first", "/skill/em/teste", agente):
                    self.assertEqual(os.readlink(self.pasta / agente / ".agents" / "skills" / "dev-ai-first"), "/skill/em/teste")
                self.assertFalse(os.path.lexists(self.pasta / agente / ".agents" / "skills" / "dev-ai-first"))
        self.assertEqual(comum.comando("codex", "$x p", "m", [])[:3], ["codex", "exec", "--json"])
        self.assertEqual(comum.comando("codex", "$x p", "m", [])[-1], "$x p")

    def test_esforco_vai_para_cada_agente(self):
        self.assertIn(["--effort", "medium"], [c[i:i + 2] for c in [comum.comando("claude", "p", "m", [], "medium")] for i in range(len(c))])
        self.assertIn("model_reasoning_effort=medium", comum.comando("codex", "p", "m", [], "medium"))
        self.assertIn(["--effort", "medium"], [c[i:i + 2] for c in [comum.comando("agy", "p", "m", [], "medium")] for i in range(len(c))])
        for agente in comum.AGENTES:
            self.assertNotIn("--effort", comum.comando(agente, "p", "m", []))
            self.assertFalse(any("reasoning_effort" in x for x in comum.comando(agente, "p", "m", [])))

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
