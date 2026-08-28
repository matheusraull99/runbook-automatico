# Runbook - `robo_nfe_download`

> Gerado por analise estatica do proprio codigo. Nao editar a mao:
> rode `python -m runbook gerar` e comite o resultado.

Baixa os XMLs de NF-e do portal e guarda na pasta de entrada.

## 1. Como o robo e chamado

- Arquivo: `robo_nfe_download.py`
- Ponto de entrada: `main()`
- Protegido por `if __name__ == "__main__"`: sim

| Argumento | Obrigatorio | Padrao | Ajuda |
| --- | --- | --- | --- |
| `--competencia` | sim | - | AAAA-MM |
| `--pasta` | nao | `entradas/nfe` | pasta de destino |

## 2. Variaveis de ambiente exigidas

| Variavel | Obrigatoria |
| --- | --- |
| `NFE_CERTIFICADO` | sim |
| `NFE_SENHA` | nao (tem padrao) |

## 3. E seguro rodar de novo?

**INDETERMINADO - o codigo nao permite afirmar**

Indicios a favor:
- verificacao previa: os.path.exists(certificado)
- verificacao previa: os.path.exists(destino)
- sobrescreve (nao acumula) <os.path.join(pasta, chave + '.xml')>

Indicios contra:
- escreve em modo append em <os.path.join(pasta, 'baixados.log')>

Nao da para afirmar pelo codigo. Antes de rodar de novo, conferir manualmente o que ja foi gravado na execucao anterior.

## 4. Efeitos colaterais (o que pode ja ter acontecido)

- **api**: POST https://portal.nfe.exemplo/login
- **arquivo**: sobrescreve <os.path.join(pasta, chave + '.xml')>
- **arquivo**: acrescenta em <os.path.join(pasta, 'baixados.log')>

## 5. Arquivos e endpoints

- escrita `<os.path.join(pasta, chave + '.xml')>` (modo `wb`)
- append `<os.path.join(pasta, 'baixados.log')>` (modo `a`)
- GET `https://portal.nfe.exemplo/api/notas?competencia=<competencia>`
- GET `https://portal.nfe.exemplo/api/xml/<chave>`
- POST `https://portal.nfe.exemplo/login`

## 6. Quando falhar

| Excecao | O que fazer |
| --- | --- |
| `CertificadoVencido` | Certificado A1 vencido ou movido. Renovar com o contador, atualizar NFE_CERTIFICADO e so entao rodar de novo. |
| `PortalIndisponivel` | portal fora do ar. Esperar 30 minutos e rodar de novo. |

## 7. Dependencias e ordem

_Sem dependencia declarada de outro robo._

<!-- runbook-impressao: 1947b92d5a25 -->
<!-- runbook-fatos: {"acoes": {"CertificadoVencido": "Certificado A1 vencido ou movido. Renovar com o contador, atualizar NFE_CERTIFICADO e so entao rodar de novo.", "PortalIndisponivel": "portal fora do ar. Esperar 30 minutos e rodar de novo."}, "arquivo": "robo_nfe_download.py", "arquivos": [{"acao": "escrita", "caminho": "<os.path.join(pasta, chave + '.xml')>", "modo": "wb"}, {"acao": "append", "caminho": "<os.path.join(pasta, 'baixados.log')>", "modo": "a"}], "cli": [{"ajuda": "AAAA-MM", "nome": "--competencia", "obrigatorio": true, "padrao": null}, {"ajuda": "pasta de destino", "nome": "--pasta", "obrigatorio": false, "padrao": "entradas/nfe"}], "depende_de": [], "efeitos": [{"detalhe": "POST https://portal.nfe.exemplo/login", "tipo": "api"}, {"detalhe": "sobrescreve <os.path.join(pasta, chave + '.xml')>", "tipo": "arquivo"}, {"detalhe": "acrescenta em <os.path.join(pasta, 'baixados.log')>", "tipo": "arquivo"}], "endpoints": [{"metodo": "GET", "url": "https://portal.nfe.exemplo/api/notas?competencia=<competencia>"}, {"metodo": "GET", "url": "https://portal.nfe.exemplo/api/xml/<chave>"}, {"metodo": "POST", "url": "https://portal.nfe.exemplo/login"}], "entrada": "main", "env": [{"nome": "NFE_CERTIFICADO", "obrigatorio": true}, {"nome": "NFE_SENHA", "obrigatorio": false}], "excecoes": ["CertificadoVencido", "PortalIndisponivel"], "excecoes_definidas": ["CertificadoVencido", "PortalIndisponivel"], "guardado_por_main": true, "idempotencia": {"contraindicios": ["escreve em modo append em <os.path.join(pasta, 'baixados.log')>"], "indicios": ["verificacao previa: os.path.exists(certificado)", "verificacao previa: os.path.exists(destino)", "sobrescreve (nao acumula) <os.path.join(pasta, chave + '.xml')>"], "veredito": "indeterminado"}, "lacunas": [], "modulo": "robo_nfe_download", "resumo": "Baixa os XMLs de NF-e do portal e guarda na pasta de entrada.", "tem_docstring": true} -->
