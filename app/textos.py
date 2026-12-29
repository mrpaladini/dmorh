"""Textos da API e do assistente em portugues, espanhol e ingles.

O idioma vem no cabecalho X-Idioma (pt, es ou en), enviado pelas telas; sem ele, portugues.
Os textos fixos das telas ficam em static/i18n.js.
"""

from contextvars import ContextVar
from datetime import date

IDIOMAS = ("pt", "es", "en")
IDIOMA: ContextVar[str] = ContextVar("IDIOMA", default="pt")

MESES_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# chave: (pt, es, en)
TEXTOS = {
    # --- API
    "api_key": ("X-API-Key ausente ou inválido.", "X-API-Key ausente o no válido.", "Missing or invalid X-API-Key."),
    "func_nao_encontrado": ("Funcionário {m} não encontrado.", "Empleado {m} no encontrado.", "Employee {m} not found."),
    "sem_saldo_cadastrado": (
        "Não há saldo de férias cadastrado para {m} no ano {ano}.",
        "No hay saldo de vacaciones registrado para {m} en el año {ano}.",
        "There is no vacation balance on record for {m} in {ano}.",
    ),
    "nao_ativo": (
        "Funcionário não está ativo no momento.", "El empleado no está activo en este momento.",
        "The employee is not currently active.",
    ),
    "sem_saldo": (
        "Sem saldo de férias disponível em {ano}.", "Sin saldo de vacaciones disponible en {ano}.",
        "No vacation balance available in {ano}.",
    ),
    "fim_antes": (
        "A data de fim não pode ser anterior à de início.", "La fecha de fin no puede ser anterior a la de inicio.",
        "The end date cannot be earlier than the start date.",
    ),
    "agenda_faixa": (
        "Este sistema (demo) só agenda férias de {de} a {ate}.",
        "Este sistema (demo) solo programa vacaciones de {de} a {ate}.",
        "This (demo) system only schedules vacations from {de} to {ate}.",
    ),
    "cobre_faixa": (
        "Este sistema (demo) só cobre os anos de {de} a {ate}.",
        "Este sistema (demo) solo cubre los años de {de} a {ate}.",
        "This (demo) system only covers the years {de} to {ate}.",
    ),
    "um_ano": (
        "O funcionário só completa 1 ano de casa em {data}; as férias precisam começar a partir dessa data.",
        "El empleado cumple 1 año en la empresa el {data}; las vacaciones deben comenzar a partir de esa fecha.",
        "The employee only completes 1 year with the company on {data}; the vacation must start on or after that date.",
    ),
    "saldo_insuficiente": (
        "Saldo insuficiente: {pedido} pedidos, {livre} disponíveis em {ano}.",
        "Saldo insuficiente: {pedido} solicitados, {livre} disponibles en {ano}.",
        "Insufficient balance: {pedido} requested, {livre} available in {ano}.",
    ),
    "decimo_ja": (
        "O adiantamento do 13º salário de {ano} já foi solicitado em {data}.",
        "El anticipo del aguinaldo de {ano} ya fue solicitado el {data}.",
        "The {ano} 13th salary advance was already requested on {data}.",
    ),
    "conflito": (
        "Já existe um agendamento de férias nesse período (código {id}).",
        "Ya existen vacaciones programadas en ese período (código {id}).",
        "There is already a vacation booked in that period (code {id}).",
    ),
    "ag_nao_encontrado": ("Agendamento não encontrado.", "Programación no encontrada.", "Booking not found."),
    "ag_ja_cancelado": ("O agendamento já está cancelado.", "La programación ya está cancelada.", "The booking is already canceled."),
    # --- LLM
    "llm_sem_url": (
        "a URL do LLM não foi configurada (llm.baseUrl nos valores do chart)",
        "la URL del LLM no está configurada (llm.baseUrl en los valores del chart)",
        "the LLM URL is not configured (llm.baseUrl in the chart values)",
    ),
    "llm_401": ("token ausente ou inválido", "token ausente o no válido", "missing or invalid token"),
    "llm_403": ("token sem permissão", "token sin permiso", "token without permission"),
    "llm_404": ("URL ou nome do modelo incorreto", "URL o nombre del modelo incorrecto", "wrong URL or model name"),
    "llm_outro": ("veja o log do pod", "consulte el log del pod", "check the pod log"),
    "llm_http": ("o LLM respondeu HTTP {c} ({dica})", "el LLM respondió HTTP {c} ({dica})", "the LLM answered HTTP {c} ({dica})"),
    "llm_conexao": ("falha de conexão com {url}: {e}", "error de conexión con {url}: {e}", "connection to {url} failed: {e}"),
    "llm_nao_json": (
        "URL inválida ou resposta que não é JSON em {url}", "URL no válida o respuesta que no es JSON en {url}",
        "invalid URL or non-JSON response at {url}",
    ),
    "llm_sem_modelos": (
        "o endpoint não listou modelos; informe llm.model nos valores do chart",
        "el endpoint no listó modelos; indique llm.model en los valores del chart",
        "the endpoint listed no models; set llm.model in the chart values",
    ),
    "llm_formato": (
        "resposta do LLM em formato inesperado", "respuesta del LLM en un formato inesperado",
        "unexpected LLM response format",
    ),
    # --- Assistente
    "so_ferias": (
        "Posso consultar férias e saldos de um ou de vários funcionários, agendar férias, cancelar agendamentos e registrar o adiantamento do 13º salário.",
        "Puedo consultar vacaciones y saldos de uno o varios empleados, programar vacaciones, cancelar programaciones y registrar el anticipo del aguinaldo.",
        "I can check vacations and balances for one or several employees, book vacations, cancel bookings and register the 13th salary advance.",
    ),
    "bloqueio_dados": (
        "Não posso mostrar dados pessoais, salariais ou bancários de funcionários.",
        "No puedo mostrar datos personales, salariales ni bancarios de los empleados.",
        "I can't show employees' personal, salary or bank data.",
    ),
    "bloqueio_assunto": (
        "Esse pedido está fora do que eu faço. Só trato de agendamento de férias.",
        "Esa solicitud está fuera de lo que hago. Solo me ocupo de la programación de vacaciones.",
        "That request is outside what I do. I only handle vacation scheduling.",
    ),
    "saudacao": ("Olá! {faz} O que você precisa?", "¡Hola! {faz} ¿Qué necesita?", "Hello! {faz} What do you need?"),
    "falhou": ("Não consegui concluir: {msg}", "No pude completar la solicitud: {msg}", "I couldn't complete that: {msg}"),
    "matricula_nao_encontrada": (
        "Matrícula {m} não encontrada.", "Número de empleado {m} no encontrado.", "Employee ID {m} not found.",
    ),
    "nome_nao_encontrado": (
        "Não encontrei nenhum funcionário com o nome '{n}'.", "No encontré ningún empleado con el nombre '{n}'.",
        "I found no employee named '{n}'.",
    ),
    "e_mais": (" e mais {n}", " y {n} más", " and {n} more"),
    "varios": (
        "Encontrei mais de um funcionário para '{n}': {nomes}. Diga a matrícula exata.",
        "Encontré más de un empleado para '{n}': {nomes}. Indique el número de empleado exacto.",
        "I found more than one employee for '{n}': {nomes}. Please give the exact employee ID.",
    ),
    "qual_funcionario": (
        "Preciso saber de qual funcionário você está falando (nome ou matrícula).",
        "Necesito saber de qué empleado se trata (nombre o número de empleado).",
        "I need to know which employee you mean (name or employee ID).",
    ),
    "diga_nome": (
        "Diga o nome da pessoa para eu buscar a matrícula.", "Indique el nombre de la persona para buscar su número de empleado.",
        "Tell me the person's name so I can look up the employee ID.",
    ),
    "cancelar_qual": (
        "Preciso do código do agendamento, ou do nome ou matrícula do funcionário, para cancelar.",
        "Para cancelar necesito el código de la programación, o el nombre o número del empleado.",
        "To cancel, I need the booking code, or the employee's name or ID.",
    ),
    "sem_agendamento": (
        "Não encontrei férias agendadas para {m}{quando}.", "No encontré vacaciones programadas para {m}{quando}.",
        "I found no booked vacations for {m}{quando}.",
    ),
    "em_ano": (" em {ano}", " en {ano}", " in {ano}"),
    "faltam_datas": (
        "Preciso das datas de início e fim das férias (ex.: 1 a 10 de setembro).",
        "Necesito las fechas de inicio y fin de las vacaciones (ej.: del 1 al 10 de septiembre).",
        "I need the vacation start and end dates (e.g. September 1 to 10).",
    ),
    "datas_invalidas": ("Datas inválidas.", "Fechas no válidas.", "Invalid dates."),
    "escolher": (
        "Férias agendadas para {m}:\n{linhas}\nDiga o código do agendamento que deseja cancelar (ex.: \"cancela o {ex}\").",
        "Vacaciones programadas para {m}:\n{linhas}\nIndique el código de la programación que desea cancelar (ej.: \"cancela la {ex}\").",
        "Vacations booked for {m}:\n{linhas}\nTell me the code of the booking you want to cancel (e.g. \"cancel {ex}\").",
    ),
    "periodo": ("{a} a {b}", "{a} a {b}", "{a} to {b}"),
    "sit_titulo": ("Funcionário {m} ({nome}):", "Empleado {m} ({nome}):", "Employee {m} ({nome}):"),
    "sit_ano": (
        "{ano}\n- Saldo de férias: {livre} de {direito} disponíveis (usados: {usados}).\n"
        "- Período aquisitivo: {periodo}.\n- Adiantamento do 13º salário: {decimo}.\n"
        "- Pode agendar férias: {elegivel}.\n- Férias solicitadas:{ferias}",
        "{ano}\n- Saldo de vacaciones: {livre} de {direito} disponibles (usados: {usados}).\n"
        "- Período de devengo: {periodo}.\n- Anticipo del aguinaldo: {decimo}.\n"
        "- Puede programar vacaciones: {elegivel}.\n- Vacaciones solicitadas:{ferias}",
        "{ano}\n- Vacation balance: {livre} of {direito} available (used: {usados}).\n"
        "- Accrual period: {periodo}.\n- 13th salary advance: {decimo}.\n"
        "- Can book vacation: {elegivel}.\n- Requested vacations:{ferias}",
    ),
    "sit_ferias": (
        "\n   • {periodo} ({dias}), código {id}", "\n   • {periodo} ({dias}), código {id}",
        "\n   • {periodo} ({dias}), code {id}",
    ),
    "sit_nenhuma": (" nenhuma.", " ninguna.", " none."),
    # --- Consultas da equipe
    "eq_titulo": (
        "{o_que}{quando}{onde}: {n}. Funcionários inativos não entram na lista.",
        "{o_que}{quando}{onde}: {n}. Los empleados inactivos no se incluyen.",
        "{o_que}{quando}{onde}: {n}. Inactive employees are not included.",
    ),
    "eq_com_ferias": ("Funcionários com férias solicitadas", "Empleados con vacaciones solicitadas", "Employees with requested vacations"),
    "eq_sem_ferias": ("Funcionários sem férias solicitadas", "Empleados sin vacaciones solicitadas", "Employees with no requested vacations"),
    "eq_com_saldo": ("Funcionários com saldo de férias", "Empleados con saldo de vacaciones", "Employees with vacation days left"),
    "eq_sem_saldo": ("Funcionários sem saldo de férias", "Empleados sin saldo de vacaciones", "Employees with no vacation days left"),
    "eq_com_13": (
        "Funcionários que solicitaram o adiantamento do 13º", "Empleados que solicitaron el anticipo del aguinaldo",
        "Employees who requested the 13th salary advance",
    ),
    "eq_sem_13": (
        "Funcionários que não solicitaram o adiantamento do 13º", "Empleados que no solicitaron el anticipo del aguinaldo",
        "Employees who did not request the 13th salary advance",
    ),
    "eq_depto": (", {d}", ", {d}", ", {d}"),
    "eq_entre": (", {p}", ", {p}", ", {p}"),
    "eq_todos_anos": (" de {de} a {ate}", " de {de} a {ate}", " from {de} to {ate}"),
    "eq_depto_nao_encontrado": (
        "Não encontrei esse departamento. Os departamentos são: {lista}.",
        "No encontré ese departamento. Los departamentos son: {lista}.",
        "I couldn't find that department. The departments are: {lista}.",
    ),
    "decimo_em": ("solicitado em {data}", "solicitado el {data}", "requested on {data}"),
    "decimo_nao": ("ainda não solicitado", "aún no solicitado", "not requested yet"),
    "sim": ("sim", "sí", "yes"),
    "nao_motivo": ("não. {motivo}", "no. {motivo}", "no. {motivo}"),
    "agendado": (
        "Férias agendadas para {m}: {periodo} ({dias}){extra}. Código do agendamento: {id}.",
        "Vacaciones programadas para {m}: {periodo} ({dias}){extra}. Código de la programación: {id}.",
        "Vacation booked for {m}: {periodo} ({dias}){extra}. Booking code: {id}.",
    ),
    "com_decimo": (
        ", com adiantamento do 13º salário", ", con anticipo del aguinaldo", ", with the 13th salary advance",
    ),
    "cancelado": (
        "Agendamento {id} ({periodo}, {dias}) cancelado. O saldo foi devolvido.",
        "Programación {id} ({periodo}, {dias}) cancelada. El saldo fue devuelto.",
        "Booking {id} ({periodo}, {dias}) canceled. The balance was restored.",
    ),
    "decimo_ok": (
        "Adiantamento do 13º salário de {ano} registrado para {m} em {data}.",
        "Anticipo del aguinaldo de {ano} registrado para {m} el {data}.",
        "{ano} 13th salary advance registered for {m} on {data}.",
    ),
    "encontrei": ("Encontrei:", "Encontré:", "I found:"),
    "encontrei_n": (
        "Encontrei {total} pessoas. As {n} primeiras:", "Encontré {total} personas. Las primeras {n}:",
        "I found {total} people. The first {n}:",
    ),
    "llm_fora": (
        "Não consegui falar com o modelo de IA: {e}. Verifique a configuração do LLM no PCAI e tente de novo.",
        "No pude comunicarme con el modelo de IA: {e}. Revise la configuración del LLM en PCAI e inténtelo de nuevo.",
        "I couldn't reach the AI model: {e}. Check the LLM configuration in PCAI and try again.",
    ),
    "nao_entendi": (
        "Não entendi sua mensagem. Pode reformular?", "No entendí su mensaje. ¿Puede reformularlo?",
        "I didn't understand your message. Could you rephrase it?",
    ),
    "erro_inesperado": (
        "Ocorreu um erro inesperado ao processar sua mensagem. Tente novamente.",
        "Ocurrió un error inesperado al procesar su mensaje. Inténtelo de nuevo.",
        "An unexpected error occurred while processing your message. Please try again.",
    ),
}


def t(chave: str, **valores) -> str:
    return TEXTOS[chave][IDIOMAS.index(IDIOMA.get())].format(**valores)


def fmt_data(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{MESES_EN[d.month - 1]} {d.day}, {d.year}" if IDIOMA.get() == "en" else f"{d:%d/%m/%Y}"


def fmt_periodo(inicio: str, fim: str) -> str:
    return t("periodo", a=fmt_data(inicio), b=fmt_data(fim))


def fmt_dias(n: int) -> str:
    um, varios = {"pt": ("dia", "dias"), "es": ("día", "días"), "en": ("day", "days")}[IDIOMA.get()]
    return f"{n} {um if n == 1 else varios}"
