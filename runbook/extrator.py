# -*- coding: utf-8 -*-
"""Extracao por analise estatica (`ast`) dos fatos operacionais de um robo.

Nada aqui importa ou executa o robo: o modulo e lido como texto e percorrido
como arvore sintatica. Isso permite analisar robos que exigem credenciais,
banco ou rede sem ter nada disso a mao.
"""
import ast
import os
import re

SQL_ESCRITA = ("insert", "update", "delete", "replace", "merge", "drop", "truncate")
MARCAS_UPSERT = ("on conflict", "insert or replace", "on duplicate key", "merge into",
                 "upsert")
NOMES_CHAVE = ("chave_idempotencia", "idempotency_key", "chave_unica", "hash_registro")


def _texto(no, escopo=None):
    """Representacao legivel de um no que deveria ser string.

    `escopo` e o mapa de variaveis locais ja vistas, para resolver o caso comum
    de montar a URL numa variavel e so depois passar para o `Request`.
    """
    escopo = escopo or {}
    if isinstance(no, ast.Constant) and isinstance(no.value, str):
        return no.value
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add):
        return _texto(no.left, escopo) + _texto(no.right, escopo)
    if isinstance(no, ast.JoinedStr):
        return "".join(_texto(p, escopo) for p in no.values)
    if isinstance(no, ast.FormattedValue):
        return "<" + ast.unparse(no.value) + ">"
    if isinstance(no, ast.Subscript) and isinstance(no.slice, ast.Constant):
        if ast.unparse(no.value) in ("os.environ", "environ"):
            return "$" + str(no.slice.value)
    if isinstance(no, ast.Name) and no.id in escopo:
        return _texto(escopo[no.id], {k: v for k, v in escopo.items() if k != no.id})
    return "<" + ast.unparse(no) + ">"


def _nome_chamada(no):
    """Nome pontilhado da funcao chamada, ex.: 'os.path.exists'."""
    alvo = no.func
    partes = []
    while isinstance(alvo, ast.Attribute):
        partes.append(alvo.attr)
        alvo = alvo.value
    if isinstance(alvo, ast.Name):
        partes.append(alvo.id)
    return ".".join(reversed(partes))


def _kw(no, nome):
    for palavra in no.keywords:
        if palavra.arg == nome:
            return palavra.value
    return None


def secoes_docstring(docstring):
    """Le as secoes estruturadas 'Falhas:' e 'Depende de:' de uma docstring."""
    acoes, depende = {}, []
    if not docstring:
        return acoes, depende
    linhas = docstring.splitlines()
    dentro_falhas = False
    atual = None
    for linha in linhas:
        crua = linha.rstrip()
        sem_espaco = crua.strip()
        if not sem_espaco:
            continue
        baixa = sem_espaco.lower()
        if baixa.startswith("depende de:"):
            depende = [p.strip() for p in sem_espaco.split(":", 1)[1].split(",")
                       if p.strip()]
            dentro_falhas = False
            continue
        if baixa in ("falhas:", "erros:", "quando falhar:"):
            dentro_falhas = True
            atual = None
            continue
        if dentro_falhas:
            if not crua.startswith(" "):
                dentro_falhas = False
                continue
            casou = re.match(r"^\s{4}(\w+)\s*:\s*(.+)$", crua)
            if casou:
                atual = casou.group(1)
                acoes[atual] = casou.group(2).strip()
            elif atual:
                acoes[atual] = (acoes[atual] + " " + sem_espaco).strip()
    return acoes, depende


class _Coletor(ast.NodeVisitor):
    """Percorre a arvore e junta os fatos operacionais."""

    def __init__(self):
        self.env = {}
        self.cli = []
        self.arquivos = []
        self.endpoints = {}
        self.excecoes = {}
        self.excecoes_definidas = []
        self.efeitos = []
        self.sql = []
        self.indicios = []
        self.contraindicios = []
        self.funcoes = []
        self.tem_main = False
        self.entrada = None
        self.escopo = {}

    def _txt(self, no):
        """`_texto` com o escopo de variaveis ja vistas neste modulo."""
        return _texto(no, self.escopo)

    def visit_Assign(self, no):
        if len(no.targets) == 1 and isinstance(no.targets[0], ast.Name):
            self.escopo[no.targets[0].id] = no.value
        self.generic_visit(no)

    # -- utilitarios --------------------------------------------------
    def _add_efeito(self, tipo, detalhe):
        par = (tipo, detalhe)
        if par not in self.efeitos:
            self.efeitos.append(par)

    def _add_indicio(self, texto):
        if texto not in self.indicios:
            self.indicios.append(texto)

    def _add_contra(self, texto):
        if texto not in self.contraindicios:
            self.contraindicios.append(texto)

    # -- visitas ------------------------------------------------------
    def visit_ClassDef(self, no):
        bases = [ast.unparse(b) for b in no.bases]
        if any("Error" in b or "Exception" in b for b in bases):
            self.excecoes_definidas.append(no.name)
        self.generic_visit(no)

    def visit_FunctionDef(self, no):
        self.funcoes.append(no.name)
        self.generic_visit(no)

    def visit_Raise(self, no):
        alvo = no.exc
        if isinstance(alvo, ast.Call):
            alvo = alvo.func
        if isinstance(alvo, ast.Name):
            self.excecoes.setdefault(alvo.id, 0)
            self.excecoes[alvo.id] += 1
        elif isinstance(alvo, ast.Attribute):
            self.excecoes.setdefault(alvo.attr, 0)
            self.excecoes[alvo.attr] += 1
        self.generic_visit(no)

    def visit_Subscript(self, no):
        if ast.unparse(no.value) in ("os.environ", "environ"):
            if isinstance(no.slice, ast.Constant):
                self.env[no.slice.value] = True
        self.generic_visit(no)

    def visit_If(self, no):
        try:
            if ast.unparse(no.test) == "__name__ == '__main__'":
                self.tem_main = True
                for corpo in no.body:
                    if isinstance(corpo, ast.Expr) and isinstance(corpo.value, ast.Call):
                        self.entrada = _nome_chamada(corpo.value)
        except Exception:  # pragma: no cover - unparse muito exotico
            pass
        self.generic_visit(no)

    def visit_Call(self, no):
        nome = _nome_chamada(no)
        if nome in ("os.getenv", "os.environ.get", "environ.get", "getenv"):
            if no.args and isinstance(no.args[0], ast.Constant):
                chave = no.args[0].value
                self.env.setdefault(chave, len(no.args) < 2)
        elif nome.endswith("add_argument"):
            self._cli(no)
        elif nome == "open":
            self._arquivo(no)
        elif nome in ("urllib.request.Request", "request.Request", "Request"):
            self._endpoint(no)
        elif nome in ("urllib.request.urlopen", "request.urlopen", "urlopen"):
            alvo = self._txt(no.args[0]) if no.args else "<?>"
            if not alvo.startswith("<"):
                self.endpoints.setdefault(alvo, "GET")
        elif nome in ("sqlite3.connect", "connect"):
            alvo = self._txt(no.args[0]) if no.args else "<?>"
            self._add_efeito("banco", "SQLite em " + alvo)
        elif nome in ("smtplib.SMTP", "smtplib.SMTP_SSL", "SMTP"):
            alvo = self._txt(no.args[0]) if no.args else "<?>"
            self._add_efeito("email", "SMTP em " + alvo)
            self._add_contra("envia e-mail (nao da para 'desenviar')")
        elif nome.endswith("send_message") or nome.endswith("sendmail"):
            self._add_efeito("email", "envio de mensagem para terceiros")
        elif nome.endswith(".execute") or nome.endswith(".executemany"):
            self._sql(no)
        elif nome in ("os.path.exists", "path.exists") or nome.endswith(".exists"):
            self._add_indicio("verificacao previa: " + ast.unparse(no)[:60])
        elif nome.endswith(".write_text") or nome.endswith(".write_bytes"):
            self._add_efeito("arquivo", "escreve " + ast.unparse(no.func.value)[:40])
        self.generic_visit(no)

    # -- coletas especificas ------------------------------------------
    def _cli(self, no):
        if not no.args or not isinstance(no.args[0], ast.Constant):
            return
        obrig = _kw(no, "required")
        padrao = _kw(no, "default")
        ajuda = _kw(no, "help")
        self.cli.append({
            "nome": no.args[0].value,
            "obrigatorio": bool(isinstance(obrig, ast.Constant) and obrig.value),
            "padrao": self._txt(padrao) if padrao is not None else None,
            "ajuda": ajuda.value if isinstance(ajuda, ast.Constant) else "",
        })

    def _arquivo(self, no):
        caminho = self._txt(no.args[0]) if no.args else "<?>"
        modo = "r"
        if len(no.args) > 1 and isinstance(no.args[1], ast.Constant):
            modo = no.args[1].value
        alvo = _kw(no, "mode")
        if isinstance(alvo, ast.Constant):
            modo = alvo.value
        if "a" in modo:
            acao = "append"
        elif any(c in modo for c in "wx+"):
            acao = "escrita"
        else:
            acao = "leitura"
        registro = {"caminho": caminho, "modo": modo, "acao": acao}
        if registro not in self.arquivos:
            self.arquivos.append(registro)
        if acao == "append":
            self._add_efeito("arquivo", "acrescenta em " + caminho)
            self._add_contra("escreve em modo append em " + caminho)
        elif acao == "escrita":
            self._add_efeito("arquivo", "sobrescreve " + caminho)
            self._add_indicio("sobrescreve (nao acumula) " + caminho)

    def _endpoint(self, no):
        url = self._txt(no.args[0]) if no.args else "<?>"
        metodo = _kw(no, "method")
        if isinstance(metodo, ast.Constant):
            verbo = metodo.value
        elif _kw(no, "data") is not None:
            verbo = "POST"
        else:
            verbo = "GET"
        self.endpoints[url] = verbo
        if verbo != "GET":
            self._add_efeito("api", verbo + " " + url)

    def _sql(self, no):
        if not no.args:
            return
        comando = self._txt(no.args[0])
        baixa = " ".join(comando.lower().split())
        self.sql.append(comando)
        primeira = baixa.split(" ", 1)[0]
        if primeira in SQL_ESCRITA or baixa.startswith("create"):
            self._add_efeito("banco", " ".join(comando.split())[:70])
        if any(m in baixa for m in MARCAS_UPSERT):
            self._add_indicio("upsert no SQL (ON CONFLICT / REPLACE)")
        elif primeira == "insert":
            self._add_contra("INSERT sem clausula de conflito (duplica na 2a rodada)")
        if "primary key" in baixa:
            self._add_indicio("tabela com PRIMARY KEY declarada")
        if primeira == "delete" or primeira == "truncate":
            self._add_contra("apaga linhas: " + " ".join(comando.split())[:50])


def _classificar(coletor):
    """Classifica a idempotencia em seguro / inseguro / indeterminado."""
    tem_chave = any(any(n in f for n in NOMES_CHAVE) for f in coletor.funcoes)
    if tem_chave:
        coletor.indicios.insert(0, "existe chave de idempotencia no codigo")
    autenticacao = ("login", "auth", "token", "sessao", "session")
    posts = [u for u, v in coletor.endpoints.items()
             if v != "GET" and not any(t in u.lower() for t in autenticacao)]
    if posts and not tem_chave:
        coletor._add_contra(
            "chamada " + posts[0][:40] + " sem chave de idempotencia")
    graves = [c for c in coletor.contraindicios
              if c.startswith(("envia e-mail", "INSERT sem", "apaga linhas", "chamada"))]
    if graves:
        veredito = "inseguro"
    elif coletor.indicios and not coletor.contraindicios:
        veredito = "seguro"
    elif not coletor.indicios and not coletor.contraindicios:
        veredito = "indeterminado"
    else:
        veredito = "indeterminado"
    return {
        "veredito": veredito,
        "indicios": list(coletor.indicios),
        "contraindicios": list(coletor.contraindicios),
    }


def extrair(caminho, anotacoes=None):
    """Le um arquivo .py e devolve o dicionario de fatos operacionais."""
    with open(caminho, "r", encoding="utf-8") as arq:
        fonte = arq.read()
    arvore = ast.parse(fonte, filename=caminho)
    coletor = _Coletor()
    coletor.visit(arvore)
    modulo = os.path.splitext(os.path.basename(caminho))[0]
    docstring = ast.get_docstring(arvore) or ""
    acoes, depende = secoes_docstring(docstring)
    anot = (anotacoes or {}).get(modulo, {})
    for nome, acao in (anot.get("excecoes") or {}).items():
        acoes.setdefault(nome, acao)
    for dep in anot.get("depende_de") or []:
        if dep not in depende:
            depende.append(dep)
    levantadas = sorted(coletor.excecoes)
    lacunas = [e for e in levantadas if e not in acoes]
    return {
        "modulo": modulo,
        "arquivo": os.path.basename(caminho),
        "resumo": docstring.splitlines()[0] if docstring else "",
        "tem_docstring": bool(docstring),
        "entrada": coletor.entrada or ("main" if "main" in coletor.funcoes else None),
        "guardado_por_main": coletor.tem_main,
        "cli": coletor.cli,
        "env": [{"nome": n, "obrigatorio": o} for n, o in sorted(coletor.env.items())],
        "arquivos": coletor.arquivos,
        "endpoints": [{"url": u, "metodo": m} for u, m in sorted(coletor.endpoints.items())],
        "excecoes": levantadas,
        "excecoes_definidas": sorted(coletor.excecoes_definidas),
        "acoes": acoes,
        "lacunas": lacunas,
        "efeitos": [{"tipo": t, "detalhe": d} for t, d in coletor.efeitos],
        "depende_de": depende,
        "idempotencia": _classificar(coletor),
    }
