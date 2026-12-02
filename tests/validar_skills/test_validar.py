"""Testes do validador de skills (scripts/validar-skills.py)."""
import pathlib
import shutil
import subprocess
import tempfile
import unittest

VALIDADOR = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "validar-skills.py"


class ValidarSkills(unittest.TestCase):
    def setUp(self):
        self.raiz = pathlib.Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.raiz)

    def skill(self, pasta: str, frontmatter: str, corpo: str = "# Skill\n") -> None:
        destino = self.raiz / pasta
        destino.mkdir(parents=True)
        (destino / "SKILL.md").write_text(f"---\n{frontmatter}\n---\n{corpo}", encoding="utf-8")

    def validar(self) -> subprocess.CompletedProcess:
        return subprocess.run(["python3", "-I", str(VALIDADOR), str(self.raiz)], capture_output=True, text=True)

    def test_skill_valida_com_metadata(self):
        self.skill("boa-skill", 'name: boa-skill\ndescription: Faz algo. Use quando X. Não use para Y.\nmetadata:\n  version: "1.0.0"')
        self.assertEqual(self.validar().returncode, 0)

    def test_valor_sem_aspas_com_dois_pontos_quebra_o_yaml(self):
        self.skill("boa-skill", "name: boa-skill\ndescription: Conduz a demanda: entender, planejar.")
        resultado = self.validar()
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("linha 3, campo 'description'", resultado.stdout)

    def test_valor_entre_aspas_simples_com_dois_pontos_e_valido(self):
        self.skill("boa-skill", "name: boa-skill\ndescription: 'Conduz a demanda: entender, planejar. It''s ok. Use quando X. Não use para Y.'")
        self.assertEqual(self.validar().returncode, 0, self.validar().stdout)

    def test_skills_do_repositorio_sao_yaml_valido_para_parser_estrito(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML não instalado")
        for arquivo in (VALIDADOR.parents[1] / "skills").glob("*/SKILL.md"):
            texto = arquivo.read_text(encoding="utf-8")
            dados = yaml.safe_load(texto.split("---\n")[1])
            self.assertIsInstance(dados.get("description"), str, arquivo)

    def test_name_diferente_da_pasta(self):
        self.skill("pasta", "name: outro-nome\ndescription: x")
        resultado = self.validar()
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("difere da pasta", resultado.stdout)

    def test_name_com_hifen_duplo_ou_maiuscula(self):
        self.skill("a--b", "name: a--b\ndescription: x")
        self.skill("Maiuscula", "name: Maiuscula\ndescription: x")
        self.assertEqual(self.validar().stdout.count("inválido"), 2)

    def test_description_longa_demais(self):
        self.skill("longa", "name: longa\ndescription: " + "x" * 1025)
        self.assertIn("1025 caracteres", self.validar().stdout)

    def test_corpo_acima_500_linhas(self):
        self.skill("grande", "name: grande\ndescription: x", "linha\n" * 501)
        self.assertIn("501 linhas", self.validar().stdout)

    def test_campo_fora_da_especificacao(self):
        self.skill("extra", "name: extra\ndescription: x\nversion: 1")
        self.assertIn("campo 'version'", self.validar().stdout)

    BOA = "Faz algo. Use quando X. Não use para Y."

    def com_descricao(self, descricao: str) -> str:
        self.skill("s", f"name: s\ndescription: {descricao}")
        saida = self.validar().stdout
        shutil.rmtree(self.raiz / "s")
        return saida

    def test_description_exige_gatilho_e_escopo_negativo(self):
        self.assertIn("erros: 0", self.com_descricao(self.BOA))
        self.assertIn("erros: 0", self.com_descricao("Does X. Use when Y. Do NOT use for Z."))
        self.assertIn("erros: 0", self.com_descricao("Faz X. Use para Y. Nao use em Z."))
        self.assertIn("sem gatilho", self.com_descricao("Faz algo. Não use para Y."))
        self.assertIn("sem escopo negativo", self.com_descricao("Faz algo. Use quando X."))

    def test_description_sem_colchete_angular(self):
        self.assertIn("'<' ou '>'", self.com_descricao("Faz <x>. Use quando X. Não use para Y."))

    def test_nome_reservado(self):
        for nome in ("claude-x", "minha-anthropic"):
            self.skill(nome, f"name: {nome}\ndescription: {self.BOA}")
        self.assertEqual(self.validar().stdout.count("nome reservado"), 2)

    def test_readme_dentro_da_skill(self):
        self.skill("s", f"name: s\ndescription: {self.BOA}")
        (self.raiz / "s" / "README.md").write_text("x", encoding="utf-8")
        self.assertIn("README.md dentro da skill", self.validar().stdout)

    def test_caminho_citado_que_nao_existe_e_referencia_nao_citada(self):
        corpo = "`scripts/a.sh` `references/<nome>.md` `scripts/...` `assets/*` [b](references/b.md) `<pasta>/scripts/z.sh`\n"
        self.skill("s", f"name: s\ndescription: {self.BOA}", corpo)
        ref = self.raiz / "s" / "references"
        ref.mkdir()
        (ref / "b.md").write_text("x", encoding="utf-8")
        (ref / "orfa.md").write_text("x", encoding="utf-8")
        saida = self.validar().stdout
        self.assertIn("'scripts/a.sh' não existe", saida)
        self.assertIn("references/orfa.md não é citada", saida)
        self.assertIn("erros: 2", saida)

    def test_skill_do_repositorio_exige_evals(self):
        raiz = self.raiz / "repo"
        (raiz / "evals" / "s").mkdir(parents=True)
        destino = raiz / "skills" / "s"
        destino.mkdir(parents=True)
        (destino / "SKILL.md").write_text(f"---\nname: s\ndescription: {self.BOA}\n---\n# S\n", encoding="utf-8")
        rodar = lambda: subprocess.run(["python3", "-I", str(VALIDADOR), str(raiz / "skills")], capture_output=True, text=True).stdout
        (raiz / "CHANGELOG.md").write_text("# Changelog\n\n## s\n\n### [1.0.0] - 2026-01-01\n", encoding="utf-8")
        for arquivo in ("evals.json", "assercoes.py", "ativacao.json"):
            self.assertIn(f"falta evals/s/{arquivo}", rodar())
            (raiz / "evals" / "s" / arquivo).write_text("{}", encoding="utf-8")
        self.assertIn("erros: 0", rodar())

    def test_versao_da_skill_precisa_estar_no_changelog(self):
        raiz = self.raiz / "repo"
        for arquivo in ("evals.json", "assercoes.py", "ativacao.json"):
            (raiz / "evals" / "s").mkdir(parents=True, exist_ok=True)
            (raiz / "evals" / "s" / arquivo).write_text("{}", encoding="utf-8")
        destino = raiz / "skills" / "s"
        destino.mkdir(parents=True)
        (destino / "SKILL.md").write_text(
            f'---\nname: s\ndescription: {self.BOA}\nmetadata:\n  version: "1.1.0"\n---\n# S\n', encoding="utf-8")
        rodar = lambda: subprocess.run(["python3", "-I", str(VALIDADOR), str(raiz / "skills")], capture_output=True, text=True).stdout
        self.assertIn("falta CHANGELOG.md", rodar())
        changelog = raiz / "CHANGELOG.md"
        # a versão em outra skill, ou só citada no texto, não conta
        changelog.write_text("# Changelog\n\n## s\n\n### [1.0.0] - 2026-01-01\n- veio antes da 1.1.0\n\n## outra\n\n### [1.1.0] - 2026-01-02\n", encoding="utf-8")
        self.assertIn("versão 1.1.0 de s fora do CHANGELOG.md", rodar())
        changelog.write_text("# Changelog\n\n## s\n\n### [1.1.0] - 2026-01-02\n\n### [1.0.0] - 2026-01-01\n", encoding="utf-8")
        self.assertIn("erros: 0", rodar())


if __name__ == "__main__":
    unittest.main()
