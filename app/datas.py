"""Le datas e duracoes escritas em portugues, espanhol ou ingles.

E a rede de seguranca do agente: quando o modelo nao reconhece um pedido claro de
agendamento, ou nao preenche as datas, elas sao lidas daqui, direto da mensagem.
"""

import re
import unicodedata
from datetime import date, timedelta

NOMES_MESES = (
    ("janeiro", "enero", "january", "jan", "ene"), ("fevereiro", "febrero", "february", "fev", "feb"),
    ("marco", "marzo", "march", "mar"), ("abril", "april", "abr", "apr"), ("maio", "mayo", "may", "mai"),
    ("junho", "junio", "june", "jun"), ("julho", "julio", "july", "jul"), ("agosto", "august", "ago", "aug"),
    ("setembro", "septiembre", "setiembre", "september", "set", "sep", "sept"),
    ("outubro", "octubre", "october", "out", "oct"), ("novembro", "noviembre", "november", "nov"),
    ("dezembro", "diciembre", "december", "dez", "dic", "dec"),
)
MESES = {nome: i for i, nomes in enumerate(NOMES_MESES, 1) for nome in nomes}
MES = "(" + "|".join(sorted(MESES, key=len, reverse=True)) + ")"
DIA = r"(\d{1,2})(?:o|°|st|nd|rd|th)?"
ANO = r"(?:,?\s*(?:de\s+|del\s+|of\s+)?(\d{4}))?"
ATE = r"\s*(?:-|a|ao|al|ate|hasta|e|y|and|to|through|until)\s*(?:o\s+|el\s+|the\s+)?(?:dia\s+)?"

FAIXA_DIA_MES = re.compile(rf"\b{DIA}{ATE}{DIA}\s+(?:de\s+|of\s+)?{MES}\b{ANO}")
FAIXA_MES_DIA = re.compile(rf"\b{MES}\s+{DIA}{ATE}{DIA}\b(?!\s*(?:days?\b|{MES})){ANO}")
DATA = re.compile(
    rf"\b(?P<iso>\d{{4}}-\d{{2}}-\d{{2}})\b"
    rf"|\b(?P<n1>\d{{1,2}})/(?P<n2>\d{{1,2}})(?:/(?P<n3>\d{{4}}))?\b"
    rf"|\b(?P<d1>\d{{1,2}})(?:o|°|st|nd|rd|th)?\s+(?:de\s+|of\s+)?(?P<m1>{MES[1:-1]})\b(?:,?\s*(?:de\s+|del\s+|of\s+)?(?P<a1>\d{{4}}))?"
    rf"|\b(?P<m2>{MES[1:-1]})\s+(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s*(?P<a2>\d{{4}}))?"
)
DURACAO = re.compile(r"\b(\d{1,3})[\s-]*(?:(?:more|extra|additional|vacation|mais|mas|outros|otros)\s+)*(dias?|days?|semanas?|weeks?)\b")
SO_O_FIM = re.compile(r"\b(terminando|termina|ate|voltando|hasta|volviendo|ending|until|returning|back)\b")

AGENDAR = re.compile(r"\b(agend(ar|e|a)|marc(ar|a)|marque|program(ar|e|a)|reserv(ar|e|a)|book|schedule)\b")
# Perguntas, hipoteses e negativas nunca viram agendamento por esta rede de seguranca.
NAO_E_PEDIDO = re.compile(
    r"\?|\b(nao|no|not|don'?t|nunca|never|se|si|if|posso|podemos|puedo|can i|could i|may i"
    r"|qua(l|is|nto|ntos|ntas|ndo)|cua(l|les|nto|ntos|ntas|ndo)|how|what|when|which|cancel\w*|desmarc\w*)\b"
)


def simplificar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


def pede_agendamento(mensagem: str) -> bool:
    """True so para ordens claras, com verbo de agendar e algum numero alem de matricula e ano."""
    texto = simplificar(mensagem)
    numeros = re.sub(r"\bf\d{4}\b|\b\d{4}\b(?!-)", "", texto)
    return bool(AGENDAR.search(texto)) and not NAO_E_PEDIDO.search(texto) and bool(re.search(r"\d", numeros))


def duracao(mensagem: str) -> int | None:
    """Dias pedidos ("5 dias", "2 weeks"), se a mensagem citar uma unica duracao."""
    achados = {int(n) * (7 if u[0] in "sw" else 1) for n, u in DURACAO.findall(simplificar(mensagem))}
    return achados.pop() if len(achados) == 1 else None


def _data(dia: int, mes: int, ano: int | None, hoje: date) -> date:
    if ano:
        return date(ano, mes, dia)
    d = date(hoje.year, mes, dia)
    return d if d >= hoje else date(hoje.year + 1, mes, dia)


def ler_periodo(mensagem: str, hoje: date, mes_primeiro: bool = False) -> tuple[str, str] | None:
    """(inicio, fim) em AAAA-MM-DD, ou None se a mensagem nao for clara."""
    try:
        periodo = _ler_periodo(simplificar(mensagem), hoje, mes_primeiro)
    except ValueError:  # dia que nao existe, como 31 de fevereiro
        return None
    if not periodo or periodo[1] < periodo[0]:
        return None
    return periodo[0].isoformat(), periodo[1].isoformat()


def _ler_periodo(texto: str, hoje: date, mes_primeiro: bool) -> tuple[date, date] | None:
    m = FAIXA_DIA_MES.search(texto)
    if m:
        d1, d2, mes, ano = m.groups()
    else:
        m = FAIXA_MES_DIA.search(texto)
        if m:
            mes, d1, d2, _, ano = m.groups()
    if m:
        inicio = _data(int(d1), MESES[mes], int(ano) if ano else None, hoje)
        return inicio, inicio.replace(day=int(d2))

    datas = []  # (dia, mes, ano ou None)
    for m in DATA.finditer(texto):
        g = m.groupdict()
        if g["iso"]:
            d = date.fromisoformat(g["iso"])
            datas.append((d.day, d.month, d.year))
        elif g["n1"]:
            a, b = int(g["n1"]), int(g["n2"])
            dia, mes = (b, a) if mes_primeiro else (a, b)
            datas.append((dia, mes, int(g["n3"]) if g["n3"] else None))
        else:
            k = "1" if g["d1"] else "2"
            datas.append((int(g["d" + k]), MESES[g["m" + k]], int(g["a" + k]) if g["a" + k] else None))

    if len(datas) == 2:
        (d1, m1, a1), (d2, m2, a2) = datas
        if a2 and not a1:  # "28 de dezembro a 5 de janeiro de 2028"
            a1 = a2 - ((m1, d1) > (m2, d2))
        inicio = _data(d1, m1, a1, hoje)
        if not a2:
            a2 = inicio.year + ((m2, d2) < (m1, d1))
        return inicio, date(a2, m2, d2)

    dias = duracao(texto)
    if len(datas) == 1 and dias and not SO_O_FIM.search(texto):
        inicio = _data(*datas[0], hoje)
        return inicio, inicio + timedelta(days=dias - 1)
    return None
