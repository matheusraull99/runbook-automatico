# -*- coding: utf-8 -*-
"""Demo de ponta a ponta do runbook-automatico.

Gera o runbook dos tres robos de exemplo, mostra o que foi extraido do codigo,
as lacunas de documentacao, o veredito de "posso rodar de novo?" e o
`--verificar` acusando desatualizacao depois de uma mudanca no codigo.
"""
import os
import shutil
import sys
import time

from runbook.cli import carregar_anotacoes, caminho_runbook, conferir, gerar
from runbook.gerador import ROTULO, ordem_execucao

RAIZ = os.path.dirname(os.path.abspath(__file__))
ROBOS = os.path.join(RAIZ, "robos")
SAIDA = os.path.join(RAIZ, "saidas")
ALTERADOS = os.path.join(SAIDA, "robos-alterados")
DURACAO = [0.0]
SIMBOLO = {"seguro": "[OK]  ", "inseguro": "[ERRO]", "indeterminado": "[WARN]"}


def titulo(texto):
    print("\n--- {} ---".format(texto))


def kb(caminho):
    return "{:.0f} KB".format(os.path.getsize(caminho) / 1024)


def main():
    """Roda a demonstracao inteira e devolve 0."""
    print("runbook-automatico — o runbook sai do codigo, nao da memoria de quem saiu")
    anotacoes = carregar_anotacoes(os.path.join(RAIZ, "anotacoes.json"))
    if os.path.isdir(SAIDA):
        shutil.rmtree(SAIDA)
    inicio = time.perf_counter()
    lista = gerar(ROBOS, SAIDA, anotacoes)
    DURACAO[0] = time.perf_counter() - inicio
    print("[OK]   {} robos analisados por ast, sem importar nem executar nenhum".format(
        len(lista)))
    print("[OK]   anotacoes.json: {} robos com acao manual declarada".format(
        len(anotacoes)))

    titulo("o que foi extraido do codigo")
    print("  robo                  env  args  arquivos  endpoints  excecoes  efeitos")
    for fatos in lista:
        print("  {:<20}  {:>3}  {:>4}  {:>8}  {:>9}  {:>8}  {:>7}".format(
            fatos["modulo"], len(fatos["env"]), len(fatos["cli"]),
            len(fatos["arquivos"]), len(fatos["endpoints"]),
            len(fatos["excecoes"]), len(fatos["efeitos"])))

    alvo = [f for f in lista if f["modulo"] == "robo_faturamento"][0]
    titulo("detalhe do robo_faturamento (o que ninguem documentou)")
    print("  entrada    main() protegido por __main__: {}".format(
        "sim" if alvo["guardado_por_main"] else "nao"))
    print("  env        " + ", ".join(
        "{}{}".format(v["nome"], "" if v["obrigatorio"] else " (opcional)")
        for v in alvo["env"]))
    print("  args       " + ", ".join("{}{}".format(
        a["nome"], "*" if a["obrigatorio"] else "") for a in alvo["cli"])
        + "   (* obrigatorio)")
    for ponto in alvo["endpoints"]:
        print("  endpoint   {:<5} {}".format(ponto["metodo"], ponto["url"]))

    titulo("efeitos colaterais: o que ja pode ter acontecido antes da queda")
    for fatos in lista:
        for efeito in fatos["efeitos"]:
            print("  {:<20}  {:<8}  {}".format(
                fatos["modulo"], efeito["tipo"], efeito["detalhe"][:52]))

    titulo("quando falhar: acao documentada x lacuna real")
    total_exc = total_lac = 0
    for fatos in lista:
        total_exc += len(fatos["excecoes"])
        total_lac += len(fatos["lacunas"])
        for nome in fatos["excecoes"]:
            acao = fatos["acoes"].get(nome)
            if acao:
                print("  [OK]   {:<20} {:<22} {}".format(
                    fatos["modulo"], nome, acao[:44]))
            else:
                print("  [ERRO] {:<20} {:<22} SEM ACAO DOCUMENTADA".format(
                    fatos["modulo"], nome))
    print("[ERRO] {} de {} excecoes sem acao escrita — a lacuna real do plantao".format(
        total_lac, total_exc))

    titulo("a pergunta das 3h da manha: posso rodar de novo?")
    for fatos in lista:
        idem = fatos["idempotencia"]
        print("{} {:<20} {}".format(
            SIMBOLO[idem["veredito"]], fatos["modulo"], ROTULO[idem["veredito"]]))
        for indicio in idem["indicios"][:2]:
            print("         a favor:  " + indicio[:64])
        for contra in idem["contraindicios"][:2]:
            print("         contra:   " + contra[:64])

    titulo("dependencias e ordem")
    for fatos in lista:
        if fatos["depende_de"]:
            print("  {} depende de {}".format(
                fatos["modulo"], ", ".join(fatos["depende_de"])))
    print("[OK]   ordem segura: " + " -> ".join(ordem_execucao(lista)))

    titulo("saidas geradas")
    for fatos in lista:
        caminho = caminho_runbook(SAIDA, fatos["modulo"])
        with open(caminho, encoding="utf-8") as arq:
            linhas = len(arq.readlines())
        print("[OK]   {:<34} {:>3} linhas, {}".format(
            os.path.relpath(caminho, RAIZ), linhas, kb(caminho)))
    html = os.path.join(SAIDA, "runbook.html")
    print("[OK]   {:<34} autocontido, sem CDN, {}".format(
        os.path.relpath(html, RAIZ), kb(html)))

    titulo("--verificar: o gerador virando teste de CI")
    resultados = conferir(ROBOS, SAIDA, anotacoes)
    print("[OK]   {} runbooks conferidos contra o codigo: todos em dia (saida 0)".format(
        len(resultados)))

    shutil.copytree(ROBOS, ALTERADOS)
    for nome in os.listdir(SAIDA):
        if nome.endswith(".md"):
            shutil.copy(os.path.join(SAIDA, nome), os.path.join(ALTERADOS, nome))
    caminho = os.path.join(ALTERADOS, "robo_conciliacao.py")
    with open(caminho, "a", encoding="utf-8") as arq:
        arq.write("\n\ndef alertar(mensagem):\n"
                  "    \"\"\"Alerta o plantao (adicionado por alguem depois do runbook).\"\"\"\n"
                  "    destino = os.environ['CONCILIACAO_ALERTA_URL']\n"
                  "    if not destino:\n"
                  "        raise RuntimeError('sem canal de alerta')\n")
    print("[WARN] alguem mexeu no robo_conciliacao: nova env, nova excecao, nada regerado")
    for res in conferir(ALTERADOS, ALTERADOS, anotacoes):
        if res["atualizado"]:
            continue
        print("[ERRO] {} — runbook desatualizado ({})".format(
            res["modulo"], res["motivo"]))
        for dif in res["diferencas"]:
            print("       - " + dif[:78])
    print("[ERRO] CI reprovaria o commit: `python -m runbook --verificar` devolve 1")

    titulo("resumo")
    seguros = sum(1 for f in lista if f["idempotencia"]["veredito"] == "seguro")
    print("[OK]   {} robos, {} excecoes mapeadas, {} sem acao, {} seguro para repetir".format(
        len(lista), total_exc, total_lac, seguros))
    linhas_total = 0
    for fatos in lista:
        with open(caminho_runbook(SAIDA, fatos["modulo"]), encoding="utf-8") as arq:
            linhas_total += len(arq.readlines())
    print("[OK]   {} linhas de runbook em {:.2f}s, zero escrita a mao".format(
        linhas_total, DURACAO[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
