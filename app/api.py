"""
API de agendamento de ferias (demo).

Regras de negocio implementadas (simplificadas, para fins de demo):

1. Um funcionario so pode ter ferias agendadas se estiver com status "Ativo".
2. O saldo de ferias de cada ano (2026 a 2028) vem da tabela saldo_ferias
   (dias_direito - dias_usados). As ferias so podem comecar depois de 1 ano
   de casa. Ferias que viram o ano saem do saldo do ano em que comecam.
3. Se o funcionario ja solicitou o adiantamento do 13o salario no ano
   (tabela decimo_terceiro_adiantamento), o sistema informa isso na consulta
   de elegibilidade e impede uma nova solicitacao de adiantamento junto de
   um novo agendamento de ferias no mesmo ano.
4. Agendar ferias exige: funcionario ativo, dias solicitados <= saldo
   disponivel, datas dentro de 2026 a 2028, sem sobreposicao com agendamento
   existente (nao cancelado).

Como rodar:
    python seed_ferias.py      # cria/recria o banco ferias.db com dados de teste
    python -m uvicorn api:app --reload --port 8000

Documentacao interativa (Swagger/OpenAPI) para o agente de IA consumir:
    http://127.0.0.1:8000/docs
    http://127.0.0.1:8000/openapi.json

Autenticacao: header "X-API-Key" com o valor da variavel de ambiente
API_KEY (default "demo-key-ferias-2026", so para fins de demo -- troque em
uso real).
"""

import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date
from typing import Iterator, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from anos import ANOS, FAIXA, agora, ano_atual, hoje
from textos import IDIOMA, IDIOMAS, fmt_data, fmt_dias, t

DB_PATH = os.environ.get("DB_PATH", "ferias.db")
API_KEY = os.environ.get("API_KEY", "demo-key-ferias-2026")

app = FastAPI(
    title="API de Agendamento de Ferias (demo)",
    description=(
        "API de demonstracao para consulta de elegibilidade e agendamento "
        "de ferias de funcionarios, incluindo verificacao de adiantamento "
        f"do 13o salario e saldo de ferias em haver nos anos de {FAIXA}. "
        "Dados 100% ficticios."
    ),
    version="1.4.0",
)


@app.middleware("http")
async def escolher_idioma(request: Request, call_next):
    """Mensagens no idioma do cabecalho X-Idioma (pt, es ou en)."""
    idioma = request.headers.get("X-Idioma", "").lower()
    IDIOMA.set(idioma if idioma in IDIOMAS else "pt")
    return await call_next(request)


app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", include_in_schema=False)
def interface_web():
    """Serve a interface web de simulacao (nao faz parte da API em si)."""
    return FileResponse("static/index.html")


@app.get("/consulta", include_in_schema=False)
def interface_consulta():
    """Serve a tela de consulta com a ficha completa (nao faz parte da API em si)."""
    return FileResponse("static/consulta.html")


@app.get("/agente", include_in_schema=False)
def interface_agente():
    """Serve o portal de chat do agente de IA (nao faz parte da API em si)."""
    return FileResponse("static/agente.html")


# --------------------------------------------------------------------------
# Infra
# --------------------------------------------------------------------------

# Ligado enquanto o assistente de IA atende uma mensagem.
MODO_ASSISTENTE: ContextVar[bool] = ContextVar("MODO_ASSISTENTE", default=False)


def _barrar_ficha(acao, tabela, *_):
    """Guardrail no banco: o assistente nao le a ficha completa, seja qual for o pedido."""
    if acao == sqlite3.SQLITE_READ and tabela == "dados_cadastrais":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    if MODO_ASSISTENTE.get():
        conn.set_authorizer(_barrar_ficha)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def checar_api_key(x_api_key: Optional[str] = Header(default=None)) -> None:
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail=t("api_key"))


# --------------------------------------------------------------------------
# Schemas
# --------------------------------------------------------------------------

class Funcionario(BaseModel):
    matricula: str
    nome: str
    sobrenome: str
    email: str
    data_admissao: str
    status: str
    departamento: Optional[str] = None
    cargo: Optional[str] = None


class SituacaoFerias(BaseModel):
    matricula: str
    ano: int
    status_funcionario: str
    periodo_aquisitivo_inicio: str
    periodo_aquisitivo_fim: str
    dias_direito: int
    dias_usados: int
    dias_disponiveis: int
    adiantamento_13_solicitado: bool
    adiantamento_13_data_solicitacao: Optional[str] = None
    elegivel_para_agendar: bool
    motivo_inelegibilidade: Optional[str] = None


class AgendamentoFeriasIn(BaseModel):
    matricula: str = Field(..., examples=["F0001"])
    data_inicio: date
    data_fim: date
    incluir_adiantamento_13: bool = False


class AgendamentoFerias(BaseModel):
    id: int
    matricula: str
    ano: int
    data_inicio: str
    data_fim: str
    dias: int
    incluir_adiantamento_13: bool
    status: str
    criado_em: str
    origem: str


class AdiantamentoIn(BaseModel):
    ano: int = Field(default_factory=ano_atual)


class ChatMensagemIn(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    mensagem: str
    historico: list[ChatMensagemIn] = []


# --------------------------------------------------------------------------
# Helpers de negocio
# --------------------------------------------------------------------------

def _row_funcionario(conn: sqlite3.Connection, matricula: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM funcionarios WHERE matricula = ?", (matricula,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=t("func_nao_encontrado", m=matricula))
    return row


def _situacao_ferias(conn: sqlite3.Connection, matricula: str, ano: int) -> SituacaoFerias:
    func = _row_funcionario(conn, matricula)

    saldo = conn.execute(
        "SELECT * FROM saldo_ferias WHERE matricula = ? AND ano = ?",
        (matricula, ano),
    ).fetchone()
    if saldo is None:
        raise HTTPException(
            status_code=404,
            detail=t("sem_saldo_cadastrado", m=matricula, ano=ano),
        )

    adto = conn.execute(
        "SELECT * FROM decimo_terceiro_adiantamento WHERE matricula = ? AND ano = ?",
        (matricula, ano),
    ).fetchone()
    adiantamento_solicitado = bool(adto["solicitado"]) if adto else False
    adiantamento_data = adto["data_solicitacao"] if adto else None

    dias_disponiveis = saldo["dias_direito"] - saldo["dias_usados"]

    motivo = None
    if func["status"] != "Ativo":
        motivo = t("nao_ativo")
    elif dias_disponiveis <= 0:
        motivo = t("sem_saldo", ano=ano)

    return SituacaoFerias(
        matricula=matricula,
        ano=ano,
        status_funcionario=func["status"],
        periodo_aquisitivo_inicio=saldo["periodo_aquisitivo_inicio"],
        periodo_aquisitivo_fim=saldo["periodo_aquisitivo_fim"],
        dias_direito=saldo["dias_direito"],
        dias_usados=saldo["dias_usados"],
        dias_disponiveis=dias_disponiveis,
        adiantamento_13_solicitado=adiantamento_solicitado,
        adiantamento_13_data_solicitacao=adiantamento_data,
        elegivel_para_agendar=motivo is None,
        motivo_inelegibilidade=motivo,
    )


# --------------------------------------------------------------------------
# Rotas
# --------------------------------------------------------------------------

@app.get("/health", tags=["infra"])
def health():
    return {"status": "ok"}


@app.get("/hoje", tags=["infra"], summary="Data usada pelo sistema (horario de Brasilia) e anos cobertos")
def data_de_hoje():
    return {"hoje": hoje().isoformat(), "ano": ano_atual(), "anos": ANOS}


@app.get("/funcionarios", response_model=list[Funcionario], tags=["funcionarios"])
def listar_funcionarios(
    status_: Optional[str] = Query(default=None, alias="status"),
    departamento: Optional[str] = None,
    _: None = Depends(checar_api_key),
):
    with get_conn() as conn:
        query = "SELECT * FROM funcionarios WHERE 1=1"
        params: list[str] = []
        if status_:
            query += " AND status = ?"
            params.append(status_)
        if departamento:
            query += " AND departamento = ?"
            params.append(departamento)
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


@app.get("/funcionarios/{matricula}", response_model=Funcionario, tags=["funcionarios"])
def obter_funcionario(matricula: str, _: None = Depends(checar_api_key)):
    with get_conn() as conn:
        return dict(_row_funcionario(conn, matricula))


@app.get(
    "/funcionarios/{matricula}/completo",
    tags=["funcionarios"],
    summary="Ficha completa (dados pessoais, salario e banco), saldos e agendamentos. O assistente de IA nao tem acesso",
)
def ficha_completa(matricula: str, _: None = Depends(checar_api_key)):
    with get_conn() as conn:
        _row_funcionario(conn, matricula)
        ficha = conn.execute(
            "SELECT ficha FROM dados_cadastrais WHERE matricula = ?", (matricula,)
        ).fetchone()["ficha"]
        saldos = [_situacao_ferias(conn, matricula, ano).model_dump() for ano in ANOS]
        agendamentos = conn.execute(
            """SELECT id, ano, data_inicio, data_fim, dias, status FROM agendamentos_ferias
               WHERE matricula = ? ORDER BY data_inicio""",
            (matricula,),
        ).fetchall()
        return {"ficha": json.loads(ficha), "ferias": saldos, "agendamentos": [dict(a) for a in agendamentos]}


@app.get(
    "/funcionarios/{matricula}/ferias/situacao",
    response_model=SituacaoFerias,
    tags=["ferias"],
    summary="Verifica saldo de ferias em haver e status do adiantamento do 13o salario",
)
def situacao_ferias(
    matricula: str,
    ano: Optional[int] = Query(default=None, description="Sem valor, usa o ano atual"),
    _: None = Depends(checar_api_key),
):
    with get_conn() as conn:
        return _situacao_ferias(conn, matricula, ano or ano_atual())


@app.post(
    "/ferias/agendar",
    response_model=AgendamentoFerias,
    status_code=201,
    tags=["ferias"],
    summary="Agenda ferias para um funcionario, validando elegibilidade automaticamente",
)
def agendar_ferias(payload: AgendamentoFeriasIn, _: None = Depends(checar_api_key)):
    if payload.data_fim < payload.data_inicio:
        raise HTTPException(status_code=400, detail=t("fim_antes"))
    if payload.data_inicio.year not in ANOS or payload.data_fim.year not in ANOS:
        raise HTTPException(
            status_code=400,
            detail=t("agenda_faixa", de=ANOS[0], ate=ANOS[-1]),
        )

    dias = (payload.data_fim - payload.data_inicio).days + 1
    ano = payload.data_inicio.year

    with get_conn() as conn:
        situacao = _situacao_ferias(conn, payload.matricula, ano)

        if not situacao.elegivel_para_agendar:
            raise HTTPException(status_code=400, detail=situacao.motivo_inelegibilidade)

        um_ano = conn.execute(
            "SELECT date(data_admissao, '+1 year') FROM funcionarios WHERE matricula = ?",
            (payload.matricula,),
        ).fetchone()[0]
        if payload.data_inicio.isoformat() < um_ano:
            raise HTTPException(
                status_code=400,
                detail=t("um_ano", data=fmt_data(um_ano)),
            )

        if dias > situacao.dias_disponiveis:
            raise HTTPException(
                status_code=400,
                detail=t(
                    "saldo_insuficiente", pedido=fmt_dias(dias), livre=fmt_dias(situacao.dias_disponiveis), ano=ano
                ),
            )

        if payload.incluir_adiantamento_13 and situacao.adiantamento_13_solicitado:
            raise HTTPException(
                status_code=400,
                detail=t("decimo_ja", ano=ano, data=fmt_data(situacao.adiantamento_13_data_solicitacao)),
            )

        conflito = conn.execute(
            """SELECT id FROM agendamentos_ferias
               WHERE matricula = ? AND status != 'cancelada'
               AND NOT (date(?) > date(data_fim) OR date(?) < date(data_inicio))""",
            (payload.matricula, payload.data_inicio.isoformat(), payload.data_fim.isoformat()),
        ).fetchone()
        if conflito:
            raise HTTPException(
                status_code=409,
                detail=t("conflito", id=conflito["id"]),
            )

        criado_em = agora().isoformat(timespec="seconds")
        cursor = conn.execute(
            """INSERT INTO agendamentos_ferias
               (matricula, ano, data_inicio, data_fim, dias, incluir_adiantamento_13,
                status, criado_em, origem)
               VALUES (?, ?, ?, ?, ?, ?, 'confirmada', ?, 'api')""",
            (
                payload.matricula, ano, payload.data_inicio.isoformat(),
                payload.data_fim.isoformat(), dias, int(payload.incluir_adiantamento_13), criado_em,
            ),
        )
        agendamento_id = cursor.lastrowid

        conn.execute(
            "UPDATE saldo_ferias SET dias_usados = dias_usados + ? WHERE matricula = ? AND ano = ?",
            (dias, payload.matricula, ano),
        )

        if payload.incluir_adiantamento_13:
            conn.execute(
                """INSERT INTO decimo_terceiro_adiantamento (matricula, ano, solicitado, data_solicitacao)
                   VALUES (?, ?, 1, ?)
                   ON CONFLICT(matricula, ano) DO UPDATE SET solicitado = 1, data_solicitacao = excluded.data_solicitacao""",
                (payload.matricula, ano, payload.data_inicio.isoformat()),
            )

        conn.commit()

        row = conn.execute(
            "SELECT * FROM agendamentos_ferias WHERE id = ?", (agendamento_id,)
        ).fetchone()
        result = dict(row)
        result["incluir_adiantamento_13"] = bool(result["incluir_adiantamento_13"])
        return result


@app.get("/ferias/agendamentos", response_model=list[AgendamentoFerias], tags=["ferias"])
def listar_agendamentos(
    matricula: Optional[str] = None,
    ano: Optional[int] = None,
    status_: Optional[str] = Query(default=None, alias="status"),
    _: None = Depends(checar_api_key),
):
    with get_conn() as conn:
        query = "SELECT * FROM agendamentos_ferias WHERE 1=1"
        params: list = []
        if matricula:
            query += " AND matricula = ?"
            params.append(matricula)
        if ano:
            query += " AND ano = ?"
            params.append(ano)
        if status_:
            query += " AND status = ?"
            params.append(status_)
        query += " ORDER BY data_inicio"
        rows = conn.execute(query, params).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["incluir_adiantamento_13"] = bool(d["incluir_adiantamento_13"])
            result.append(d)
        return result


@app.post(
    "/ferias/agendamentos/{agendamento_id}/cancelar",
    response_model=AgendamentoFerias,
    tags=["ferias"],
)
def cancelar_agendamento(agendamento_id: int, _: None = Depends(checar_api_key)):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM agendamentos_ferias WHERE id = ?", (agendamento_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=t("ag_nao_encontrado"))
        if row["status"] == "cancelada":
            raise HTTPException(status_code=400, detail=t("ag_ja_cancelado"))

        conn.execute(
            "UPDATE agendamentos_ferias SET status = 'cancelada' WHERE id = ?",
            (agendamento_id,),
        )
        conn.execute(
            "UPDATE saldo_ferias SET dias_usados = dias_usados - ? WHERE matricula = ? AND ano = ?",
            (row["dias"], row["matricula"], row["ano"]),
        )
        conn.commit()

        result = dict(row)
        result["status"] = "cancelada"
        result["incluir_adiantamento_13"] = bool(result["incluir_adiantamento_13"])
        return result


@app.post(
    "/funcionarios/{matricula}/decimo-terceiro/adiantamento",
    tags=["decimo-terceiro"],
    summary="Registra a solicitacao de adiantamento do 13o salario (fora de um agendamento de ferias)",
)
def solicitar_adiantamento_13(
    matricula: str, payload: Optional[AdiantamentoIn] = None, _: None = Depends(checar_api_key)
):
    payload = payload or AdiantamentoIn()
    if payload.ano not in ANOS:
        raise HTTPException(status_code=400, detail=t("cobre_faixa", de=ANOS[0], ate=ANOS[-1]))
    with get_conn() as conn:
        _row_funcionario(conn, matricula)
        existente = conn.execute(
            "SELECT * FROM decimo_terceiro_adiantamento WHERE matricula = ? AND ano = ?",
            (matricula, payload.ano),
        ).fetchone()
        if existente and existente["solicitado"]:
            raise HTTPException(
                status_code=400,
                detail=t("decimo_ja", ano=payload.ano, data=fmt_data(existente["data_solicitacao"])),
            )

        data_solicitacao = hoje().isoformat()
        conn.execute(
            """INSERT INTO decimo_terceiro_adiantamento (matricula, ano, solicitado, data_solicitacao)
               VALUES (?, ?, 1, ?)
               ON CONFLICT(matricula, ano) DO UPDATE SET solicitado = 1, data_solicitacao = excluded.data_solicitacao""",
            (matricula, payload.ano, data_solicitacao),
        )
        conn.commit()
        return {"matricula": matricula, "ano": payload.ano, "solicitado": True, "data_solicitacao": data_solicitacao}


@app.post(
    "/agente/chat",
    tags=["agente"],
    summary="Portal de chat: interpreta a mensagem do usuario via LLM e executa a acao de ferias correspondente",
)
def agente_chat(payload: ChatRequest):
    # Import tardio para evitar ciclo: agente.py faz "import api" no topo, entao
    # so podemos importar processar_mensagem depois que este modulo (api) ja
    # estiver totalmente carregado, o que so acontece quando a rota e chamada.
    from agente import processar_mensagem

    historico = [h.model_dump() for h in payload.historico]
    try:
        return processar_mensagem(payload.mensagem, historico)
    except Exception:
        logging.getLogger("uvicorn.error").exception("Erro ao processar mensagem do chat")
        return {
            "resposta": t("erro_inesperado"),
            "acao_detectada": None,
            "resultado": None,
        }


@app.get("/agente/status", tags=["agente"], summary="Mostra a configuracao do LLM; com testar=true chama o modelo")
def agente_status(testar: bool = False):
    import llm

    return llm.status(testar)
