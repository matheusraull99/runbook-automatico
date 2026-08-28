# Runbook - `robo_faturamento`

> Gerado por analise estatica do proprio codigo. Nao editar a mao:
> rode `python -m runbook gerar` e comite o resultado.

_O modulo nao tem docstring: nao ha resumo escrito por ninguem._

## 1. Como o robo e chamado

- Arquivo: `robo_faturamento.py`
- Ponto de entrada: `main()`
- Protegido por `if __name__ == "__main__"`: sim

| Argumento | Obrigatorio | Padrao | Ajuda |
| --- | --- | --- | --- |
| `--competencia` | sim | - | - |
| `--clientes` | nao | `entradas/clientes.txt` | - |
| `--valor` | nao | `100.0` | - |

## 2. Variaveis de ambiente exigidas

| Variavel | Obrigatoria |
| --- | --- |
| `FATURAMENTO_BLOQUEADO` | sim |
| `FATURAMENTO_DB` | sim |
| `FATURAMENTO_REMETENTE` | sim |
| `SMTP_HOST` | sim |

## 3. E seguro rodar de novo?

**INSEGURO rodar de novo sem conferir**

Indicios contra:
- INSERT sem clausula de conflito (duplica na 2a rodada)
- envia e-mail (nao da para 'desenviar')
- escreve em modo append em saidas/faturamento.log
- chamada https://faturamento.exemplo/api/v1/emiti sem chave de idempotencia

## 4. Efeitos colaterais (o que pode ja ter acontecido)

- **api**: POST https://faturamento.exemplo/api/v1/emitir
- **banco**: CREATE TABLE IF NOT EXISTS faturas (cliente TEXT, valor REAL)
- **banco**: INSERT INTO faturas (cliente, valor) VALUES (?, ?)
- **email**: SMTP em $SMTP_HOST
- **email**: envio de mensagem para terceiros
- **banco**: SQLite em $FATURAMENTO_DB
- **arquivo**: acrescenta em saidas/faturamento.log

## 5. Arquivos e endpoints

- leitura `<caminho>` (modo `r`)
- append `saidas/faturamento.log` (modo `a`)
- POST `https://faturamento.exemplo/api/v1/emitir`

## 6. Quando falhar

| Excecao | O que fazer |
| --- | --- |
| `FaturamentoBloqueado` | **SEM ACAO DOCUMENTADA** |
| `RuntimeError` | **SEM ACAO DOCUMENTADA** |
| `ValueError` | **SEM ACAO DOCUMENTADA** |

Lacunas (3): `FaturamentoBloqueado`, `RuntimeError`, `ValueError`

Documentar em `anotacoes.json` ou na secao `Falhas:` da docstring.

## 7. Dependencias e ordem

_Sem dependencia declarada de outro robo._

<!-- runbook-impressao: 7c461c0fb1e5 -->
<!-- runbook-fatos: {"acoes": {}, "arquivo": "robo_faturamento.py", "arquivos": [{"acao": "leitura", "caminho": "<caminho>", "modo": "r"}, {"acao": "append", "caminho": "saidas/faturamento.log", "modo": "a"}], "cli": [{"ajuda": "", "nome": "--competencia", "obrigatorio": true, "padrao": null}, {"ajuda": "", "nome": "--clientes", "obrigatorio": false, "padrao": "entradas/clientes.txt"}, {"ajuda": "", "nome": "--valor", "obrigatorio": false, "padrao": "100.0"}], "depende_de": [], "efeitos": [{"detalhe": "POST https://faturamento.exemplo/api/v1/emitir", "tipo": "api"}, {"detalhe": "CREATE TABLE IF NOT EXISTS faturas (cliente TEXT, valor REAL)", "tipo": "banco"}, {"detalhe": "INSERT INTO faturas (cliente, valor) VALUES (?, ?)", "tipo": "banco"}, {"detalhe": "SMTP em $SMTP_HOST", "tipo": "email"}, {"detalhe": "envio de mensagem para terceiros", "tipo": "email"}, {"detalhe": "SQLite em $FATURAMENTO_DB", "tipo": "banco"}, {"detalhe": "acrescenta em saidas/faturamento.log", "tipo": "arquivo"}], "endpoints": [{"metodo": "POST", "url": "https://faturamento.exemplo/api/v1/emitir"}], "entrada": "main", "env": [{"nome": "FATURAMENTO_BLOQUEADO", "obrigatorio": true}, {"nome": "FATURAMENTO_DB", "obrigatorio": true}, {"nome": "FATURAMENTO_REMETENTE", "obrigatorio": true}, {"nome": "SMTP_HOST", "obrigatorio": true}], "excecoes": ["FaturamentoBloqueado", "RuntimeError", "ValueError"], "excecoes_definidas": ["FaturamentoBloqueado"], "guardado_por_main": true, "idempotencia": {"contraindicios": ["INSERT sem clausula de conflito (duplica na 2a rodada)", "envia e-mail (nao da para 'desenviar')", "escreve em modo append em saidas/faturamento.log", "chamada https://faturamento.exemplo/api/v1/emiti sem chave de idempotencia"], "indicios": [], "veredito": "inseguro"}, "lacunas": ["FaturamentoBloqueado", "RuntimeError", "ValueError"], "modulo": "robo_faturamento", "resumo": "", "tem_docstring": false} -->
