# Runbook - `robo_conciliacao`

> Gerado por analise estatica do proprio codigo. Nao editar a mao:
> rode `python -m runbook gerar` e comite o resultado.

Concilia o extrato bancario do dia contra os lancamentos do ERP.

## 1. Como o robo e chamado

- Arquivo: `robo_conciliacao.py`
- Ponto de entrada: `main()`
- Protegido por `if __name__ == "__main__"`: sim

| Argumento | Obrigatorio | Padrao | Ajuda |
| --- | --- | --- | --- |
| `--data` | sim | - | data no formato AAAA-MM-DD |
| `--extrato` | nao | `entradas/extrato.csv` | CSV do extrato do dia |
| `--relatorio` | nao | `saidas/conciliacao.json` | arquivo de relatorio |

## 2. Variaveis de ambiente exigidas

| Variavel | Obrigatoria |
| --- | --- |
| `CONCILIACAO_DB` | sim |
| `ERP_TOKEN` | sim |

## 3. E seguro rodar de novo?

**SEGURO rodar de novo**

Indicios a favor:
- existe chave de idempotencia no codigo
- verificacao previa: os.path.exists(caminho)
- tabela com PRIMARY KEY declarada
- upsert no SQL (ON CONFLICT / REPLACE)
- sobrescreve (nao acumula) <destino>

## 4. Efeitos colaterais (o que pode ja ter acontecido)

- **banco**: SQLite em $CONCILIACAO_DB
- **banco**: CREATE TABLE IF NOT EXISTS conciliacao ( chave TEXT PRIMARY KEY, valor
- **banco**: INSERT INTO conciliacao (chave, valor, situacao) VALUES (?, ?, ?) ON C
- **arquivo**: sobrescreve <destino>

## 5. Arquivos e endpoints

- leitura `<caminho>` (modo `r`)
- escrita `<destino>` (modo `w`)
- GET `https://erp.interno.exemplo/api/v2/lancamentos?data=<data>`

## 6. Quando falhar

| Excecao | O que fazer |
| --- | --- |
| `ExtratoIndisponivel` | o robo de extrato ainda nao terminou. Conferir a execucao anterior e reprocessar depois que o arquivo do dia existir. |
| `SaldoDivergente` | divergencia acima da tolerancia. NAO reprocessar as cegas: abrir chamado para o financeiro e conferir o extrato manualmente. |
| `ValueError` | arquivo de extrato corrompido. Baixar o extrato de novo. |

## 7. Dependencias e ordem

- precisa que `robo_nfe_download` tenha rodado antes

<!-- runbook-impressao: c1b6619756a2 -->
<!-- runbook-fatos: {"acoes": {"ExtratoIndisponivel": "o robo de extrato ainda nao terminou. Conferir a execucao anterior e reprocessar depois que o arquivo do dia existir.", "SaldoDivergente": "divergencia acima da tolerancia. NAO reprocessar as cegas: abrir chamado para o financeiro e conferir o extrato manualmente.", "ValueError": "arquivo de extrato corrompido. Baixar o extrato de novo."}, "arquivo": "robo_conciliacao.py", "arquivos": [{"acao": "leitura", "caminho": "<caminho>", "modo": "r"}, {"acao": "escrita", "caminho": "<destino>", "modo": "w"}], "cli": [{"ajuda": "data no formato AAAA-MM-DD", "nome": "--data", "obrigatorio": true, "padrao": null}, {"ajuda": "CSV do extrato do dia", "nome": "--extrato", "obrigatorio": false, "padrao": "entradas/extrato.csv"}, {"ajuda": "arquivo de relatorio", "nome": "--relatorio", "obrigatorio": false, "padrao": "saidas/conciliacao.json"}], "depende_de": ["robo_nfe_download"], "efeitos": [{"detalhe": "SQLite em $CONCILIACAO_DB", "tipo": "banco"}, {"detalhe": "CREATE TABLE IF NOT EXISTS conciliacao ( chave TEXT PRIMARY KEY, valor", "tipo": "banco"}, {"detalhe": "INSERT INTO conciliacao (chave, valor, situacao) VALUES (?, ?, ?) ON C", "tipo": "banco"}, {"detalhe": "sobrescreve <destino>", "tipo": "arquivo"}], "endpoints": [{"metodo": "GET", "url": "https://erp.interno.exemplo/api/v2/lancamentos?data=<data>"}], "entrada": "main", "env": [{"nome": "CONCILIACAO_DB", "obrigatorio": true}, {"nome": "ERP_TOKEN", "obrigatorio": true}], "excecoes": ["ExtratoIndisponivel", "SaldoDivergente", "ValueError"], "excecoes_definidas": ["ExtratoIndisponivel", "SaldoDivergente"], "guardado_por_main": true, "idempotencia": {"contraindicios": [], "indicios": ["existe chave de idempotencia no codigo", "verificacao previa: os.path.exists(caminho)", "tabela com PRIMARY KEY declarada", "upsert no SQL (ON CONFLICT / REPLACE)", "sobrescreve (nao acumula) <destino>"], "veredito": "seguro"}, "lacunas": [], "modulo": "robo_conciliacao", "resumo": "Concilia o extrato bancario do dia contra os lancamentos do ERP.", "tem_docstring": true} -->
