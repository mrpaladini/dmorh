[Português](../pt/1-procedimento.md) | **Español** | [English](../en/1-procedure.md)

# 1. Procedimiento completo: de GitHub a PCAI

Al terminar, la demo estará corriendo en su PCAI, con **su** imagen y **su** paquete Helm.

| Etapa | Dónde | Resultado |
|---|---|---|
| [1. Preparar la computadora](#etapa-1-preparar-la-computadora) | Su computadora | Herramientas instaladas |
| [2. Descargar el proyecto](#etapa-2-descargar-el-proyecto) | Su computadora | Carpeta `dmorh` |
| [3. Crear y probar la imagen](#etapa-3-crear-y-probar-la-imagen) | Su computadora | Demo abierta en `localhost` |
| [4. Publicar la imagen](#etapa-4-publicar-la-imagen-en-docker-hub) | Docker Hub | Imagen que PCAI puede descargar |
| [5. Generar el paquete Helm](#etapa-5-generar-el-paquete-helm) | Su computadora | Archivo `demo-rh-0.5.0.tgz` |
| [6. Importar en PCAI](#etapa-6-importar-en-pcai) | PCAI | Aplicación instalada |
| [7. Verificar](#etapa-7-verificar-la-instalación) | PCAI | LLM respondiendo |
| [8. Cambiar después](#etapa-8-cambiar-la-configuración-o-la-versión) | PCAI | Nuevo LLM o nueva versión |

**Tres términos para empezar**

- **Imagen**: la aplicación empaquetada con todo lo que necesita para correr. Un **contenedor** es la imagen en ejecución.
- **Chart de Helm**: los archivos que le dicen a Kubernetes, la base de PCAI, cómo correr esa imagen.
- **Paquete Helm**: el chart comprimido en un `.tgz`. Ese es el archivo que se envía a PCAI.

**Cómo leer los comandos**

- Ejecútelos en PowerShell (Windows) o en la terminal (Linux y macOS). Son iguales en ambos, salvo que se indique lo contrario.
- Reemplace `SU_USUARIO` por su usuario de Docker Hub, en minúsculas.

---

## Etapa 1: preparar la computadora

| Necesita | Observación |
|---|---|
| [Git](https://git-scm.com/downloads) | Para descargar el proyecto |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Debe estar **abierto** durante el procedimiento. En Linux, sirve Docker Engine |
| Cuenta en [Docker Hub](https://hub.docker.com/) | Gratuita. Anote el nombre de usuario |
| Usuario **administrador** en PCAI | Solo los administradores importan frameworks |
| URL y token del LLM | Pídalos a quien administra los modelos en su PCAI. La API debe ser compatible con la de OpenAI |

No hace falta instalar Python ni Helm: ambos corren dentro de contenedores. Tampoco se necesita `kubectl`.

Compruebe que las herramientas respondan:

```
git --version
```

```
docker version
```

El segundo comando debe mostrar las secciones **Client** y **Server**. Si no aparece **Server**, abra Docker Desktop y espere a que inicie.

## Etapa 2: descargar el proyecto

```
git clone https://github.com/mrpaladini/dmorh.git
```

```
cd dmorh
```

Todos los comandos siguientes parten de esta carpeta, `dmorh`.

## Etapa 3: crear y probar la imagen

**3.1. Cree la imagen.** El punto final forma parte del comando.

```
docker build --platform linux/amd64 -t SU_USUARIO/demo-rh:1.4.0 .
```

- `--platform linux/amd64` genera la imagen para servidores x86. Es indispensable en Macs con chip Apple.
- `-t` le da nombre y versión a la imagen: `usuario/nombre:versión`. La versión se llama **tag**.

La primera vez puede tardar algunos minutos, porque descarga Debian y Python.

**3.2. Ejecútela en su computadora.**

```
docker run --rm -p 8000:8000 SU_USUARIO/demo-rh:1.4.0
```

Cuando aparezca `Uvicorn running on http://0.0.0.0:8000`, abra <http://localhost:8000>. Debe ver la lista de empleados.
Si la pantalla aparece en portugués, haga clic en la bandera de España, en la esquina superior derecha.

![Panel manual](imagenes/panel.png)

El asistente todavía no responde, porque no se informó ningún LLM. Para salir, vuelva a la terminal y presione `Ctrl+C`.

**3.3. Opcional: pruebe con el LLM.** Solo funciona si su computadora puede acceder a la URL del LLM.

```
docker run --rm -p 8000:8000 -e LLM_BASE_URL=https://URL-DEL-LLM/v1 -e LLM_API_KEY=TOKEN SU_USUARIO/demo-rh:1.4.0
```

Abra <http://localhost:8000/agente/status?testar=true>. La respuesta debe contener `"ok":true`.

## Etapa 4: publicar la imagen en Docker Hub

PCAI no puede ver su computadora. Descarga la imagen desde un registro, que aquí es Docker Hub.

**4.1. Inicie sesión en su cuenta.**

```
docker login
```

Siga las instrucciones de la pantalla para confirmar el acceso en el navegador.

**4.2. Envíe la imagen.**

```
docker push SU_USUARIO/demo-rh:1.4.0
```

El repositorio `demo-rh` se crea en su cuenta con el primer envío.

**4.3. Verifique.** Abra `https://hub.docker.com/r/SU_USUARIO/demo-rh/tags` en una ventana de incógnito.
Si aparece el tag `1.4.0`, la imagen es pública y PCAI puede descargarla sin contraseña.

> Si su repositorio es privado, consulte [Imagen en un repositorio privado](4-solucion-de-problemas.md#imagen-en-un-repositorio-privado).

## Etapa 5: generar el paquete Helm

**5.1. Apunte el chart a su imagen.** Abra `chart/demo-rh/values.yaml` en un editor de texto y cambie `repository`:

```yaml
image:
  repository: docker.io/SU_USUARIO/demo-rh
  tag: "1.4.0"
```

Conserve los espacios al inicio de las líneas: en YAML, forman parte de la estructura.

Deje `llm.baseUrl` y `llm.apiKey` **vacíos**. El token no debe quedar dentro del paquete, que otras personas pueden copiar.
Se informará en PCAI.

**5.2. Valide el chart.**

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 lint demo-rh
```

El resultado esperado es `1 chart(s) linted, 0 chart(s) failed`. Puede ignorar el aviso `icon is recommended`.

**5.3. Revise lo que se va a instalar.** Este comando muestra los archivos de Kubernetes ya completos, sin instalar nada:

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 template demo-rh demo-rh
```

Busque la línea `image:` y compruebe que contenga su usuario.

**5.4. Genere el paquete.**

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 package demo-rh
```

El archivo `demo-rh-0.5.0.tgz` aparece dentro de la carpeta `chart`. Es el que va a importar.

> **¿Ya tiene Helm instalado?** Entre en la carpeta `chart` y use `helm lint demo-rh`, `helm template demo-rh demo-rh` y `helm package demo-rh`.

## Etapa 6: importar en PCAI

Entre en PCAI (HPE AI Essentials) como **administrador**.

1. En el menú de la izquierda, abra **Tools & Frameworks**.
2. En la esquina superior derecha, haga clic en **Import Framework**.
3. Complete el asistente de importación, pantalla por pantalla:

| Pantalla | Campo | Qué ingresar |
|---|---|---|
| **Framework Details** | Framework Name | `demo-rh` |
| | Version | `0.5.0` |
| | Description | `Demo de RR. HH. con asistente de IA` |
| | Category | La que prefiera, como **Data Science**. Es la sección donde aparecerá la aplicación |
| | Framework Icon | Cualquier imagen pequeña, como un PNG |
| **Framework Chart** | Helm Chart | **Upload New Chart** |
| | Archivo | `chart/demo-rh-0.5.0.tgz`, generado en la etapa 5 |
| | Namespace | `demo-rh` |
| | Release Name | `demo-rh` |
| | Wait y Debug | Marque ambos: PCAI espera a que la aplicación esté lista y detalla los errores |
| **Framework Values** | Helm Values (YAML) | La configuración del LLM, como se muestra abajo |
| **Review** | | Revise todo y haga clic en **Submit** |

En la pantalla **Framework Values**, complete la sección `llm`:

```yaml
llm:
  baseUrl: "https://URL-DEL-LLM/v1"
  apiKey: "TOKEN"
  model: ""
```

- Con `model` vacío, la aplicación usa el primer modelo que liste el endpoint. Si hay más de uno, escriba el nombre exacto.
- ¿Todavía no tiene la URL y el token? Deje los campos vacíos y complételos después, en la [etapa 8](#etapa-8-cambiar-la-configuración-o-la-versión). Las pantallas funcionan; solo el asistente queda sin responder.
- No cambie `${DOMAIN_NAME}`: PCAI reemplaza ese texto por el dominio del entorno.

> Los nombres de las pantallas siguen la [documentación de HPE](https://docs.ezmeral.hpe.com/unified-analytics/15/ManageClusters/importing-applications.html)
> y pueden variar un poco según la versión de PCAI.

## Etapa 7: verificar la instalación

1. En **Tools & Frameworks**, busque el mosaico **demo-rh**, con la etiqueta **Imported**. Espere el estado **Ready**.
2. Haga clic en **Open**. La dirección es `https://demo-rh.<dominio de su PCAI>`.
3. Pruebe el LLM en `https://demo-rh.<dominio de su PCAI>/agente/status?testar=true`:

| Respuesta | Significado |
|---|---|
| `"ok":true` | El modelo respondió. Todo listo |
| `"ok":false` | El campo `erro` indica el motivo. Consulte la [solución de problemas](4-solucion-de-problemas.md) |

4. Abra **Asistente de IA** y pregunte: `¿Cuál es el saldo de vacaciones de F0002?`

El [guion de la demo](3-referencia.md#guion-sugerido-para-la-presentación) trae más preguntas.

## Etapa 8: cambiar la configuración o la versión

### Cambiar la URL, el token o el modelo

1. En **Tools & Frameworks**, haga clic en los tres puntos del mosaico **demo-rh** y en **Configure**.
2. Cambie la sección `llm` y confirme en **Configure**.
3. Espere a que la aplicación se reinicie y repita la prueba de la etapa 7.

No hace falta generar la imagen ni el paquete.

> Al reiniciarse, las vacaciones programadas vuelven al estado inicial. Para conservarlas, use `persistence.enabled: true`.
> Consulte la [referencia](3-referencia.md#valores-del-chart).

### Publicar un cambio en el código

1. Modifique los archivos en `app/`.
2. Repita las etapas 3 y 4 con un **tag nuevo**, como `1.4.1`. Si repite el tag, PCAI puede seguir usando la imagen anterior.
3. En PCAI, abra **Configure**, cambie `image.tag` a `1.4.1` y confirme.

### Publicar un cambio en el chart

1. Modifique los archivos en `chart/demo-rh/`.
2. En `chart/demo-rh/Chart.yaml`, aumente `version`, por ejemplo a `0.5.1`. PCAI no acepta la misma versión dos veces.
3. Repita la etapa 5 para generar el nuevo paquete.
4. En PCAI, abra los tres puntos del mosaico, elija **Update**, envíe el nuevo `.tgz` con **Upload** y haga clic en **Upgrade**.

La actualización no se puede deshacer. Antes de hacerla, copie los valores que aparecen en **Configure**, para comprobar después que se conservaron.

### Eliminar la aplicación

En los tres puntos del mosaico, elija **Delete**.

---

## Lista de verificación

- [ ] `docker version` muestra Client y Server
- [ ] La demo abrió en `http://localhost:8000`
- [ ] El tag aparece en Docker Hub en una ventana de incógnito
- [ ] `values.yaml` contiene mi usuario en `image.repository`
- [ ] `llm.apiKey` está vacío en el archivo
- [ ] `helm lint` terminó con `0 chart(s) failed`
- [ ] El mosaico **demo-rh** está **Ready** en PCAI
- [ ] `/agente/status?testar=true` respondió `"ok":true`

Siguiente documento: [2. Cómo se hizo el chart de Helm](2-como-se-hizo-el-chart.md).
