**Português** | [Español](../es/2-como-se-hizo-el-chart.md) | [English](../en/2-how-the-chart-was-built.md)

# 2. Como o chart Helm foi feito

Este documento explica as decisões por trás da imagem e do chart, para você adaptar **outra** aplicação ao PCAI.
Para apenas instalar a demo, basta o [procedimento](1-procedimento.md).

## O caminho de uma requisição

```
navegador
   │  https://demo-rh.<domínio>
   ▼
gateway Istio do PCAI          já existe no PCAI
   │
   ▼
VirtualService                 templates/ezua/virtualService.yaml
   │
   ▼
Service                        templates/service.yaml
   │
   ▼
Pod com o container            templates/deployment.yaml
   │  URL e token vindos de values.yaml e do Secret
   ▼
LLM no PCAI
```

## Passo 1: preparar a aplicação

Antes do Helm, a aplicação precisou atender a estes pontos:

| Requisito | Como ficou na demo |
|---|---|
| Configuração por variáveis de ambiente | `app/llm.py` lê `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` e outras |
| API de LLM no padrão OpenAI | Usa `/v1/chat/completions` e `/v1/models` |
| Endereço para o Kubernetes saber se ela está viva | `GET /health` |
| Forma de testar o LLM sem ver o token | `GET /agente/status?testar=true` |
| Gravar só em pastas conhecidas | O banco fica em `/data` |

## Passo 2: o Dockerfile

Os pontos principais do [Dockerfile](../../Dockerfile):

| Trecho | Motivo |
|---|---|
| `FROM debian:trixie-slim` | Linux básico e pequeno |
| `python3 -m venv /opt/venv` | O Debian não deixa instalar pacotes direto no Python do sistema |
| `COPY requirements.txt` antes de `COPY app/` | Mudanças no código não reinstalam as bibliotecas |
| `chown 1000:1000 /data` | O usuário sem privilégios precisa gravar o banco |
| `USER 1000` | O container não roda como root |
| `CMD` com `seed_ferias.py --se-preciso` | Cria o banco de exemplo só se ele não existir ou for de uma versão antiga |

O [.dockerignore](../../.dockerignore) ignora tudo, menos `app/`. Assim nenhum outro arquivo entra na imagem por engano.

## Passo 3: a estrutura do chart

```
chart/demo-rh/
  Chart.yaml                  nome e versões
  values.yaml                 tudo o que o usuário pode alterar
  .helmignore                 arquivos que não entram no pacote
  templates/
    _helpers.tpl              nomes e etiquetas usados pelos outros arquivos
    deployment.yaml           roda o container
    service.yaml              endereço interno
    secret.yaml               guarda o token do LLM
    pvc.yaml                  disco permanente, opcional
    NOTES.txt                 mensagem após a instalação
    ezua/virtualService.yaml  endereço externo no PCAI
```

O Helm junta os `templates` com o `values.yaml`. Por exemplo, `{{ .Values.image.tag }}` em um template vira o valor
de `image.tag`. É por isso que dá para mudar o LLM no PCAI sem gerar outro pacote.

### Chart.yaml

- `version` é a versão do **chart**. Aumente-a a cada mudança no chart.
- `appVersion` é a versão da **aplicação**. Ela vira a tag da imagem quando `image.tag` está vazio.

### values.yaml

Além do comum em qualquer chart, há a seção que o PCAI usa:

```yaml
ezua:
  domainName: "${DOMAIN_NAME}"
  autoHelm: false
  virtualService:
    endpoint: "demo-rh.${DOMAIN_NAME}"
    istioGateway: "istio-system/ezaf-gateway"
```

O PCAI troca `${DOMAIN_NAME}` pelo domínio do ambiente e usa `endpoint` como endereço da aplicação.

### deployment.yaml

- **Uma réplica**, com `strategy: Recreate`: o banco é um arquivo SQLite e não pode ter dois pods gravando ao mesmo tempo.
- **Etiquetas `hpe-ezua/type` e `hpe-ezua/app`** no Deployment e nos pods: com elas, o PCAI acompanha o status da aplicação. Sem elas, o status pode ficar **Unknown**. A documentação da HPE aplica a etiqueta `hpe-ezua/type` com uma política Kyverno; aqui ela vai direto nos templates.
- **`checksum/llm`**: muda quando o token muda, o que faz o pod reiniciar com o token novo.
- **Segurança**: sem root, sem privilégios extras e com o sistema de arquivos somente leitura. Só `/data` e `/tmp` aceitam gravação.
- **`readinessProbe` e `livenessProbe`** chamam `/health`. A primeira libera o tráfego; a segunda reinicia o container travado.

### secret.yaml

Guarda `llm.apiKey` em um Secret, em vez de deixá-la à vista no Deployment. Quem abrir **Configure** no PCAI ainda verá o valor
digitado. Para evitar isso, crie o Secret por fora, com a chave `LLM_API_KEY`, e informe o nome dele em `llm.existingSecret`.

### ezua/virtualService.yaml

Publica a aplicação no gateway do PCAI. Sem ele, a aplicação roda, mas não tem endereço externo.
O `timeout` é alto (300 s) porque um LLM pode demorar a responder.

## Passo 4: validar

| Comando | O que verifica |
|---|---|
| `helm lint` | Estrutura e sintaxe do chart |
| `helm template` | Resultado final, sem instalar |
| `helm package` | Gera o `.tgz` |

A [etapa 5 do procedimento](1-procedimento.md#etapa-5-gerar-o-pacote-helm) mostra os comandos completos.

## Adaptar para outra aplicação

1. Copie `chart/demo-rh` com o nome da nova aplicação.
2. Troque `demo-rh` pelo novo nome em `Chart.yaml`, `values.yaml` e em **todos** os templates, inclusive `_helpers.tpl`.
3. Ajuste `image.repository`, `image.tag` e a porta: `containerPort` em `deployment.yaml` e `service.port` em `values.yaml`.
4. Ajuste as variáveis de ambiente em `deployment.yaml` para as que a sua aplicação lê.
5. Aponte as duas probes para um endereço que a sua aplicação responda.
6. Mantenha as etiquetas `hpe-ezua` e o `ezua/virtualService.yaml`.
7. Reveja `resources`: a demo usa pouca memória (limite de 512 Mi).
8. Rode `helm lint` e `helm template` antes de gerar o pacote.

Próximo documento: [3. Referência e roteiro da demo](3-referencia.md).
