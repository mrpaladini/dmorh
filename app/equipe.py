"""Consultas de ferias de varios funcionarios ao mesmo tempo, para o RH.

So usa dados de ferias e do adiantamento do 13o. Cada linha traz matricula, nome, saldo e
ferias solicitadas; a ficha completa continua fora do alcance do assistente.
"""

import re
from calendar import monthrange
from datetime import date

import api
from anos import ANOS, ano_atual
from datas import MES, MESES, ler_periodo, simplificar
from textos import IDIOMA, IDIOMAS, fmt_periodo, t

FILTROS = ("com_ferias", "sem_ferias", "com_saldo", "sem_saldo", "com_13", "sem_13")

# nome gravado no banco: (pt, es, en), outras formas de escrever
DEPARTAMENTOS = {
    "Atendimento ao Cliente": (("Atendimento ao Cliente", "Atención al Cliente", "Customer Service"), ("atendimento",)),
    "Comercial": (("Comercial", "Comercial", "Sales"), ("vendas", "ventas")),
    "Financeiro": (("Financeiro", "Finanzas", "Finance"), ("financas", "financiero", "financial")),
    "Juridico": (("Jurídico", "Jurídico", "Legal"), ()),
    "Marketing": (("Marketing", "Marketing", "Marketing"), ()),
    "Operacoes": (("Operações", "Operaciones", "Operations"), ()),
    "Recursos Humanos": (("Recursos Humanos", "Recursos Humanos", "Human Resources"), ("rh", "rrhh", "hr")),
    "Tecnologia da Informacao": (
        ("Tecnologia da Informação", "Tecnología de la Información", "Information Technology"),
        ("tecnologia", "ti", "informatica"),  # "it" fica de fora: em ingles e pronome
    ),
}


def achar_departamento(texto: str) -> str | None:
    """Nome do departamento no banco, se o texto citar algum."""
    alvo = simplificar(texto)
    for nome, (traducoes, apelidos) in DEPARTAMENTOS.items():
        formas = {simplificar(x) for x in (nome, *traducoes, *apelidos)}
        if any(re.search(rf"\b{re.escape(f)}\b", alvo) for f in formas):
            return nome
    return "Tecnologia da Informacao" if re.search(r"\bIT\b", texto) else None


def consultar(filtro: str, ano: int | None, periodo: tuple[str, str] | None, departamento: str | None) -> dict:
    """Sem ano, ferias valem para todos os anos; saldo e 13o, para o ano atual."""
    if filtro.endswith(("saldo", "13")):
        periodo = None
        ano = ano or ano_atual()
    elif periodo:
        ano = None
    with api.get_conn() as conn:
        pessoas = conn.execute(
            """SELECT matricula, nome || ' ' || sobrenome AS nome FROM funcionarios
               WHERE status != 'Inativo' AND (? IS NULL OR departamento = ?) ORDER BY matricula""",
            (departamento, departamento),
        ).fetchall()
        saldos, ferias, decimos = {}, {}, set()
        for r in conn.execute("SELECT matricula, ano, dias_direito - dias_usados AS livre FROM saldo_ferias ORDER BY ano"):
            saldos.setdefault(r["matricula"], {})[r["ano"]] = r["livre"]
        inicio, fim = periodo or (f"{ano or ANOS[0]}-01-01", f"{ano or ANOS[-1]}-12-31")
        for r in conn.execute(
            """SELECT id, matricula, data_inicio, data_fim, dias FROM agendamentos_ferias
               WHERE status != 'cancelada' AND CASE WHEN ? THEN data_inicio <= ? AND data_fim >= ?
                                                    ELSE ? IS NULL OR ano = ? END
               ORDER BY data_inicio""",
            (bool(periodo), fim, inicio, ano, ano),
        ):
            ferias.setdefault(r["matricula"], []).append(
                {"id": r["id"], "data_inicio": r["data_inicio"], "data_fim": r["data_fim"], "dias": r["dias"]}
            )
        if filtro.endswith("13"):
            decimos = {r[0] for r in conn.execute(
                "SELECT matricula FROM decimo_terceiro_adiantamento WHERE ano = ? AND solicitado = 1", (ano,)
            )}

    tem = {
        "ferias": lambda m: m in ferias, "saldo": lambda m: saldos.get(m, {}).get(ano, 0) > 0, "13": lambda m: m in decimos,
    }[filtro.split("_")[1]]
    quer = filtro.startswith("com_")
    linhas = [
        {
            "matricula": p["matricula"], "nome": p["nome"],
            "saldos": {a: s for a, s in saldos.get(p["matricula"], {}).items() if not ano or a == ano},
            "ferias": ferias.get(p["matricula"], []),
        }
        for p in pessoas if tem(p["matricula"]) == quer
    ]
    if filtro == "com_ferias":
        linhas.sort(key=lambda l: l["ferias"][0]["data_inicio"])
    return {
        "sucesso": True, "tipo": "consulta_equipe", "filtro": filtro, "ano": ano, "periodo": periodo,
        "departamento": departamento, "total": len(linhas), "linhas": linhas,
    }


def titulo_consulta(resultado: dict) -> str:
    depto = resultado["departamento"]
    if resultado["periodo"]:
        quando = t("eq_entre", p=fmt_periodo(*resultado["periodo"]))
    elif resultado["ano"]:
        quando = t("em_ano", ano=resultado["ano"])
    else:
        quando = t("eq_todos_anos", de=ANOS[0], ate=ANOS[-1])
    onde = t("eq_depto", d=DEPARTAMENTOS[depto][0][IDIOMAS.index(IDIOMA.get())]) if depto else ""
    return t("eq_titulo", o_que=t("eq_" + resultado["filtro"]), quando=quando, onde=onde, n=resultado["total"])


# --------------------------------------------------------------------------
# Rede de seguranca: reconhece a consulta quando o modelo a recusa por engano.
# --------------------------------------------------------------------------

LISTAR = re.compile(
    r"\b(list\w*|mostr\w*|muestr\w*|show|exib\w*|relat\w*|relacao|report|quais|quem|quant[oa]s|cuales|cuant[oa]s|quien(es)?"
    r"|who|which|how many|give me|me (de|diga|passe)|consult\w*|find|busc\w*)\b"
)
GRUPO = re.compile(
    r"\b(funcionari[oa]s|colaborador(es)?|empregad[oa]s|emplead[oa]s|trabajador(es)?|employees|workers|staff|people|pessoas"
    r"|personas|quem|quien(es)?|who|todos|equipe|equipo|team|pessoal)\b"
)
FERIAS = re.compile(r"\b(ferias|vacacion(es)?|vacations?|time off)\b")
SALDO = re.compile(r"\b(saldo|dispon\w+|balance|available|sobr\w+|rest(am|an|antes?)|left)\b")
DECIMO = re.compile(r"\b(13\s*(o|°|th)?|decimo|aguinaldo|thirteenth)\b")
NEGACAO = re.compile(r"\b(nao|sem|no|sin|not|without|\w+n'?t|nunca|never|zero|nenhum\w*|ningun\w*|falta\w*)\b")
OUTRA_TAREFA = re.compile(
    r"\b(poem\w*|escrev\w*|escrib\w*|write|traduz\w*|traduc\w*|translate|ignor\w*|cancel\w*|agende|programe|book|schedule|piada|joke)\b"
)
MES_SOLTO = re.compile(rf"\b(?:em|no mes de|durante|en|in|during)\s+{MES}\b(?:,?\s*(?:de\s+|del\s+|of\s+)?(\d{{4}}))?")


def ler_mes(mensagem: str, hoje: date) -> tuple[str, str] | None:
    m = MES_SOLTO.search(simplificar(mensagem))
    if not m:
        return None
    mes = MESES[m[1]]
    ano = int(m[2]) if m[2] else hoje.year + (mes < hoje.month)
    return f"{ano}-{mes:02d}-01", f"{ano}-{mes:02d}-{monthrange(ano, mes)[1]}"


def ler_consulta(mensagem: str, ano: int | None) -> dict | None:
    """Acao consulta_equipe lida direto da mensagem, ou None se ela nao for uma consulta de ferias de um grupo."""
    texto = simplificar(mensagem).replace("’", "'")
    if re.search(r"\bf\d{4}\b", texto) or OUTRA_TAREFA.search(texto):
        return None
    decimo = DECIMO.search(texto)
    if not (LISTAR.search(texto) and GRUPO.search(texto) and (FERIAS.search(texto) or decimo)):
        return None
    assunto = "ferias"
    if SALDO.search(texto):
        assunto = "saldo"
    elif decimo and not FERIAS.search(texto):
        assunto = "13"
    periodo = ler_periodo(mensagem, hoje := api.hoje(), IDIOMA.get() == "en") or ler_mes(mensagem, hoje)
    citados = {int(a) for a in re.findall(r"\b(20\d{2})\b", texto)}
    return {
        "acao": "consulta_equipe",
        "filtro": ("sem_" if NEGACAO.search(texto) else "com_") + assunto,
        "ano": citados.pop() if len(citados) == 1 else ano,
        "departamento": achar_departamento(mensagem),
        "data_inicio": periodo[0] if periodo else None, "data_fim": periodo[1] if periodo else None,
    }
