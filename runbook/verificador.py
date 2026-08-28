# -*- coding: utf-8 -*-
"""`--verificar`: o runbook comitado ainda descreve o codigo de hoje?

E esse o fecho do projeto: o gerador vira teste de CI. Se alguem mexer no robo
e nao regerar o runbook, o pipeline falha com a lista do que mudou.
"""
import json
import os
import re

from .extrator import extrair
from .gerador import MARCA_FATOS, MARCA_IMPRESSAO, impressao

CAMPOS = [
    ("env", "variaveis de ambiente"),
    ("cli", "argumentos de CLI"),
    ("arquivos", "arquivos lidos/escritos"),
    ("endpoints", "endpoints externos"),
    ("excecoes", "excecoes levantadas"),
    ("efeitos", "efeitos colaterais"),
    ("depende_de", "dependencias"),
    ("acoes", "acoes documentadas"),
    ("entrada", "ponto de entrada"),
    ("idempotencia", "veredito de idempotencia"),
]


def ler_fatos_do_runbook(caminho_md):
    """Le os fatos embutidos no rodape do Markdown gerado."""
    with open(caminho_md, "r", encoding="utf-8") as arq:
        texto = arq.read()
    casou = re.search(re.escape(MARCA_FATOS) + r"\s*(\{.*\})\s*-->", texto, re.S)
    if not casou:
        return None, None
    marca = re.search(re.escape(MARCA_IMPRESSAO) + r"\s*(\w+)", texto)
    return json.loads(casou.group(1)), (marca.group(1) if marca else None)


def _resumo(valor):
    if isinstance(valor, list):
        return [json.dumps(v, sort_keys=True, ensure_ascii=False) for v in valor]
    return [json.dumps(valor, sort_keys=True, ensure_ascii=False)]


def comparar(antigos, novos):
    """Devolve a lista de diferencas legiveis entre dois conjuntos de fatos."""
    diferencas = []
    for campo, rotulo in CAMPOS:
        antes, agora = antigos.get(campo), novos.get(campo)
        if antes == agora:
            continue
        if campo == "idempotencia":
            diferencas.append("{}: {} -> {}".format(
                rotulo, antes.get("veredito"), agora.get("veredito")))
            continue
        if isinstance(agora, list):
            velhos, atuais = _resumo(antes or []), _resumo(agora)
            entrou = [v for v in atuais if v not in velhos]
            saiu = [v for v in velhos if v not in atuais]
            for item in entrou:
                diferencas.append("{}: entrou {}".format(rotulo, item[:70]))
            for item in saiu:
                diferencas.append("{}: saiu {}".format(rotulo, item[:70]))
        elif isinstance(agora, dict) or isinstance(antes, dict):
            chaves = set(antes or {}) | set(agora or {})
            for chave in sorted(chaves):
                if (antes or {}).get(chave) != (agora or {}).get(chave):
                    diferencas.append("{}: mudou `{}`".format(rotulo, chave))
        else:
            diferencas.append("{}: {} -> {}".format(rotulo, antes, agora))
    return diferencas


def verificar(caminho_robo, caminho_md, anotacoes=None):
    """Compara o runbook do disco com o codigo atual.

    Devolve um dicionario com `atualizado`, `motivo` e `diferencas`.
    """
    if not os.path.exists(caminho_md):
        return {"modulo": os.path.basename(caminho_robo), "atualizado": False,
                "motivo": "runbook inexistente", "diferencas": []}
    antigos, marca = ler_fatos_do_runbook(caminho_md)
    novos = extrair(caminho_robo, anotacoes)
    if antigos is None:
        return {"modulo": novos["modulo"], "atualizado": False,
                "motivo": "runbook sem impressao digital (editado a mao?)",
                "diferencas": []}
    atual = impressao(novos)
    if marca == atual:
        return {"modulo": novos["modulo"], "atualizado": True, "motivo": "",
                "diferencas": []}
    return {"modulo": novos["modulo"], "atualizado": False,
            "motivo": "impressao {} -> {}".format(marca, atual),
            "diferencas": comparar(antigos, novos)}
