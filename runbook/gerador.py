# -*- coding: utf-8 -*-
"""Transforma os fatos extraidos em runbook Markdown e HTML autocontido."""
import hashlib
import html
import json

MARCA_IMPRESSAO = "runbook-impressao:"
MARCA_FATOS = "runbook-fatos:"

ROTULO = {
    "seguro": "SEGURO rodar de novo",
    "inseguro": "INSEGURO rodar de novo sem conferir",
    "indeterminado": "INDETERMINADO - o codigo nao permite afirmar",
}


def impressao(fatos):
    """Impressao digital estavel dos fatos (base do `--verificar`)."""
    bruto = json.dumps(fatos, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()[:12]


def _linhas_env(fatos):
    if not fatos["env"]:
        return ["_Nenhuma variavel de ambiente lida._"]
    saida = ["| Variavel | Obrigatoria |", "| --- | --- |"]
    for var in fatos["env"]:
        saida.append("| `{}` | {} |".format(
            var["nome"], "sim" if var["obrigatorio"] else "nao (tem padrao)"))
    return saida


def _linhas_cli(fatos):
    if not fatos["cli"]:
        return ["_Sem argumentos de linha de comando._"]
    saida = ["| Argumento | Obrigatorio | Padrao | Ajuda |", "| --- | --- | --- | --- |"]
    for arg in fatos["cli"]:
        saida.append("| `{}` | {} | {} | {} |".format(
            arg["nome"], "sim" if arg["obrigatorio"] else "nao",
            "`{}`".format(arg["padrao"]) if arg["padrao"] else "-",
            arg["ajuda"] or "-"))
    return saida


def para_markdown(fatos):
    """Monta o runbook em Markdown, pronto para colar no repositorio."""
    idem = fatos["idempotencia"]
    ln = []
    ln.append("# Runbook - `{}`".format(fatos["modulo"]))
    ln.append("")
    ln.append("> Gerado por analise estatica do proprio codigo. Nao editar a mao:")
    ln.append("> rode `python -m runbook gerar` e comite o resultado.")
    ln.append("")
    if fatos["resumo"]:
        ln.append(fatos["resumo"])
    else:
        ln.append("_O modulo nao tem docstring: nao ha resumo escrito por ninguem._")
    ln.append("")
    ln.append("## 1. Como o robo e chamado")
    ln.append("")
    ln.append("- Arquivo: `{}`".format(fatos["arquivo"]))
    ln.append("- Ponto de entrada: `{}()`".format(fatos["entrada"] or "?"))
    ln.append("- Protegido por `if __name__ == \"__main__\"`: {}".format(
        "sim" if fatos["guardado_por_main"] else "NAO"))
    ln.append("")
    ln.extend(_linhas_cli(fatos))
    ln.append("")
    ln.append("## 2. Variaveis de ambiente exigidas")
    ln.append("")
    ln.extend(_linhas_env(fatos))
    ln.append("")
    ln.append("## 3. E seguro rodar de novo?")
    ln.append("")
    ln.append("**{}**".format(ROTULO[idem["veredito"]]))
    ln.append("")
    if idem["indicios"]:
        ln.append("Indicios a favor:")
        ln.extend("- " + i for i in idem["indicios"])
        ln.append("")
    if idem["contraindicios"]:
        ln.append("Indicios contra:")
        ln.extend("- " + c for c in idem["contraindicios"])
        ln.append("")
    if idem["veredito"] == "indeterminado":
        ln.append("Nao da para afirmar pelo codigo. Antes de rodar de novo, conferir "
                  "manualmente o que ja foi gravado na execucao anterior.")
        ln.append("")
    ln.append("## 4. Efeitos colaterais (o que pode ja ter acontecido)")
    ln.append("")
    if fatos["efeitos"]:
        for efeito in fatos["efeitos"]:
            ln.append("- **{}**: {}".format(efeito["tipo"], efeito["detalhe"]))
    else:
        ln.append("_Nenhum efeito externo detectado._")
    ln.append("")
    ln.append("## 5. Arquivos e endpoints")
    ln.append("")
    for arquivo in fatos["arquivos"]:
        ln.append("- {} `{}` (modo `{}`)".format(
            arquivo["acao"], arquivo["caminho"], arquivo["modo"]))
    for ponto in fatos["endpoints"]:
        ln.append("- {} `{}`".format(ponto["metodo"], ponto["url"]))
    if not fatos["arquivos"] and not fatos["endpoints"]:
        ln.append("_Nada lido ou escrito fora do processo._")
    ln.append("")
    ln.append("## 6. Quando falhar")
    ln.append("")
    if fatos["excecoes"]:
        ln.append("| Excecao | O que fazer |")
        ln.append("| --- | --- |")
        for nome in fatos["excecoes"]:
            acao = fatos["acoes"].get(nome)
            ln.append("| `{}` | {} |".format(
                nome, acao if acao else "**SEM ACAO DOCUMENTADA**"))
    else:
        ln.append("_O robo nao levanta excecao propria._")
    ln.append("")
    if fatos["lacunas"]:
        ln.append("Lacunas ({}): {}".format(
            len(fatos["lacunas"]),
            ", ".join("`{}`".format(x) for x in fatos["lacunas"])))
        ln.append("")
        ln.append("Documentar em `anotacoes.json` ou na secao `Falhas:` da docstring.")
        ln.append("")
    ln.append("## 7. Dependencias e ordem")
    ln.append("")
    if fatos["depende_de"]:
        for dep in fatos["depende_de"]:
            ln.append("- precisa que `{}` tenha rodado antes".format(dep))
    else:
        ln.append("_Sem dependencia declarada de outro robo._")
    ln.append("")
    ln.append("<!-- {} {} -->".format(MARCA_IMPRESSAO, impressao(fatos)))
    ln.append("<!-- {} {} -->".format(
        MARCA_FATOS, json.dumps(fatos, sort_keys=True, ensure_ascii=False)))
    ln.append("")
    return "\n".join(ln)


_CSS = """
body{font:16px/1.55 -apple-system,Segoe UI,Roboto,sans-serif;background:#0d1117;
color:#c9d1d9;margin:0;padding:32px}
main{max-width:900px;margin:0 auto}
h1{color:#58a6ff;border-bottom:1px solid #30363d;padding-bottom:8px}
h2{color:#58a6ff;margin-top:34px;font-size:19px}
table{border-collapse:collapse;width:100%;margin:10px 0}
th,td{border:1px solid #30363d;padding:7px 10px;text-align:left;font-size:14px}
th{background:#161b22}
code{background:#161b22;padding:2px 5px;border-radius:4px;font-size:13px}
.seguro{color:#3fb950}.inseguro{color:#f85149}.indeterminado{color:#d29922}
.veredito{font-size:20px;font-weight:700;margin:8px 0}
.lacuna{color:#f85149;font-weight:700}
"""


def _tabela(cabecalhos, linhas):
    partes = ["<table><tr>"]
    partes += ["<th>{}</th>".format(html.escape(c)) for c in cabecalhos]
    partes.append("</tr>")
    for linha in linhas:
        partes.append("<tr>" + "".join(
            "<td>{}</td>".format(c) for c in linha) + "</tr>")
    partes.append("</table>")
    return "".join(partes)


def para_html(lista_fatos, titulo="Runbook automatico"):
    """HTML autocontido (sem CDN) com o runbook de varios robos."""
    partes = ["<!doctype html><html lang=\"pt-br\"><head><meta charset=\"utf-8\">",
              "<title>{}</title><style>{}</style></head><body><main>".format(
                  html.escape(titulo), _CSS),
              "<h1>{}</h1>".format(html.escape(titulo)),
              "<p>Gerado por analise estatica do codigo dos robos.</p>"]
    for fatos in lista_fatos:
        idem = fatos["idempotencia"]
        partes.append("<h1>{}</h1>".format(html.escape(fatos["modulo"])))
        partes.append("<p>{}</p>".format(
            html.escape(fatos["resumo"] or "sem docstring no modulo")))
        partes.append("<div class=\"veredito {}\">{}</div>".format(
            idem["veredito"], html.escape(ROTULO[idem["veredito"]])))
        partes.append("<h2>Argumentos</h2>")
        partes.append(_tabela(
            ["argumento", "obrigatorio", "padrao"],
            [[html.escape(a["nome"]), "sim" if a["obrigatorio"] else "nao",
              html.escape(str(a["padrao"] or "-"))] for a in fatos["cli"]] or
            [["-", "-", "-"]]))
        partes.append("<h2>Variaveis de ambiente</h2>")
        partes.append(_tabela(
            ["variavel", "obrigatoria"],
            [[html.escape(v["nome"]), "sim" if v["obrigatorio"] else "nao"]
             for v in fatos["env"]] or [["-", "-"]]))
        partes.append("<h2>Efeitos colaterais</h2><ul>" + "".join(
            "<li><b>{}</b>: {}</li>".format(html.escape(e["tipo"]),
                                            html.escape(e["detalhe"]))
            for e in fatos["efeitos"]) + "</ul>")
        partes.append("<h2>Quando falhar</h2>")
        partes.append(_tabela(
            ["excecao", "o que fazer"],
            [[html.escape(n),
              html.escape(fatos["acoes"][n]) if n in fatos["acoes"]
              else "<span class=\"lacuna\">SEM ACAO DOCUMENTADA</span>"]
             for n in fatos["excecoes"]] or [["-", "-"]]))
        partes.append("<h2>Dependencias</h2><p>{}</p>".format(
            html.escape(", ".join(fatos["depende_de"]) or "nenhuma declarada")))
    partes.append("</main></body></html>")
    return "".join(partes)


def ordem_execucao(lista_fatos):
    """Ordena os robos respeitando 'Depende de' (ordenacao topologica simples)."""
    nomes = [f["modulo"] for f in lista_fatos]
    pendentes = {f["modulo"]: [d for d in f["depende_de"] if d in nomes]
                 for f in lista_fatos}
    ordem = []
    while pendentes:
        livres = sorted(n for n, deps in pendentes.items()
                        if all(d in ordem for d in deps))
        if not livres:
            ordem.extend(sorted(pendentes))
            break
        for nome in livres:
            ordem.append(nome)
            del pendentes[nome]
    return ordem
