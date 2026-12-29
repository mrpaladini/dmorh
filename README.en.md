[Português](README.md) | [Español](README.es.md) | **English**

# HR demo with AI on HPE Private Cloud AI (PCAI)

A demo application for scheduling vacations, with an AI assistant that uses an LLM hosted on PCAI.
Everything runs in **a single container**: screens, API, assistant and SQLite database. All data is fictitious.

This repository is also training material: it shows how to take an application from source code to PCAI.

```
source code  →  Docker image  →  Docker Hub  →  Helm package (.tgz)  →  PCAI Import Framework
```

![Vacation assistant](docs/en/images/assistant.png)

## Where to start

| Document | What it is for |
|---|---|
| [1. Complete procedure](docs/en/1-procedure.md) | Step by step, from `git clone` to the application open on PCAI. **Start here.** |
| [2. How the Helm chart was built](docs/en/2-how-the-chart-was-built.md) | Explains each file, so you can adapt another application to PCAI |
| [3. Reference and demo script](docs/en/3-reference.md) | Chart values, screens, guardrails and questions for the presentation |
| [4. Troubleshooting](docs/en/4-troubleshooting.md) | Symptoms, likely causes and fixes |

Just want to see the demo running? Import [`pacote-pronto/demo-rh-0.5.0.tgz`](pacote-pronto/), starting at
[step 6 of the procedure](docs/en/1-procedure.md#step-6-import-into-pcai). It uses the public image that is already published.

## What is in the repository

```
app/              application code (Python/FastAPI, HTML and JavaScript)
Dockerfile        image recipe (debian:trixie-slim + Python)
chart/demo-rh/    Helm chart, used to generate the package
pacote-pronto/    sample Helm package, already generated
ferramentas/      scripts that generate the spreadsheet of fictitious employees
docs/             documentation in Portuguese (pt), Spanish (es) and English (en)
```

Folder names and code comments are in Portuguese.

## Notices

- This is a **demo**: it has no login, and anyone with the URL can access the data, which is all fictitious. Do not use it with real data.
- Never save the LLM token in the repository. You enter it in PCAI, during the import or later.
