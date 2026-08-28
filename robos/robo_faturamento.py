# -*- coding: utf-8 -*-
import os
import smtplib
import sqlite3
import urllib.request
from email.message import EmailMessage


class FaturamentoBloqueado(RuntimeError):
    pass


def carregar_clientes(caminho):
    with open(caminho, "r", encoding="utf-8") as arq:
        return [linha.strip() for linha in arq if linha.strip()]


def emitir(cliente, valor):
    dados = ("cliente=" + cliente + "&valor=" + str(valor)).encode("utf-8")
    pedido = urllib.request.Request(
        "https://faturamento.exemplo/api/v1/emitir", data=dados, method="POST"
    )
    with urllib.request.urlopen(pedido) as resposta:
        if resposta.status >= 500:
            raise RuntimeError("emissor fora do ar")
        if resposta.status == 422:
            raise ValueError(cliente)
        return resposta.read()


def gravar(con, cliente, valor):
    con.execute("CREATE TABLE IF NOT EXISTS faturas (cliente TEXT, valor REAL)")
    con.execute("INSERT INTO faturas (cliente, valor) VALUES (?, ?)", (cliente, valor))
    con.commit()


def avisar(cliente):
    mensagem = EmailMessage()
    mensagem["To"] = cliente
    mensagem["From"] = os.environ["FATURAMENTO_REMETENTE"]
    mensagem["Subject"] = "Sua fatura do mes"
    mensagem.set_content("Segue a fatura do mes.")
    with smtplib.SMTP(os.environ["SMTP_HOST"]) as servidor:
        servidor.send_message(mensagem)


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--competencia", required=True)
    parser.add_argument("--clientes", default="entradas/clientes.txt")
    parser.add_argument("--valor", default="100.0")
    args = parser.parse_args()
    if os.getenv("FATURAMENTO_BLOQUEADO") == "1":
        raise FaturamentoBloqueado(args.competencia)
    con = sqlite3.connect(os.environ["FATURAMENTO_DB"])
    total = 0
    for cliente in carregar_clientes(args.clientes):
        emitir(cliente, args.valor)
        gravar(con, cliente, args.valor)
        avisar(cliente)
        total += 1
    with open("saidas/faturamento.log", "a", encoding="utf-8") as arq:
        arq.write(args.competencia + ";" + str(total) + "\n")
    return total


if __name__ == "__main__":
    main()
