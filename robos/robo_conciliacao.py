# -*- coding: utf-8 -*-
"""Concilia o extrato bancario do dia contra os lancamentos do ERP.

Roda todo dia util as 03:10 pela agenda do servidor. Le o extrato ja baixado
pelo robo de extrato, casa cada lancamento pela chave de idempotencia
(conta + data + documento) e grava o resultado na base de conciliacao.

Falhas:
    ExtratoIndisponivel: o robo de extrato ainda nao terminou. Conferir a
        execucao anterior e reprocessar depois que o arquivo do dia existir.
    SaldoDivergente: divergencia acima da tolerancia. NAO reprocessar as cegas:
        abrir chamado para o financeiro e conferir o extrato manualmente.
    ValueError: arquivo de extrato corrompido. Baixar o extrato de novo.

Depende de: robo_nfe_download
"""
import csv
import json
import os
import sqlite3
import urllib.request

TOLERANCIA = 0.05


class ExtratoIndisponivel(RuntimeError):
    """O arquivo de extrato do dia ainda nao existe."""


class SaldoDivergente(RuntimeError):
    """Saldo do extrato diferente do saldo do ERP."""


def _conexao():
    return sqlite3.connect(os.environ["CONCILIACAO_DB"])


def carregar_extrato(caminho):
    """Le o CSV do extrato ja baixado."""
    if not os.path.exists(caminho):
        raise ExtratoIndisponivel(caminho)
    with open(caminho, "r", encoding="utf-8") as arq:
        linhas = list(csv.DictReader(arq))
    if not linhas:
        raise ValueError("extrato vazio ou corrompido")
    return linhas


def buscar_lancamentos_erp(data):
    """Consulta os lancamentos do ERP do dia."""
    url = "https://erp.interno.exemplo/api/v2/lancamentos?data=" + data
    requisicao = urllib.request.Request(url)
    requisicao.add_header("Authorization", os.environ["ERP_TOKEN"])
    with urllib.request.urlopen(requisicao) as resposta:
        return json.loads(resposta.read())


def chave_idempotencia(lancamento):
    """Chave estavel do lancamento: conta + data + documento."""
    return "{}|{}|{}".format(
        lancamento["conta"], lancamento["data"], lancamento["documento"]
    )


def gravar(con, casados):
    """Grava os pares conciliados de forma idempotente (upsert pela chave)."""
    con.execute(
        "CREATE TABLE IF NOT EXISTS conciliacao ("
        " chave TEXT PRIMARY KEY, valor REAL, situacao TEXT)"
    )
    for par in casados:
        con.execute(
            "INSERT INTO conciliacao (chave, valor, situacao) VALUES (?, ?, ?) "
            "ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor, "
            "situacao=excluded.situacao",
            (par["chave"], par["valor"], par["situacao"]),
        )
    con.commit()


def conciliar(data, caminho_extrato):
    """Casa extrato e ERP e devolve os pares conciliados."""
    extrato = carregar_extrato(caminho_extrato)
    erp = buscar_lancamentos_erp(data)
    indice = {chave_idempotencia(item): item for item in erp}
    casados = []
    soma_extrato = 0.0
    for linha in extrato:
        soma_extrato += float(linha["valor"])
        chave = chave_idempotencia(linha)
        situacao = "conciliado" if chave in indice else "sem_par"
        casados.append(
            {"chave": chave, "valor": float(linha["valor"]), "situacao": situacao}
        )
    soma_erp = sum(float(item["valor"]) for item in erp)
    if abs(soma_extrato - soma_erp) > TOLERANCIA:
        raise SaldoDivergente("{:.2f} vs {:.2f}".format(soma_extrato, soma_erp))
    return casados


def escrever_relatorio(casados, destino):
    """Escreve o relatorio do dia (sobrescreve o arquivo do proprio dia)."""
    with open(destino, "w", encoding="utf-8") as arq:
        json.dump(casados, arq, ensure_ascii=False, indent=2)


def main():
    """Ponto de entrada do robo."""
    import argparse

    parser = argparse.ArgumentParser(description="Concilia extrato x ERP")
    parser.add_argument("--data", required=True, help="data no formato AAAA-MM-DD")
    parser.add_argument("--extrato", default="entradas/extrato.csv",
                        help="CSV do extrato do dia")
    parser.add_argument("--relatorio", default="saidas/conciliacao.json",
                        help="arquivo de relatorio")
    args = parser.parse_args()
    casados = conciliar(args.data, args.extrato)
    con = _conexao()
    gravar(con, casados)
    escrever_relatorio(casados, args.relatorio)
    return len(casados)


if __name__ == "__main__":
    main()
