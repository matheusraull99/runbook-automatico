# -*- coding: utf-8 -*-
"""Testes da classificacao 'e seguro rodar de novo?'."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from runbook.extrator import extrair  # noqa: E402
from tests.test_extrator import ROBOS, escrever  # noqa: E402


class TestClassificacao(unittest.TestCase):
    def test_seguro_com_upsert_e_chave(self):
        fatos = extrair(os.path.join(ROBOS, "robo_conciliacao.py"))
        self.assertEqual(fatos["idempotencia"]["veredito"], "seguro")
        self.assertTrue(any("chave de idempotencia" in i
                            for i in fatos["idempotencia"]["indicios"]))

    def test_inseguro_com_email_e_insert_simples(self):
        fatos = extrair(os.path.join(ROBOS, "robo_faturamento.py"))
        idem = fatos["idempotencia"]
        self.assertEqual(idem["veredito"], "inseguro")
        self.assertTrue(any("e-mail" in c for c in idem["contraindicios"]))
        self.assertTrue(any("INSERT sem" in c for c in idem["contraindicios"]))

    def test_indeterminado_quando_indicios_se_contradizem(self):
        fatos = extrair(os.path.join(ROBOS, "robo_nfe_download.py"))
        idem = fatos["idempotencia"]
        self.assertEqual(idem["veredito"], "indeterminado")
        self.assertTrue(idem["indicios"])
        self.assertTrue(idem["contraindicios"])

    def test_indeterminado_quando_nao_ha_nada_para_ler(self):
        fatos = extrair(escrever("def calcular(x):\n    return x * 2\n"))
        idem = fatos["idempotencia"]
        self.assertEqual(idem["veredito"], "indeterminado")
        self.assertEqual(idem["indicios"], [])
        self.assertEqual(idem["contraindicios"], [])

    def test_login_nao_conta_como_escrita_externa(self):
        fonte = ("import urllib.request\n"
                 "def entrar():\n"
                 "    p = urllib.request.Request('https://x.exemplo/login',"
                 " data=b'a', method='POST')\n"
                 "    urllib.request.urlopen(p)\n")
        idem = extrair(escrever(fonte))["idempotencia"]
        self.assertNotEqual(idem["veredito"], "inseguro")

    def test_post_de_negocio_sem_chave_e_inseguro(self):
        fonte = ("import urllib.request\n"
                 "def emitir():\n"
                 "    p = urllib.request.Request('https://x.exemplo/api/emitir',"
                 " data=b'a', method='POST')\n"
                 "    urllib.request.urlopen(p)\n")
        idem = extrair(escrever(fonte))["idempotencia"]
        self.assertEqual(idem["veredito"], "inseguro")


if __name__ == "__main__":
    unittest.main()
