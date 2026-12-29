[Português](../pt/2-como-o-chart-foi-feito.md) | **Español** | [English](../en/2-how-the-chart-was-built.md)

# 2. Cómo se hizo el chart de Helm

Este documento explica las decisiones detrás de la imagen y del chart, para que pueda adaptar **otra** aplicación a PCAI.
Para solo instalar la demo, basta con el [procedimiento](1-procedimiento.md).

## El camino de una solicitud

```
navegador
   │  https://demo-rh.<dominio>
   ▼
gateway Istio de PCAI          ya existe en PCAI
   │
   ▼
VirtualService                 templates/ezua/virtualService.yaml
   │
   ▼
Service                        templates/service.yaml
   │
   ▼
Pod con el contenedor          templates/deployment.yaml
   │  URL y token tomados de values.yaml y del Secret
   ▼
LLM en PCAI
```

## Paso 1: preparar la aplicación

Antes de Helm, la aplicación tuvo que cumplir estos puntos:

| Requisito | Cómo quedó en la demo |
|---|---|
| Configuración por variables de entorno | `app/llm.py` lee `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` y otras |
| API de LLM con el estándar de OpenAI | Usa `/v1/chat/completions` y `/v1/models` |
| Dirección para que Kubernetes sepa si está activa | `GET /health` |
| Forma de probar el LLM sin ver el token | `GET /agente/status?testar=true` |
| Escribir solo en carpetas conocidas | La base de datos queda en `/data` |

## Paso 2: el Dockerfile

Los puntos principales del [Dockerfile](../../Dockerfile):

| Fragmento | Motivo |
|---|---|
| `FROM debian:trixie-slim` | Linux básico y pequeño |
| `python3 -m venv /opt/venv` | Debian no permite instalar paquetes directamente en el Python del sistema |
| `COPY requirements.txt` antes de `COPY app/` | Los cambios en el código no reinstalan las bibliotecas |
| `chown 1000:1000 /data` | El usuario sin privilegios necesita escribir la base de datos |
| `USER 1000` | El contenedor no corre como root |
| `CMD` con `seed_ferias.py --se-preciso` | Crea la base de ejemplo solo si no existe o si es de una versión anterior |

El [.dockerignore](../../.dockerignore) ignora todo, excepto `app/`. Así ningún otro archivo entra en la imagen por error.

## Paso 3: la estructura del chart

```
chart/demo-rh/
  Chart.yaml                  nombre y versiones
  values.yaml                 todo lo que el usuario puede cambiar
  .helmignore                 archivos que no entran en el paquete
  templates/
    _helpers.tpl              nombres y etiquetas usados por los demás archivos
    deployment.yaml           corre el contenedor
    service.yaml              dirección interna
    secret.yaml               guarda el token del LLM
    pvc.yaml                  disco permanente, opcional
    NOTES.txt                 mensaje posterior a la instalación
    ezua/virtualService.yaml  dirección externa en PCAI
```

Helm combina los `templates` con `values.yaml`. Por ejemplo, `{{ .Values.image.tag }}` en un template se convierte en el valor
de `image.tag`. Por eso se puede cambiar el LLM en PCAI sin generar otro paquete.

### Chart.yaml

- `version` es la versión del **chart**. Auméntela con cada cambio en el chart.
- `appVersion` es la versión de la **aplicación**. Se usa como tag de la imagen cuando `image.tag` está vacío.

### values.yaml

Además de lo habitual en cualquier chart, está la sección que usa PCAI:

```yaml
ezua:
  domainName: "${DOMAIN_NAME}"
  autoHelm: false
  virtualService:
    endpoint: "demo-rh.${DOMAIN_NAME}"
    istioGateway: "istio-system/ezaf-gateway"
```

PCAI reemplaza `${DOMAIN_NAME}` por el dominio del entorno y usa `endpoint` como dirección de la aplicación.

### deployment.yaml

- **Una réplica**, con `strategy: Recreate`: la base de datos es un archivo SQLite y no puede tener dos pods escribiendo al mismo tiempo.
- **Etiquetas `hpe-ezua/type` y `hpe-ezua/app`** en el Deployment y en los pods: con ellas, PCAI sigue el estado de la aplicación. Sin ellas, el estado puede quedar en **Unknown**. La documentación de HPE aplica la etiqueta `hpe-ezua/type` con una política de Kyverno; aquí va directamente en los templates.
- **`checksum/llm`**: cambia cuando cambia el token, lo que hace que el pod se reinicie con el token nuevo.
- **Seguridad**: sin root, sin privilegios adicionales y con el sistema de archivos de solo lectura. Solo `/data` y `/tmp` aceptan escritura.
- **`readinessProbe` y `livenessProbe`** consultan `/health`. La primera habilita el tráfico; la segunda reinicia el contenedor si se bloquea.

### secret.yaml

Guarda `llm.apiKey` en un Secret, en lugar de dejarla a la vista en el Deployment. Quien abra **Configure** en PCAI todavía verá el valor
ingresado. Para evitarlo, cree el Secret por separado, con la clave `LLM_API_KEY`, e indique su nombre en `llm.existingSecret`.

### ezua/virtualService.yaml

Publica la aplicación en el gateway de PCAI. Sin él, la aplicación corre, pero no tiene dirección externa.
El `timeout` es alto (300 s) porque un LLM puede tardar en responder.

## Paso 4: validar

| Comando | Qué verifica |
|---|---|
| `helm lint` | Estructura y sintaxis del chart |
| `helm template` | Resultado final, sin instalar |
| `helm package` | Genera el `.tgz` |

La [etapa 5 del procedimiento](1-procedimiento.md#etapa-5-generar-el-paquete-helm) muestra los comandos completos.

## Adaptar a otra aplicación

1. Copie `chart/demo-rh` con el nombre de la nueva aplicación.
2. Reemplace `demo-rh` por el nuevo nombre en `Chart.yaml`, `values.yaml` y en **todos** los templates, incluido `_helpers.tpl`.
3. Ajuste `image.repository`, `image.tag` y el puerto: `containerPort` en `deployment.yaml` y `service.port` en `values.yaml`.
4. Ajuste las variables de entorno en `deployment.yaml` a las que lee su aplicación.
5. Apunte las dos probes a una dirección que su aplicación responda.
6. Conserve las etiquetas `hpe-ezua` y `ezua/virtualService.yaml`.
7. Revise `resources`: la demo usa poca memoria (límite de 512 Mi).
8. Ejecute `helm lint` y `helm template` antes de generar el paquete.

Siguiente documento: [3. Referencia y guion de la demo](3-referencia.md).
