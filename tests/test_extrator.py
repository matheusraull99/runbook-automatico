# -*- coding: utf-8 -*-
"""Testes da extracao por analise estatica."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from runbook.extrator import extrair, secoes_docstring  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROBOS = os.path.join(RAIZ, "robos")


def escrever(fonte):
    """Grava um modulo temporario e devolve o caminho."""
    pasta = tempfile.mkdtemp()
    caminho = os.path.join(pasta, "robo_teste.py")
    with open(caminho, "w", encoding="utf-8") as arq:
        arq.write(fonte)
    return caminho


class TestAmbienteECli(unittest.TestCase):
    def test_env_obrigatoria_e_opcional(self):
        fatos = extrair(escrever(
            "import os\n"
            "A = os.environ['OBRIGATORIA']\n"
            "B = os.getenv('COM_PADRAO', 'x')\n"
            "C = os.getenv('SEM_PADRAO')\n"))
        mapa = {v["nome"]: v["obrigatorio"] for v in fatos["env"]}
        self.assertTrue(mapa["OBRIGATORIA"])
        self.assertFalse(mapa["COM_PADRAO"])
        self.assertTrue(mapa["SEM_PADRAO"])

    def test_argumentos_de_cli(self):
        fatos = extrair(os.path.join(ROBOS, "robo_conciliacao.py"))
        mapa = {a["nome"]: a for a in fatos["cli"]}
        self.assertTrue(mapa["--data"]["obrigatorio"])
        self.assertFalse(mapa["--extrato"]["obrigatorio"])
        self.assertEqual(mapa["--extrato"]["padrao"], "entradas/extrato.csv")

    def test_ponto_de_entrada(self):
        fatos = extrair(os.path.join(ROBOS, "robo_nfe_download.py"))
        self.assertEqual(fatos["entrada"], "main")
        self.assertTrue(fatos["guardado_por_main"])


class TestArquivosEEndpoints(unittest.TestCase):
    def test_modos_de_arquivo(self):
        fatos = extrair(escrever(
            "def f():\n"
            "    open('le.csv')\n"
            "    open('escreve.json', 'w')\n"
            "    open('acumula.log', 'a')\n"))
        acoes = {a["caminho"]: a["acao"] for a in fatos["arquivos"]}
        self.assertEqual(acoes["le.csv"], "leitura")
        self.assertEqual(acoes["escreve.json"], "escrita")
        self.assertEqual(acoes["acumula.log"], "append")

    def test_metodo_do_endpoint(self):
        fatos = extrair(os.path.join(ROBOS, "robo_faturamento.py"))
        mapa = {e["url"]: e["metodo"] for e in fatos["endpoints"]}
        self.assertEqual(mapa["https://faturamento.exemplo/api/v1/emitir"], "POST")

    def test_url_concatenada_vira_endpoint(self):
        fatos = extrair(os.path.join(ROBOS, "robo_conciliacao.py"))
        urls = [e["url"] for e in fatos["endpoints"]]
        self.assertTrue(any(u.startswith("https://erp.interno.exemplo") for u in urls))


class TestEfeitosColaterais(unittest.TestCase):
    def test_efeitos_do_robo_de_faturamento(self):
        fatos = extrair(os.path.join(ROBOS, "robo_faturamento.py"))
        tipos = {e["tipo"] for e in fatos["efeitos"]}
        self.assertEqual(tipos, {"banco", "email", "api", "arquivo"})

    def test_robo_sem_efeito_externo(self):
        fatos = extrair(escrever("def soma(a, b):\n    return a + b\n"))
        self.assertEqual(fatos["efeitos"], [])


class TestExcecoes(unittest.TestCase):
    def test_secoes_da_docstring(self):
        acoes, depende = secoes_docstring(
            "Resumo.\n\nFalhas:\n    ErroX: fazer isso\n        e mais aquilo.\n"
            "    ErroY: fazer outra coisa\n\nDepende de: robo_a, robo_b\n")
        self.assertEqual(acoes["ErroX"], "fazer isso e mais aquilo.")
        self.assertEqual(acoes["ErroY"], "fazer outra coisa")
        self.assertEqual(depende, ["robo_a", "robo_b"])

    def test_lacuna_de_excecao_sem_acao(self):
        fatos = extrair(os.path.join(ROBOS, "robo_faturamento.py"))
        self.assertIn("FaturamentoBloqueado", fatos["lacunas"])
        self.assertEqual(len(fatos["lacunas"]), len(fatos["excecoes"]))

    def test_anotacoes_fecham_a_lacuna(self):
        caminho = os.path.join(ROBOS, "robo_nfe_download.py")
        sem = extrair(caminho)
        self.assertIn("CertificadoVencido", sem["lacunas"])
        com = extrair(caminho, {"robo_nfe_download": {
            "excecoes": {"CertificadoVencido": "renovar o certificado"}}})
        self.assertEqual(com["lacunas"], [])

    def test_excecoes_definidas_no_modulo(self):
        fatos = extrair(os.path.join(ROBOS, "robo_conciliacao.py"))
        self.assertEqual(fatos["excecoes_definidas"],
                         ["ExtratoIndisponivel", "SaldoDivergente"])


class TestDependencias(unittest.TestCase):
    def test_depende_de_lido_da_docstring(self):
        fatos = extrair(os.path.join(ROBOS, "robo_conciliacao.py"))
        self.assertEqual(fatos["depende_de"], ["robo_nfe_download"])


if __name__ == "__main__":
    unittest.main()
