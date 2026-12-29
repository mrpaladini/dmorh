[Português](../pt/4-solucao-de-problemas.md) | **Español** | [English](../en/4-troubleshooting.md)

# 4. Solución de problemas

## En la computadora

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `Cannot connect to the Docker daemon` o `error during connect` | Docker Desktop cerrado | Ábralo y espere a que inicie |
| `port is already allocated` | El puerto 8000 está en uso | Use `-p 8001:8000` y abra `http://localhost:8001` |
| `failed to read dockerfile` | Terminal en la carpeta equivocada | Vuelva a la carpeta `dmorh` |
| `denied: requested access to the resource is denied` en el push | Sin sesión iniciada, o usuario incorrecto en la imagen | Ejecute `docker login` y revise el nombre usado en `-t` |
| `invalid reference format` | Mayúsculas en el nombre de la imagen, o `SU_USUARIO` con espacios | Use solo minúsculas, sin espacios |
| `Chart.yaml file is missing` en Helm | Docker no encontró la carpeta | Ejecute desde `dmorh`, con `"${PWD}/chart:/chart"` entre comillas |
| Error de `parse` o `YAML` en Helm | Espacios modificados en `values.yaml` | Compare con el original: `git diff chart/demo-rh/values.yaml` |

## En la importación

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| **Import Framework** no aparece | Usuario sin perfil de administrador | Pida el acceso al administrador de PCAI |
| La versión del chart ya existe | La misma `version` ya se había enviado | Aumente `version` en `Chart.yaml` y genere otro paquete |
| Estado con error o que no llega a **Ready** | Muchas veces no se descargó la imagen (`ImagePullBackOff`) | Revise `image.repository` e `image.tag`, y si el tag abre en Docker Hub en una ventana de incógnito |
| La imagen es correcta, pero no se descarga | PCAI no tiene salida a internet o Docker Hub limitó las descargas | Hable con el administrador. La imagen puede estar en un registro interno; cambie `image.repository` |
| Error `exec format error` | Imagen creada para otra arquitectura | Repita la etapa 3 con `--platform linux/amd64` |

Si el administrador tiene `kubectl`, estos comandos muestran la causa exacta:

```
kubectl get pods -n demo-rh
```

```
kubectl describe pod -n demo-rh -l app.kubernetes.io/name=demo-rh
```

```
kubectl logs -n demo-rh -l app.kubernetes.io/name=demo-rh
```

## En el asistente

Abra `https://demo-rh.<dominio>/agente/status?testar=true` y lea el campo `erro`.

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `url` aparece como `null` | `llm.baseUrl` vacío | Complételo en **Configure** |
| HTTP 401 o 403 | Token incorrecto, vencido o sin permiso | Pida otro token y cambie `llm.apiKey` |
| HTTP 404 | URL o nombre del modelo incorrecto | Revise `llm.baseUrl` y `llm.model` |
| Error de certificado | El pod no confía en el certificado del endpoint | Informe `tls.caConfigMap`. Para una prueba rápida, `tls.verify: false` |
| Tiempo agotado | Modelo apagado o iniciando | Intente de nuevo. Si continúa, aumente `llm.timeoutSeconds` |
| Respuestas lentas | Modelo con el razonamiento activado | Pruebe `llm.thinking: "false"` |
| El asistente rechaza un pedido sobre vacaciones | El modelo clasificó mal el pedido | Reformule con el nombre o el número del empleado y las fechas completas |

## Desaparecieron las vacaciones programadas

Sin `persistence.enabled`, los datos vuelven al estado inicial cada vez que el pod se reinicia, incluso después de un **Configure**.
Para conservarlos, use `persistence.enabled: true`.

## Imagen en un repositorio privado

Se necesita `kubectl` y un token de acceso de Docker Hub con permiso de lectura.

1. Cree la credencial en el namespace de la aplicación. El namespace debe existir.

```
kubectl create secret docker-registry dockerhub -n demo-rh --docker-server=https://index.docker.io/v1/ --docker-username=SU_USUARIO --docker-password=TOKEN_DE_DOCKER_HUB
```

2. Indíquela en los valores del chart:

```yaml
imagePullSecrets:
  - name: dockerhub
```

---

Volver al [inicio](../../README.es.md).
