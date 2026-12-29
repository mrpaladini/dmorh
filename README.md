**Português** | [Español](README.es.md) | [English](README.en.md)

# Demo de RH com IA no HPE Private Cloud AI (PCAI)

Aplicação de demonstração para agendar férias, com um assistente de IA que usa um LLM hospedado no PCAI.
Tudo roda em **um único container**: telas, API, assistente e banco SQLite. Os dados são fictícios.

Este repositório também é material de treinamento: ele mostra como levar uma aplicação do código-fonte até o PCAI.

```
código-fonte  →  imagem Docker  →  Docker Hub  →  pacote Helm (.tgz)  →  Import Framework do PCAI
```

![Assistente de férias](docs/pt/imagens/assistente.png)

## Por onde começar

| Documento | Para quê |
|---|---|
| [1. Procedimento completo](docs/pt/1-procedimento.md) | Passo a passo, do `git clone` até a aplicação aberta no PCAI. **Comece aqui.** |
| [2. Como o chart Helm foi feito](docs/pt/2-como-o-chart-foi-feito.md) | Explica cada arquivo, para você adaptar outra aplicação ao PCAI |
| [3. Referência e roteiro da demo](docs/pt/3-referencia.md) | Valores do chart, telas, guardrails e perguntas para apresentar |
| [4. Solução de problemas](docs/pt/4-solucao-de-problemas.md) | Sintomas, causas prováveis e correções |

Só quer ver a demo funcionando? Importe [`pacote-pronto/demo-rh-0.5.0.tgz`](pacote-pronto/) a partir da
[etapa 6 do procedimento](docs/pt/1-procedimento.md#etapa-6-importar-no-pcai). Ele usa a imagem pública já publicada.

## O que há no repositório

```
app/              código da aplicação (Python/FastAPI, HTML e JavaScript)
Dockerfile        receita da imagem (debian:trixie-slim + Python)
chart/demo-rh/    chart Helm, usado para gerar o pacote
pacote-pronto/    pacote Helm de exemplo, já gerado
ferramentas/      scripts que geram a planilha de funcionários fictícios
docs/             documentação em português (pt), espanhol (es) e inglês (en)
```

## Avisos

- É uma **demonstração**: não tem login, e quem tiver a URL acessa os dados, todos fictícios. Não use com dados reais.
- Nunca grave o token do LLM no repositório. Ele é informado no PCAI, na importação ou depois.
