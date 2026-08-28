# -*- coding: utf-8 -*-
"""Linha de comando: `gerar` os runbooks e `--verificar` se estao atualizados."""
import argparse
import glob
import json
import os
import sys

from .extrator import extrair
from .gerador import ordem_execucao, para_html, para_markdown
from .verificador import verificar


def carregar_anotacoes(caminho):
    """Le o arquivo de anotacoes manuais (acoes por excecao, dependencias)."""
    if not caminho or not os.path.exists(caminho):
        return {}
    with open(caminho, "r", encoding="utf-8") as arq:
        return json.load(arq)


def listar_robos(alvo):
    """Aceita um arquivo .py ou uma pasta e devolve a lista de arquivos."""
    if os.path.isdir(alvo):
        return sorted(glob.glob(os.path.join(alvo, "*.py")))
    return [alvo]


def caminho_runbook(pasta_saida, modulo):
    return os.path.join(pasta_saida, "RUNBOOK-{}.md".format(modulo))


def gerar(alvo, saida, anotacoes):
    """Gera o Markdown de cada robo e o HTML consolidado."""
    os.makedirs(saida, exist_ok=True)
    lista = []
    for arquivo in listar_robos(alvo):
        fatos = extrair(arquivo, anotacoes)
        with open(caminho_runbook(saida, fatos["modulo"]), "w", encoding="utf-8") as arq:
            arq.write(para_markdown(fatos))
        lista.append(fatos)
    with open(os.path.join(saida, "runbook.html"), "w", encoding="utf-8") as arq:
        arq.write(para_html(lista))
    return lista


def conferir(alvo, saida, anotacoes):
    """Verifica todos os runbooks; devolve a lista de resultados."""
    return [verificar(arq, caminho_runbook(saida, os.path.splitext(
        os.path.basename(arq))[0]), anotacoes) for arq in listar_robos(alvo)]


def main(argv=None):
    """Ponto de entrada da CLI. Codigo de saida 1 se o runbook esta desatualizado."""
    parser = argparse.ArgumentParser(prog="runbook",
                                     description="Runbook gerado do proprio codigo")
    parser.add_argument("acao", choices=["gerar", "listar"], nargs="?", default="gerar")
    parser.add_argument("--robos", default="robos", help="arquivo .py ou pasta")
    parser.add_argument("--saida", default="saidas", help="pasta de saida")
    parser.add_argument("--anotacoes", default="anotacoes.json",
                        help="acoes manuais por excecao")
    parser.add_argument("--verificar", action="store_true",
                        help="nao escreve nada; falha se o runbook esta desatualizado")
    args = parser.parse_args(argv)
    anotacoes = carregar_anotacoes(args.anotacoes)

    if args.verificar:
        resultados = conferir(args.robos, args.saida, anotacoes)
        desatualizados = [r for r in resultados if not r["atualizado"]]
        for res in resultados:
            if res["atualizado"]:
                print("[OK]   {} — runbook em dia".format(res["modulo"]))
            else:
                print("[ERRO] {} — {}".format(res["modulo"], res["motivo"]))
                for dif in res["diferencas"]:
                    print("       - " + dif)
        return 1 if desatualizados else 0

    lista = gerar(args.robos, args.saida, anotacoes)
    for fatos in lista:
        print("[OK]   {} — {} env, {} args, {} excecoes, {} lacunas, {}".format(
            fatos["modulo"], len(fatos["env"]), len(fatos["cli"]),
            len(fatos["excecoes"]), len(fatos["lacunas"]),
            fatos["idempotencia"]["veredito"]))
    print("[OK]   ordem sugerida: " + " -> ".join(ordem_execucao(lista)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
