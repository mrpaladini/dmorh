[Português](../pt/2-como-o-chart-foi-feito.md) | [Español](../es/2-como-se-hizo-el-chart.md) | **English**

# 2. How the Helm chart was built

This document explains the decisions behind the image and the chart, so you can adapt **another** application to PCAI.
To simply install the demo, the [procedure](1-procedure.md) is enough.

## The path of a request

```
browser
   │  https://demo-rh.<domain>
   ▼
PCAI Istio gateway             already exists in PCAI
   │
   ▼
VirtualService                 templates/ezua/virtualService.yaml
   │
   ▼
Service                        templates/service.yaml
   │
   ▼
Pod with the container         templates/deployment.yaml
   │  URL and token from values.yaml and the Secret
   ▼
LLM on PCAI
```

## Part 1: prepare the application

Before Helm, the application had to meet these requirements:

| Requirement | How the demo does it |
|---|---|
| Configuration through environment variables | `app/llm.py` reads `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` and others |
| LLM API in the OpenAI format | Uses `/v1/chat/completions` and `/v1/models` |
| An address for Kubernetes to check that it is alive | `GET /health` |
| A way to test the LLM without seeing the token | `GET /agente/status?testar=true` |
| Write only to known folders | The database is in `/data` |

## Part 2: the Dockerfile

The main points of the [Dockerfile](../../Dockerfile):

| Excerpt | Reason |
|---|---|
| `FROM debian:trixie-slim` | Small, basic Linux |
| `python3 -m venv /opt/venv` | Debian does not allow installing packages directly into the system Python |
| `COPY requirements.txt` before `COPY app/` | Code changes do not reinstall the libraries |
| `chown 1000:1000 /data` | The unprivileged user needs to write the database |
| `USER 1000` | The container does not run as root |
| `CMD` with `seed_ferias.py --se-preciso` | Creates the sample database only if it does not exist or is from an older version |

The [.dockerignore](../../.dockerignore) ignores everything except `app/`. This keeps any other file from entering the image by mistake.

## Part 3: the chart structure

```
chart/demo-rh/
  Chart.yaml                  name and versions
  values.yaml                 everything the user can change
  .helmignore                 files left out of the package
  templates/
    _helpers.tpl              names and labels used by the other files
    deployment.yaml           runs the container
    service.yaml              internal address
    secret.yaml               stores the LLM token
    pvc.yaml                  permanent disk, optional
    NOTES.txt                 message shown after installation
    ezua/virtualService.yaml  external address on PCAI
```

Helm combines the `templates` with `values.yaml`. For example, `{{ .Values.image.tag }}` in a template becomes the value
of `image.tag`. That is why you can change the LLM in PCAI without generating another package.

### Chart.yaml

- `version` is the **chart** version. Increase it with every chart change.
- `appVersion` is the **application** version. It becomes the image tag when `image.tag` is empty.

### values.yaml

Besides what is common to any chart, there is the section PCAI uses:

```yaml
ezua:
  domainName: "${DOMAIN_NAME}"
  autoHelm: false
  virtualService:
    endpoint: "demo-rh.${DOMAIN_NAME}"
    istioGateway: "istio-system/ezaf-gateway"
```

PCAI replaces `${DOMAIN_NAME}` with the domain of the environment and uses `endpoint` as the application address.

### deployment.yaml

- **One replica**, with `strategy: Recreate`: the database is a SQLite file and cannot have two pods writing at the same time.
- **`hpe-ezua/type` and `hpe-ezua/app` labels** on the Deployment and the pods: they let PCAI track the application status. Without them, the status may stay **Unknown**. The HPE documentation applies the `hpe-ezua/type` label with a Kyverno policy; here it goes directly in the templates.
- **`checksum/llm`**: changes when the token changes, which makes the pod restart with the new token.
- **Security**: no root, no extra privileges and a read-only file system. Only `/data` and `/tmp` are writable.
- **`readinessProbe` and `livenessProbe`** call `/health`. The first one allows traffic; the second one restarts the container if it hangs.

### secret.yaml

Stores `llm.apiKey` in a Secret, instead of leaving it visible in the Deployment. Anyone who opens **Configure** in PCAI will still see the value
that was entered. To avoid this, create the Secret separately, with the key `LLM_API_KEY`, and enter its name in `llm.existingSecret`.

### ezua/virtualService.yaml

Publishes the application on the PCAI gateway. Without it, the application runs but has no external address.
The `timeout` is long (300 s) because an LLM can take a while to respond.

## Part 4: validate

| Command | What it checks |
|---|---|
| `helm lint` | Chart structure and syntax |
| `helm template` | Final result, without installing |
| `helm package` | Generates the `.tgz` |

[Step 5 of the procedure](1-procedure.md#step-5-generate-the-helm-package) shows the complete commands.

## Adapt it to another application

1. Copy `chart/demo-rh` and give the copy the name of the new application.
2. Replace `demo-rh` with the new name in `Chart.yaml`, `values.yaml` and **all** the templates, including `_helpers.tpl`.
3. Adjust `image.repository`, `image.tag` and the port: `containerPort` in `deployment.yaml` and `service.port` in `values.yaml`.
4. Adjust the environment variables in `deployment.yaml` to the ones your application reads.
5. Point both probes to an address your application responds to.
6. Keep the `hpe-ezua` labels and `ezua/virtualService.yaml`.
7. Review `resources`: the demo uses little memory (512 Mi limit).
8. Run `helm lint` and `helm template` before generating the package.

Next document: [3. Reference and demo script](3-reference.md).
