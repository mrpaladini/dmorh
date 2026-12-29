"""Anos cobertos pela demo e a data de hoje. Usado pela API, pelo agente e pelo seed."""

from datetime import date, datetime, timedelta, timezone

ANOS = (2026, 2027, 2028)
FAIXA = f"{ANOS[0]} a {ANOS[-1]}"
BRASILIA = timezone(timedelta(hours=-3))  # o container roda em UTC


def agora() -> datetime:
    return datetime.now(BRASILIA).replace(tzinfo=None)


def hoje() -> date:
    return agora().date()


def ano_atual() -> int:
    """Ano corrente, limitado aos anos que a demo cobre."""
    return min(max(hoje().year, ANOS[0]), ANOS[-1])
