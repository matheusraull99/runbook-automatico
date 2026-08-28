# -*- coding: utf-8 -*-
"""Testes da geracao (Markdown/HTML) e do `--verificar`."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from runbook.cli import main as cli_main  # noqa: E402
from runbook.extrator import extrair  # noqa: E402
from runbook.gerador import impressao, ordem_execucao, para_html, para_markdown  # noqa: E402
from runbook.verificador import comparar, verificar  # noqa: E402
from tests.test_extrator import ROBOS  # noqa: E402


class TestMarkdownEHtml(unittest.TestCase):
    def test_markdown_marca_a_lacuna(self):
        texto = para_markdown(extrair(os.path.join(ROBOS, "robo_faturamento.py")))
        self.assertIn("SEM ACAO DOCUMENTADA", texto)
        self.assertIn("INSEGURO rodar de novo", texto)

    def test_markdown_traz_acao_documentada(self):
        texto = para_markdown(extrair(os.path.join(ROBOS, "robo_conciliacao.py")))
        self.assertIn("abrir chamado para o financeiro", texto)
        self.assertNotIn("SEM ACAO DOCUMENTADA", texto)

    def test_impressao_digital_e_estavel(self):
        fatos = extrair(os.path.join(ROBOS, "robo_conciliacao.py"))
        self.assertEqual(impressao(fatos), impressao(dict(fatos)))

    def test_html_e_autocontido(self):
        lista = [extrair(os.path.join(ROBOS, n)) for n in sorted(os.listdir(ROBOS))
                 if n.endswith(".py")]
        pagina = para_html(lista)
        self.assertIn("<style>", pagina)
        self.assertNotIn("<script src=", pagina)
        self.assertNotIn("cdn.", pagina)

    def test_ordem_respeita_dependencia(self):
        lista = [extrair(os.path.join(ROBOS, n)) for n in sorted(os.listdir(ROBOS))
                 if n.endswith(".py")]
        ordem = ordem_execucao(lista)
        self.assertLess(ordem.index("robo_nfe_download"), ordem.index("robo_conciliacao"))


class TestVerificar(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.robos = os.path.join(self.pasta, "robos")
        shutil.copytree(ROBOS, self.robos)
        self.saida = os.path.join(self.pasta, "saidas")
        cli_main(["gerar", "--robos", self.robos, "--saida", self.saida,
                  "--anotacoes", "nao-existe.json"])

    def tearDown(self):
        shutil.rmtree(self.pasta, ignore_errors=True)

    def _md(self, modulo):
        return os.path.join(self.saida, "RUNBOOK-{}.md".format(modulo))

    def _robo(self, modulo):
        return os.path.join(self.robos, modulo + ".py")

    def test_runbook_recem_gerado_esta_em_dia(self):
        res = verificar(self._robo("robo_conciliacao"), self._md("robo_conciliacao"))
        self.assertTrue(res["atualizado"], res)

    def test_detecta_variavel_de_ambiente_nova(self):
        with open(self._robo("robo_conciliacao"), "a", encoding="utf-8") as arq:
            arq.write("\nNOVO = os.environ['CONCILIACAO_ALERTA_URL']\n")
        res = verificar(self._robo("robo_conciliacao"), self._md("robo_conciliacao"))
        self.assertFalse(res["atualizado"])
        self.assertTrue(any("CONCILIACAO_ALERTA_URL" in d for d in res["diferencas"]))

    def test_detecta_excecao_nova_como_diferenca(self):
        with open(self._robo("robo_nfe_download"), "a", encoding="utf-8") as arq:
            arq.write("\n\ndef limpar():\n    raise PermissionError('sem acesso')\n")
        res = verificar(self._robo("robo_nfe_download"), self._md("robo_nfe_download"))
        self.assertFalse(res["atualizado"])
        self.assertTrue(any("PermissionError" in d for d in res["diferencas"]))

    def test_runbook_inexistente_reprova(self):
        os.remove(self._md("robo_faturamento"))
        res = verificar(self._robo("robo_faturamento"), self._md("robo_faturamento"))
        self.assertFalse(res["atualizado"])
        self.assertEqual(res["motivo"], "runbook inexistente")

    def test_runbook_editado_a_mao_reprova(self):
        with open(self._md("robo_faturamento"), "w", encoding="utf-8") as arq:
            arq.write("# Runbook escrito a mao\n")
        res = verificar(self._robo("robo_faturamento"), self._md("robo_faturamento"))
        self.assertFalse(res["atualizado"])
        self.assertIn("impressao digital", res["motivo"])

    def test_cli_verificar_devolve_1_apos_mudanca(self):
        self.assertEqual(cli_main(["--robos", self.robos, "--saida", self.saida,
                                   "--anotacoes", "nao-existe.json", "--verificar"]), 0)
        with open(self._robo("robo_faturamento"), "a", encoding="utf-8") as arq:
            arq.write("\nOUTRA = os.environ['FATURAMENTO_WEBHOOK']\n")
        self.assertEqual(cli_main(["--robos", self.robos, "--saida", self.saida,
                                   "--anotacoes", "nao-existe.json", "--verificar"]), 1)

    def test_comparar_descreve_o_veredito_que_mudou(self):
        antes = extrair(self._robo("robo_conciliacao"))
        depois = dict(antes)
        depois["idempotencia"] = dict(antes["idempotencia"], veredito="inseguro")
        difs = comparar(antes, depois)
        self.assertIn("veredito de idempotencia: seguro -> inseguro", difs)

    def test_cli_gerar_escreve_markdown_e_html(self):
        self.assertTrue(os.path.exists(os.path.join(self.saida, "runbook.html")))
        self.assertEqual(len([n for n in os.listdir(self.saida)
                              if n.endswith(".md")]), 3)


if __name__ == "__main__":
    unittest.main()
