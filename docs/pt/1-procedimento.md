**Português** | [Español](../es/1-procedimiento.md) | [English](../en/1-procedure.md)

# 1. Procedimento completo: do GitHub ao PCAI

Ao final, a demo estará rodando no seu PCAI, com a **sua** imagem e o **seu** pacote Helm.

| Etapa | Onde | Resultado |
|---|---|---|
| [1. Preparar o computador](#etapa-1-preparar-o-computador) | Seu computador | Ferramentas instaladas |
| [2. Baixar o projeto](#etapa-2-baixar-o-projeto) | Seu computador | Pasta `dmorh` |
| [3. Criar e testar a imagem](#etapa-3-criar-e-testar-a-imagem) | Seu computador | Demo aberta em `localhost` |
| [4. Publicar a imagem](#etapa-4-publicar-a-imagem-no-docker-hub) | Docker Hub | Imagem que o PCAI consegue baixar |
| [5. Gerar o pacote Helm](#etapa-5-gerar-o-pacote-helm) | Seu computador | Arquivo `demo-rh-0.5.0.tgz` |
| [6. Importar no PCAI](#etapa-6-importar-no-pcai) | PCAI | Aplicação instalada |
| [7. Conferir](#etapa-7-conferir-a-instalação) | PCAI | LLM respondendo |
| [8. Mudar depois](#etapa-8-mudar-a-configuração-ou-a-versão) | PCAI | Novo LLM ou nova versão |

**Três termos para começar**

- **Imagem**: a aplicação empacotada com tudo de que precisa para rodar. Um **container** é a imagem em execução.
- **Chart Helm**: os arquivos que dizem ao Kubernetes, a base do PCAI, como rodar essa imagem.
- **Pacote Helm**: o chart compactado em um `.tgz`. É esse arquivo que se envia ao PCAI.

**Como ler os comandos**

- Rode-os no PowerShell (Windows) ou no terminal (Linux e macOS). Eles são iguais nos dois, salvo quando indicado.
- Troque `SEU_USUARIO` pelo seu usuário do Docker Hub, em letras minúsculas.

---

## Etapa 1: preparar o computador

| Você precisa de | Observação |
|---|---|
| [Git](https://git-scm.com/downloads) | Para baixar o projeto |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Precisa estar **aberto** durante o procedimento. No Linux, serve o Docker Engine |
| Conta no [Docker Hub](https://hub.docker.com/) | Gratuita. Anote o nome de usuário |
| Usuário **administrador** no PCAI | Só administradores importam frameworks |
| URL e token do LLM | Peça a quem administra os modelos no seu PCAI. A API deve ser compatível com a da OpenAI |

Não é preciso instalar Python nem Helm: os dois rodam dentro de containers. Também não é preciso ter `kubectl`.

Confira se as ferramentas respondem:

```
git --version
```

```
docker version
```

O segundo comando deve mostrar as seções **Client** e **Server**. Se a **Server** não aparecer, abra o Docker Desktop e espere ele iniciar.

## Etapa 2: baixar o projeto

```
git clone https://github.com/mrpaladini/dmorh.git
```

```
cd dmorh
```

Todos os próximos comandos partem desta pasta, `dmorh`.

## Etapa 3: criar e testar a imagem

**3.1. Crie a imagem.** O ponto no final faz parte do comando.

```
docker build --platform linux/amd64 -t SEU_USUARIO/demo-rh:1.4.0 .
```

- `--platform linux/amd64` gera a imagem para servidores x86. É indispensável em Macs com chip Apple.
- `-t` dá nome e versão à imagem: `usuário/nome:versão`. A versão é chamada de **tag**.

A primeira vez pode levar alguns minutos, porque baixa o Debian e o Python.

**3.2. Rode no seu computador.**

```
docker run --rm -p 8000:8000 SEU_USUARIO/demo-rh:1.4.0
```

Quando aparecer `Uvicorn running on http://0.0.0.0:8000`, abra <http://localhost:8000>. Você deve ver a lista de funcionários:

![Painel manual](imagens/painel.png)

O assistente ainda não responde, porque nenhum LLM foi informado. Para encerrar, volte ao terminal e tecle `Ctrl+C`.

**3.3. Opcional: teste com o LLM.** Só funciona se o seu computador alcançar a URL do LLM.

```
docker run --rm -p 8000:8000 -e LLM_BASE_URL=https://URL-DO-LLM/v1 -e LLM_API_KEY=TOKEN SEU_USUARIO/demo-rh:1.4.0
```

Abra <http://localhost:8000/agente/status?testar=true>. A resposta deve ter `"ok":true`.

## Etapa 4: publicar a imagem no Docker Hub

O PCAI não enxerga o seu computador. Ele baixa a imagem de um registro, que aqui é o Docker Hub.

**4.1. Entre na sua conta.**

```
docker login
```

Siga as instruções da tela para confirmar o acesso no navegador.

**4.2. Envie a imagem.**

```
docker push SEU_USUARIO/demo-rh:1.4.0
```

O repositório `demo-rh` é criado na sua conta no primeiro envio.

**4.3. Confira.** Abra `https://hub.docker.com/r/SEU_USUARIO/demo-rh/tags` em uma janela anônima.
Se a tag `1.4.0` aparecer, a imagem é pública e o PCAI consegue baixá-la sem senha.

> Se o seu repositório for privado, veja [Imagem em repositório privado](4-solucao-de-problemas.md#imagem-em-repositório-privado).

## Etapa 5: gerar o pacote Helm

**5.1. Aponte o chart para a sua imagem.** Abra `chart/demo-rh/values.yaml` em um editor de texto e altere `repository`:

```yaml
image:
  repository: docker.io/SEU_USUARIO/demo-rh
  tag: "1.4.0"
```

Mantenha os espaços do início das linhas: em YAML, eles fazem parte da estrutura.

Deixe `llm.baseUrl` e `llm.apiKey` **vazios**. O token não deve ficar dentro do pacote, que pode ser copiado por outras pessoas.
Ele será informado no PCAI.

**5.2. Valide o chart.**

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 lint demo-rh
```

O resultado esperado é `1 chart(s) linted, 0 chart(s) failed`. O aviso `icon is recommended` pode ser ignorado.

**5.3. Confira o que será instalado.** Este comando mostra os arquivos do Kubernetes já preenchidos, sem instalar nada:

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 template demo-rh demo-rh
```

Procure a linha `image:` e veja se ela traz o seu usuário.

**5.4. Gere o pacote.**

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 package demo-rh
```

O arquivo `demo-rh-0.5.0.tgz` aparece dentro da pasta `chart`. É ele que você vai importar.

> **Já tem o Helm instalado?** Entre na pasta `chart` e use `helm lint demo-rh`, `helm template demo-rh demo-rh` e `helm package demo-rh`.

## Etapa 6: importar no PCAI

Entre no PCAI (HPE AI Essentials) como **administrador**.

1. No menu à esquerda, abra **Tools & Frameworks**.
2. No canto superior direito, clique em **Import Framework**.
3. Preencha o assistente de importação, tela por tela:

| Tela | Campo | O que preencher |
|---|---|---|
| **Framework Details** | Framework Name | `demo-rh` |
| | Version | `0.5.0` |
| | Description | `Demo de RH com assistente de IA` |
| | Category | A que preferir, como **Data Science**. É a seção onde a aplicação vai aparecer |
| | Framework Icon | Qualquer imagem pequena, como um PNG |
| **Framework Chart** | Helm Chart | **Upload New Chart** |
| | Arquivo | `chart/demo-rh-0.5.0.tgz`, gerado na etapa 5 |
| | Namespace | `demo-rh` |
| | Release Name | `demo-rh` |
| | Wait e Debug | Marque os dois: o PCAI espera a aplicação ficar pronta e detalha eventuais erros |
| **Framework Values** | Helm Values (YAML) | A configuração do LLM, como abaixo |
| **Review** | | Confira tudo e clique em **Submit** |

Na tela **Framework Values**, preencha a seção `llm`:

```yaml
llm:
  baseUrl: "https://URL-DO-LLM/v1"
  apiKey: "TOKEN"
  model: ""
```

- `model` vazio faz a aplicação usar o primeiro modelo que o endpoint listar. Se houver mais de um, escreva o nome exato.
- Ainda não tem a URL e o token? Deixe os campos vazios e preencha depois, na [etapa 8](#etapa-8-mudar-a-configuração-ou-a-versão). As telas funcionam; só o assistente fica sem responder.
- Não troque `${DOMAIN_NAME}`: o PCAI substitui esse texto pelo domínio do ambiente.

> Os nomes das telas seguem a [documentação da HPE](https://docs.ezmeral.hpe.com/unified-analytics/15/ManageClusters/importing-applications.html)
> e podem variar um pouco conforme a versão do PCAI.

## Etapa 7: conferir a instalação

1. Em **Tools & Frameworks**, procure o bloco **demo-rh**, com a etiqueta **Imported**. Espere o status **Ready**.
2. Clique em **Open**. O endereço é `https://demo-rh.<domínio do seu PCAI>`.
3. Teste o LLM em `https://demo-rh.<domínio do seu PCAI>/agente/status?testar=true`:

| Resposta | Significado |
|---|---|
| `"ok":true` | O modelo respondeu. Tudo pronto |
| `"ok":false` | O campo `erro` diz o motivo. Veja a [solução de problemas](4-solucao-de-problemas.md) |

4. Abra **Assistente de IA** e pergunte: `Qual o saldo de férias da F0002?`

O [roteiro da demo](3-referencia.md#roteiro-sugerido-para-a-apresentação) traz mais perguntas.

## Etapa 8: mudar a configuração ou a versão

### Trocar a URL, o token ou o modelo

1. Em **Tools & Frameworks**, clique nos três pontos do bloco **demo-rh** e em **Configure**.
2. Altere a seção `llm` e confirme em **Configure**.
3. Espere a aplicação reiniciar e repita o teste da etapa 7.

Não é preciso gerar imagem nem pacote.

> Ao reiniciar, os agendamentos voltam ao estado inicial. Para mantê-los, use `persistence.enabled: true`.
> Veja a [referência](3-referencia.md#valores-do-chart).

### Publicar uma mudança no código

1. Altere os arquivos em `app/`.
2. Repita as etapas 3 e 4 com uma **tag nova**, como `1.4.1`. Se a tag se repetir, o PCAI pode continuar usando a imagem antiga.
3. No PCAI, abra **Configure**, troque `image.tag` para `1.4.1` e confirme.

### Publicar uma mudança no chart

1. Altere os arquivos em `chart/demo-rh/`.
2. Em `chart/demo-rh/Chart.yaml`, aumente `version`, por exemplo para `0.5.1`. O PCAI não aceita a mesma versão duas vezes.
3. Repita a etapa 5 para gerar o novo pacote.
4. No PCAI, abra os três pontos do bloco, escolha **Update**, envie o novo `.tgz` com **Upload** e clique em **Upgrade**.

A atualização não pode ser desfeita. Antes dela, copie os valores que aparecem em **Configure**, para conferir depois se foram mantidos.

### Remover a aplicação

Nos três pontos do bloco, escolha **Delete**.

---

## Lista de conferência

- [ ] `docker version` mostra Client e Server
- [ ] A demo abriu em `http://localhost:8000`
- [ ] A tag aparece no Docker Hub em uma janela anônima
- [ ] `values.yaml` traz o meu usuário em `image.repository`
- [ ] `llm.apiKey` está vazio no arquivo
- [ ] `helm lint` terminou com `0 chart(s) failed`
- [ ] O bloco **demo-rh** está **Ready** no PCAI
- [ ] `/agente/status?testar=true` respondeu `"ok":true`

Próximo documento: [2. Como o chart Helm foi feito](2-como-o-chart-foi-feito.md).
