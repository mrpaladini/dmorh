"""
Cliente do LLM para o HPE Private Cloud AI (PCAI).

Os endpoints do PCAI falam o protocolo da OpenAI (`/v1/chat/completions`), nao
o `/api/generate` do Ollama usado na versao local. Tudo e configurado por
variavel de ambiente, preenchida pelo chart Helm (secao `llm` do values.yaml):

    LLM_BASE_URL      URL do endpoint, ex.: https://<endpoint>/v1
    LLM_API_KEY       token do endpoint
    LLM_MODEL         nome do modelo; vazio = usa o primeiro de GET /v1/models
    LLM_THINKING      "true"/"false" envia enable_thinking (Qwen e similares);
                      vazio = nao envia nada
    LLM_TIMEOUT_S     segundos de espera por chamada
    LLM_VERIFY_TLS    "false" desliga a validacao do certificado
    CA_BUNDLE         caminho de um certificado raiz adicional
"""

import json
import logging
import os
import ssl
import time
import urllib.error
import urllib.request

from textos import t

log = logging.getLogger("uvicorn.error")


class LLMIndisponivelError(Exception):
    """A mensagem e exibida ao usuario: nunca inclua o token nela."""


def normalizar_url(url: str) -> str:
    """Aceita a URL com ou sem /v1, e tambem o caminho completo do chat."""
    url = url.strip().rstrip("/")
    if url.endswith("/chat/completions"):
        url = url[: -len("/chat/completions")]
    if url and not url.endswith("/v1"):
        url += "/v1"
    return url


BASE_URL = normalizar_url(os.environ.get("LLM_BASE_URL", ""))
API_KEY = os.environ.get("LLM_API_KEY", "").strip()
MODELO = os.environ.get("LLM_MODEL", "").strip()
THINKING = os.environ.get("LLM_THINKING", "").strip().lower()
TIMEOUT_S = float(os.environ.get("LLM_TIMEOUT_S", "120"))
VERIFY_TLS = os.environ.get("LLM_VERIFY_TLS", "true").strip().lower() != "false"
CA_BUNDLE = os.environ.get("CA_BUNDLE", "").strip()

_modelo_detectado = ""


def _contexto_tls() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if CA_BUNDLE:
        ctx.load_verify_locations(cafile=CA_BUNDLE)
    if not VERIFY_TLS:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx


def _requisitar(caminho: str, corpo: dict | None = None) -> dict:
    if not BASE_URL:
        raise LLMIndisponivelError(t("llm_sem_url"))
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    try:
        req = urllib.request.Request(
            BASE_URL + caminho,
            data=json.dumps(corpo).encode("utf-8") if corpo is not None else None,
            headers=headers,
        )
        with urllib.request.urlopen(req, timeout=TIMEOUT_S, context=_contexto_tls()) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
        if not isinstance(dados, dict):
            raise ValueError("a resposta nao e um objeto JSON")
        return dados
    except urllib.error.HTTPError as e:
        # O corpo do erro ajuda no diagnostico, mas so vai para o log.
        log.error("LLM respondeu HTTP %s em %s: %s", e.code, caminho, e.read(500))
        dica = t(f"llm_{e.code}" if e.code in (401, 403, 404) else "llm_outro")
        raise LLMIndisponivelError(t("llm_http", c=e.code, dica=dica)) from e
    except OSError as e:  # URLError, timeout, conexao recusada, certificado
        log.error("Falha ao chamar o LLM em %s: %s", caminho, e)
        raise LLMIndisponivelError(t("llm_conexao", url=BASE_URL, e=getattr(e, "reason", None) or e)) from e
    except ValueError as e:  # URL malformada ou resposta que nao e JSON
        log.error("URL ou resposta invalida do LLM em %s: %s", caminho, e)
        raise LLMIndisponivelError(t("llm_nao_json", url=BASE_URL)) from e


def modelo() -> str:
    global _modelo_detectado
    if MODELO:
        return MODELO
    if not _modelo_detectado:
        itens = _requisitar("/models").get("data") or []
        if not itens:
            raise LLMIndisponivelError(t("llm_sem_modelos"))
        _modelo_detectado = itens[0]["id"]
    return _modelo_detectado


def chat(sistema: str, usuario: str) -> str:
    corpo = {
        "model": modelo(),
        "messages": [
            {"role": "system", "content": sistema},
            {"role": "user", "content": usuario},
        ],
        "temperature": 0,
        "stream": False,
    }
    if THINKING in ("true", "false"):
        corpo["chat_template_kwargs"] = {"enable_thinking": THINKING == "true"}
    dados = _requisitar("/chat/completions", corpo)
    try:
        texto = dados["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as e:
        raise LLMIndisponivelError(t("llm_formato")) from e
    # Modelos de raciocinio podem devolver <think>...</think> antes da resposta.
    return texto.rsplit("</think>", 1)[-1].strip()


def status(testar: bool = False) -> dict:
    """Configuracao atual, sem expor o token. testar=True chama o modelo de fato."""
    info = {
        "url": BASE_URL or None,
        "modelo": MODELO or _modelo_detectado or None,
        "token_configurado": bool(API_KEY),
    }
    if testar:
        inicio = time.perf_counter()
        try:
            chat("Responda somente com a palavra ok.", "teste")
            info.update(ok=True, modelo=modelo())
        except LLMIndisponivelError as e:
            info.update(ok=False, erro=str(e))
        info["segundos"] = round(time.perf_counter() - inicio, 2)
    return info
