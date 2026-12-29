[Português](README.md) | **Español** | [English](README.en.md)

# Demo de RR. HH. con IA en HPE Private Cloud AI (PCAI)

Aplicación de demostración para programar vacaciones, con un asistente de IA que usa un LLM alojado en PCAI.
Todo corre en **un único contenedor**: pantallas, API, asistente y base de datos SQLite. Los datos son ficticios.

Este repositorio también es material de capacitación: muestra cómo llevar una aplicación desde el código fuente hasta PCAI.

```
código fuente  →  imagen Docker  →  Docker Hub  →  paquete Helm (.tgz)  →  Import Framework de PCAI
```

![Asistente de vacaciones](docs/es/imagenes/asistente.png)

## Por dónde empezar

| Documento | Para qué sirve |
|---|---|
| [1. Procedimiento completo](docs/es/1-procedimiento.md) | Paso a paso, desde `git clone` hasta la aplicación abierta en PCAI. **Empiece aquí.** |
| [2. Cómo se hizo el chart de Helm](docs/es/2-como-se-hizo-el-chart.md) | Explica cada archivo, para que pueda adaptar otra aplicación a PCAI |
| [3. Referencia y guion de la demo](docs/es/3-referencia.md) | Valores del chart, pantallas, guardrails y preguntas para la presentación |
| [4. Solución de problemas](docs/es/4-solucion-de-problemas.md) | Síntomas, causas probables y correcciones |

¿Solo quiere ver la demo en funcionamiento? Importe [`pacote-pronto/demo-rh-0.5.0.tgz`](pacote-pronto/) a partir de la
[etapa 6 del procedimiento](docs/es/1-procedimiento.md#etapa-6-importar-en-pcai). Usa la imagen pública ya publicada.

## Qué hay en el repositorio

```
app/              código de la aplicación (Python/FastAPI, HTML y JavaScript)
Dockerfile        receta de la imagen (debian:trixie-slim + Python)
chart/demo-rh/    chart de Helm, usado para generar el paquete
pacote-pronto/    paquete Helm de ejemplo, ya generado
ferramentas/      scripts que generan la planilla de empleados ficticios
docs/             documentación en portugués (pt), español (es) e inglés (en)
```

Los nombres de carpetas y los comentarios del código están en portugués.

## Avisos

- Es una **demostración**: no tiene inicio de sesión, y quien tenga la URL accede a los datos, todos ficticios. No la use con datos reales.
- Nunca guarde el token del LLM en el repositorio. Se informa en PCAI, durante la importación o después.
