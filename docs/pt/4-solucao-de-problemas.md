**Português** | [Español](../es/4-solucion-de-problemas.md) | [English](../en/4-troubleshooting.md)

# 4. Solução de problemas

## No computador

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `Cannot connect to the Docker daemon` ou `error during connect` | Docker Desktop fechado | Abra-o e espere iniciar |
| `port is already allocated` | A porta 8000 está em uso | Use `-p 8001:8000` e abra `http://localhost:8001` |
| `failed to read dockerfile` | Terminal na pasta errada | Volte para a pasta `dmorh` |
| `denied: requested access to the resource is denied` no push | Sem login, ou nome de usuário errado na imagem | Rode `docker login` e confira o nome usado em `-t` |
| `invalid reference format` | Maiúsculas no nome da imagem, ou `SEU_USUARIO` com espaço | Use só letras minúsculas, sem espaços |
| `Chart.yaml file is missing` no Helm | Pasta não encontrada pelo Docker | Rode a partir de `dmorh`, com `"${PWD}/chart:/chart"` entre aspas |
| Erro de `parse` ou `YAML` no Helm | Espaços alterados em `values.yaml` | Compare com o original: `git diff chart/demo-rh/values.yaml` |

## Na importação

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| **Import Framework** não aparece | Usuário sem perfil de administrador | Peça o acesso ao administrador do PCAI |
| A versão do chart já existe | A mesma `version` foi enviada antes | Aumente `version` em `Chart.yaml` e gere outro pacote |
| Status em erro ou que não chega a **Ready** | Muitas vezes a imagem não foi baixada (`ImagePullBackOff`) | Confira `image.repository` e `image.tag`, e se a tag abre no Docker Hub em janela anônima |
| Imagem correta, mas não baixa | O PCAI não tem saída para a internet ou o Docker Hub limitou os downloads | Fale com o administrador. A imagem pode ficar em um registro interno; mude `image.repository` |
| Erro `exec format error` | Imagem criada para outra arquitetura | Refaça a etapa 3 com `--platform linux/amd64` |

Se o administrador tiver `kubectl`, estes comandos mostram a causa exata:

```
kubectl get pods -n demo-rh
```

```
kubectl describe pod -n demo-rh -l app.kubernetes.io/name=demo-rh
```

```
kubectl logs -n demo-rh -l app.kubernetes.io/name=demo-rh
```

## No assistente

Abra `https://demo-rh.<domínio>/agente/status?testar=true` e leia o campo `erro`.

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `url` vem `null` | `llm.baseUrl` vazio | Preencha em **Configure** |
| HTTP 401 ou 403 | Token errado, vencido ou sem permissão | Peça outro token e troque `llm.apiKey` |
| HTTP 404 | URL ou nome do modelo errado | Confira `llm.baseUrl` e `llm.model` |
| Erro de certificado | O pod não confia no certificado do endpoint | Informe `tls.caConfigMap`. Para um teste rápido, `tls.verify: false` |
| Tempo esgotado | Modelo desligado ou iniciando | Tente de novo. Se continuar, aumente `llm.timeoutSeconds` |
| Respostas lentas | Modelo com raciocínio ligado | Experimente `llm.thinking: "false"` |
| O assistente recusa um pedido sobre férias | O modelo classificou o pedido errado | Reformule com o nome ou a matrícula e as datas completas |

## Os agendamentos sumiram

Sem `persistence.enabled`, os dados voltam ao estado inicial sempre que o pod reinicia, inclusive após um **Configure**.
Para mantê-los, use `persistence.enabled: true`.

## Imagem em repositório privado

É preciso ter `kubectl` e um token de acesso do Docker Hub com permissão de leitura.

1. Crie a credencial no namespace da aplicação. O namespace precisa existir.

```
kubectl create secret docker-registry dockerhub -n demo-rh --docker-server=https://index.docker.io/v1/ --docker-username=SEU_USUARIO --docker-password=TOKEN_DO_DOCKER_HUB
```

2. Informe-a nos valores do chart:

```yaml
imagePullSecrets:
  - name: dockerhub
```

---

Voltar ao [início](../../README.md).
