# runbook-automatico

Gera o runbook operacional de um robô a partir do próprio código, por análise
estática (`ast`), e depois **falha no CI** se o runbook comitado deixou de
descrever o código. Python 3.11+, biblioteca padrão pura.

## O problema

O robô roda há dois anos. Quem escreveu saiu da empresa. São 3h da manhã, ele
caiu no meio do processamento e a pessoa de plantão precisa decidir uma única
coisa: **posso rodar de novo?**

A documentação, se existe, mente. Ela mente porque foi escrita à mão num dia em
que o código era outro: a variável de ambiente mudou de nome, alguém trocou o
`INSERT` por um `upsert`, alguém acrescentou um envio de e-mail no meio do laço.
Nada disso volta para o wiki. O runbook é o único artefato de engenharia que
todo mundo concorda que é importante e ninguém atualiza — porque atualizar
depende de disciplina humana, e disciplina humana não sobrevive a duas
mudanças de time.

A saída é parar de escrever runbook. O código já sabe qual variável ele lê, qual
arquivo ele escreve, qual endpoint ele chama e qual exceção ele levanta. Falta
alguém perguntar isso ao código — e falhar o build quando a resposta muda.

## O que ele extrai

Nada aqui importa ou executa o robô: o módulo é lido como texto e percorrido
como árvore sintática. Dá para analisar um robô que exige certificado, banco e
VPN sem ter nenhum dos três.

- **Ponto de entrada** e argumentos de CLI (obrigatórios, padrões, ajuda).
- **Variáveis de ambiente**, separando `os.environ["X"]` (obrigatória) de
  `os.getenv("X", padrão)` (opcional).
- **Arquivos** lidos, sobrescritos e abertos em modo append.
- **Endpoints externos**, com o método real (`Request(..., method=)` ou `data=`
  presente ⇒ POST), inclusive quando a URL é montada numa variável antes.
- **Exceções levantadas** e as classes de exceção definidas no módulo.
- **Efeitos colaterais** classificados em banco, arquivo, e-mail e API.
- **Dependências e ordem**: a seção `Depende de:` da docstring vira ordenação
  topológica entre os robôs.

## As três perguntas do plantão

**1. O que fazer quando falhar?** Cada exceção levantada é casada com a ação
recomendada, lida da seção `Falhas:` da docstring ou de `anotacoes.json`. O que
o gerador entrega de mais útil não é a lista das exceções documentadas: é a
lista das que **não** têm ação escrita. Essa é a lacuna real.

**2. É seguro rodar de novo?** O gerador procura indícios de idempotência
(chave de idempotência no código, `ON CONFLICT` / `INSERT OR REPLACE`,
`PRIMARY KEY`, verificação prévia com `exists`, escrita que sobrescreve) e
contraindícios (`INSERT` sem cláusula de conflito, modo append, envio de
e-mail, `POST` de negócio sem chave). Classifica em `seguro`, `inseguro` e
`indeterminado` — e o `indeterminado` é a parte honesta: quando os sinais se
contradizem, ele diz que não dá para afirmar em vez de chutar um "sim".

**3. O que já pode ter acontecido antes da queda?** A lista de efeitos externos,
para a pessoa saber se o e-mail já saiu e se a linha já foi gravada.

## Como rodar

```bash
python demo.py                                  # demonstração completa
python -m runbook gerar --robos robos --saida runbooks
python -m runbook --verificar --saida runbooks  # devolve 1 se desatualizado
python -m unittest discover -s tests -t . -v
```

Saída: um `RUNBOOK-<robo>.md` por robô (pronto para colar no repositório) e um
`runbook.html` autocontido, sem CDN.

## O fecho: `--verificar` como teste de CI

Cada Markdown gerado carrega no rodapé, em comentário HTML, a impressão digital
dos fatos extraídos e os fatos em si. O `--verificar` re-extrai do código,
compara e, se mudou, imprime **o que** mudou (variável nova, exceção nova,
veredito de idempotência que virou de `seguro` para `inseguro`) e devolve 1.

É isso que quebra o ciclo: mexeu no robô e não regerou o runbook, o pipeline
reprova o commit. A documentação para de depender de disciplina.

## Robôs de exemplo

Três robôs fictícios com qualidades de documentação de propósito diferentes:

| robô | documentação | veredito |
| --- | --- | --- |
| `robo_conciliacao` | docstring estruturada completa | seguro |
| `robo_nfe_download` | parcial (uma exceção documentada, outra só em `anotacoes.json`) | indeterminado |
| `robo_faturamento` | nenhuma | inseguro |

## Decisões de projeto

- **Análise estática, não execução.** Importar o robô para inspecioná-lo exigiria
  as credenciais dele e poderia disparar efeito colateral no import. `ast` lê o
  arquivo e pronto.
- **`indeterminado` é resposta válida.** Um gerador que sempre crava "seguro" ou
  "inseguro" é pior que nenhum: às 3h da manhã, um palpite com cara de veredito
  faz mais estrago que um "não sei, confira o que foi gravado".
- **Fatos embutidos no Markdown.** Guardar só o hash diria *que* mudou; guardar
  os fatos permite dizer *o que* mudou, que é o que faz o CI ser útil em vez de
  irritante.
- **Anotações fora do código.** Nem toda ação de plantão cabe em docstring (robô
  de terceiro, código que ninguém quer tocar), então `anotacoes.json` completa o
  que faltar sem exigir alterar o robô.
- **Zero dependência.** `ast`, `argparse`, `hashlib`, `json`, `html`. Roda em
  qualquer servidor que já rode os robôs.

## Limitações

- Só enxerga o que está escrito literalmente: URL montada em tempo de execução
  a partir de config vira `<expr>` em vez de endereço.
- Idempotência é heurística sobre indícios, não prova formal. O veredito
  `seguro` diz "os indícios apontam para isso", não "é matematicamente idempotente".
- Não segue chamada entre módulos: cada robô é analisado sozinho.
- Reconhece `sqlite3`, `smtplib` e `urllib.request` da biblioteca padrão; outros
  clientes (drivers de banco, SDKs) precisariam de regras novas.

## Por que isso importa numa vaga de RPA

Automação em produção morre de duas coisas: ninguém sabe operar o robô do
colega, e a documentação envelhece calada. Este projeto ataca as duas com a
mesma peça — o runbook nasce do código e o CI garante que ele continue nascendo.
É a diferença entre entregar um robô e entregar um robô que outra pessoa
consegue plantonar.
