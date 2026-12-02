"""Testes de scripts/nota.py, sem rede."""
import hashlib
import importlib.util
import pathlib
import shutil
import tempfile
import unittest
from unittest import mock

_spec = importlib.util.spec_from_file_location("nota", pathlib.Path(__file__).resolve().parents[2] / "scripts" / "nota.py")
nota = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nota)


class Nota(unittest.TestCase):
    def setUp(self):
        self.pasta = pathlib.Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.pasta)

    def baixar(self, dados: bytes):
        resposta = mock.MagicMock()
        resposta.__enter__.return_value.read.return_value = dados
        return mock.patch.object(nota.urllib.request, "urlopen", return_value=resposta)

    def test_hash_errado_nao_grava_nem_devolve(self):
        with self.baixar(b"outra coisa"), self.assertRaises(SystemExit) as erro:
            nota.obter(self.pasta)
        self.assertIn("não confere", str(erro.exception))
        self.assertEqual(list(self.pasta.iterdir()), [])

    def test_baixa_uma_vez_e_refaz_se_o_guardado_mudou(self):
        bom = b"print('ok')"
        with mock.patch.object(nota, "SHA256", hashlib.sha256(bom).hexdigest()), self.baixar(bom) as rede:
            arquivo = nota.obter(self.pasta)
            nota.obter(self.pasta)
            self.assertEqual(rede.call_count, 1)
            arquivo.write_bytes(b"adulterado")
            self.assertEqual(nota.obter(self.pasta).read_bytes(), bom)
            self.assertEqual(rede.call_count, 2)

    def test_sem_rede_explica(self):
        with mock.patch.object(nota.urllib.request, "urlopen", side_effect=OSError("sem rede")), self.assertRaises(SystemExit) as erro:
            nota.obter(self.pasta)
        self.assertIn("sem rede", str(erro.exception))
