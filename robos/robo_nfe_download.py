# -*- coding: utf-8 -*-
"""Baixa os XMLs de NF-e do portal e guarda na pasta de entrada.

Falhas:
    PortalIndisponivel: portal fora do ar. Esperar 30 minutos e rodar de novo.
"""
import os
import urllib.request


class PortalIndisponivel(RuntimeError):
    """O portal nao respondeu."""


class CertificadoVencido(RuntimeError):
    """O certificado A1 do portal venceu."""


def autenticar():
    """Autentica no portal com o certificado configurado."""
    certificado = os.environ["NFE_CERTIFICADO"]
    senha = os.getenv("NFE_SENHA", "")
    if not os.path.exists(certificado):
        raise CertificadoVencido(certificado)
    dados = ("cert=" + certificado + "&senha=" + senha).encode("utf-8")
    pedido = urllib.request.Request(
        "https://portal.nfe.exemplo/login", data=dados, method="POST"
    )
    with urllib.request.urlopen(pedido) as resposta:
        if resposta.status != 200:
            raise PortalIndisponivel(resposta.status)
        return resposta.read()


def listar_chaves(competencia):
    """Lista as chaves de NF-e da competencia."""
    url = "https://portal.nfe.exemplo/api/notas?competencia=" + competencia
    with urllib.request.urlopen(url) as resposta:
        return resposta.read().decode("utf-8").split()


def baixar(chave, pasta):
    """Baixa um XML. Pula o download se o arquivo ja existe."""
    destino = os.path.join(pasta, chave + ".xml")
    if os.path.exists(destino):
        return destino
    url = "https://portal.nfe.exemplo/api/xml/" + chave
    with urllib.request.urlopen(url) as resposta:
        conteudo = resposta.read()
    with open(destino, "wb") as arq:
        arq.write(conteudo)
    return destino


def registrar_log(chave, pasta):
    """Anota a chave baixada no log em modo append."""
    with open(os.path.join(pasta, "baixados.log"), "a", encoding="utf-8") as arq:
        arq.write(chave + "\n")


def main():
    """Ponto de entrada do robo."""
    import argparse

    parser = argparse.ArgumentParser(description="Baixa XMLs de NF-e")
    parser.add_argument("--competencia", required=True, help="AAAA-MM")
    parser.add_argument("--pasta", default="entradas/nfe", help="pasta de destino")
    args = parser.parse_args()
    autenticar()
    baixadas = 0
    for chave in listar_chaves(args.competencia):
        baixar(chave, args.pasta)
        registrar_log(chave, args.pasta)
        baixadas += 1
    if baixadas == 0:
        raise PortalIndisponivel("nenhuma nota retornada")
    return baixadas


if __name__ == "__main__":
    main()
