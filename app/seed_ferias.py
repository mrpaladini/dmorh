"""
Popula o banco SQLite (ferias.db) a partir de funcionarios.csv e cria dados
aleatorios de teste para o sistema de agendamento de ferias:

- adiantamento do 13o salario (alguns funcionarios ja solicitaram em 2026,
  outros nao; em 2027 e 2028 ninguem solicitou ainda)
- saldo de ferias de cada ano, de 2026 a 2028 (alguns com saldo cheio,
  alguns com saldo parcial; em 2026, alguns sem direito ainda por terem
  menos de 1 ano de casa)
- alguns agendamentos de ferias ja existentes (para o teste de conflito de
  datas)

Uso:
    python seed_ferias.py                # recria o banco
    python seed_ferias.py --se-preciso   # so cria se faltar ou for de uma versao antiga
"""

import csv
import json
import os
import random
import sqlite3
import sys
from datetime import date, datetime, timedelta

from anos import ANOS

DB_PATH = os.environ.get("DB_PATH", "ferias.db")
CSV_PATH = "funcionarios.csv"
HOJE = date(2026, 7, 29)  # referencia fixa dos dados historicos; o sistema em si usa a data real
VERSAO_DADOS = 3  # suba quando mudar os dados ou o schema (fica em PRAGMA user_version)

random.seed(7)


def criar_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TABLE IF EXISTS agendamentos_ferias;
        DROP TABLE IF EXISTS decimo_terceiro_adiantamento;
        DROP TABLE IF EXISTS saldo_ferias;
        DROP TABLE IF EXISTS dados_cadastrais;
        DROP TABLE IF EXISTS funcionarios;

        CREATE TABLE funcionarios (
            matricula TEXT PRIMARY KEY,
            nome TEXT NOT NULL,
            sobrenome TEXT NOT NULL,
            email TEXT NOT NULL,
            data_admissao TEXT NOT NULL,
            status TEXT NOT NULL,
            departamento TEXT,
            cargo TEXT
        );

        -- Ficha completa (CPF, salario, banco...), usada so pela tela de consulta.
        -- Fica separada para o assistente de IA poder ser barrado aqui (ver api.get_conn).
        CREATE TABLE dados_cadastrais (
            matricula TEXT PRIMARY KEY,
            ficha TEXT NOT NULL,  -- JSON com todas as colunas do CSV
            FOREIGN KEY (matricula) REFERENCES funcionarios(matricula)
        );

        -- Saldo de ferias por funcionario e ano-base (periodo aquisitivo).
        -- dias_direito: quantos dias o funcionario tem direito a tirar no ano.
        -- dias_usados: quantos dias ja foram agendados/gozados.
        CREATE TABLE saldo_ferias (
            matricula TEXT NOT NULL,
            ano INTEGER NOT NULL,
            periodo_aquisitivo_inicio TEXT NOT NULL,
            periodo_aquisitivo_fim TEXT NOT NULL,
            dias_direito INTEGER NOT NULL,
            dias_usados INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (matricula, ano),
            FOREIGN KEY (matricula) REFERENCES funcionarios(matricula)
        );

        CREATE TABLE decimo_terceiro_adiantamento (
            matricula TEXT NOT NULL,
            ano INTEGER NOT NULL,
            solicitado INTEGER NOT NULL DEFAULT 0,
            data_solicitacao TEXT,
            PRIMARY KEY (matricula, ano),
            FOREIGN KEY (matricula) REFERENCES funcionarios(matricula)
        );

        CREATE TABLE agendamentos_ferias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            matricula TEXT NOT NULL,
            ano INTEGER NOT NULL,
            data_inicio TEXT NOT NULL,
            data_fim TEXT NOT NULL,
            dias INTEGER NOT NULL,
            incluir_adiantamento_13 INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'confirmada',
            criado_em TEXT NOT NULL,
            origem TEXT NOT NULL DEFAULT 'seed',
            FOREIGN KEY (matricula) REFERENCES funcionarios(matricula)
        );
        """
    )
    conn.commit()


def _substituir_ano(d: date, ano: int) -> date:
    """Como date.replace(year=...), mas trata 29/fev em ano nao bissexto
    caindo para 28/fev em vez de estourar ValueError."""
    try:
        return d.replace(year=ano)
    except ValueError:
        return d.replace(year=ano, day=28)


def periodo_aquisitivo_atual(data_admissao: date, hoje: date) -> tuple[date, date, int]:
    """Retorna (inicio, fim, anos_completos) do periodo aquisitivo mais
    recente ja concluido (12 meses completos) a partir da data de admissao.
    Se o funcionario ainda nao completou 1 ano, anos_completos = 0."""
    anos_completos = hoje.year - data_admissao.year
    aniversario_esse_ano = _substituir_ano(data_admissao, data_admissao.year + anos_completos)
    if aniversario_esse_ano > hoje:
        anos_completos -= 1
    if anos_completos <= 0:
        return data_admissao, data_admissao, 0
    fim = _substituir_ano(data_admissao, data_admissao.year + anos_completos)
    inicio = _substituir_ano(data_admissao, data_admissao.year + anos_completos - 1)
    return inicio, fim, anos_completos


def criar_anos_futuros(conn: sqlite3.Connection, funcionarios: list[dict]) -> None:
    """Saldos de 2027 e 2028, com algumas ferias ja planejadas."""
    rng = random.Random(2028)  # separado, para nao mexer nos dados de 2026
    agora = datetime.now().isoformat(timespec="seconds")
    chance_planejada = {2027: 0.35, 2028: 0.12}

    for ano in ANOS[1:]:
        for func in funcionarios:
            admissao = date.fromisoformat(func["data_admissao"])
            _, _, anos_completos = periodo_aquisitivo_atual(admissao, HOJE)
            if anos_completos == 0 and admissao.year < ANOS[0]:
                anos_completos = 1  # o periodo que termina em 2026 ja conta no saldo de 2026
            anos_completos += ano - ANOS[0]
            inicio = _substituir_ano(admissao, admissao.year + anos_completos - 1)
            fim = _substituir_ano(admissao, admissao.year + anos_completos)

            dias = 0
            if func["status"] == "Ativo" and rng.random() < chance_planejada[ano]:
                dias = rng.choice([10, 15, 20, 30])
                # So depois de completar 1 ano de casa.
                primeiro = max(date(ano, 1, 4), _substituir_ano(admissao, admissao.year + 1))
                ultimo = date(ano, 12, 31) - timedelta(days=dias - 1)
                data_inicio = primeiro + timedelta(days=rng.randint(0, (ultimo - primeiro).days))
                conn.execute(
                    """INSERT INTO agendamentos_ferias
                       (matricula, ano, data_inicio, data_fim, dias,
                        incluir_adiantamento_13, status, criado_em, origem)
                       VALUES (?, ?, ?, ?, ?, 0, 'confirmada', ?, 'seed')""",
                    (
                        func["matricula"], ano, data_inicio.isoformat(),
                        (data_inicio + timedelta(days=dias - 1)).isoformat(), dias, agora,
                    ),
                )
            conn.execute(
                """INSERT INTO saldo_ferias
                   (matricula, ano, periodo_aquisitivo_inicio, periodo_aquisitivo_fim,
                    dias_direito, dias_usados)
                   VALUES (?, ?, ?, ?, 30, ?)""",
                (func["matricula"], ano, inicio.isoformat(), fim.isoformat(), dias),
            )
            conn.execute(
                "INSERT INTO decimo_terceiro_adiantamento (matricula, ano, solicitado) VALUES (?, ?, 0)",
                (func["matricula"], ano),
            )


def banco_atualizado() -> bool:
    if not os.path.exists(DB_PATH):
        return False
    conn = sqlite3.connect(DB_PATH)
    try:
        return conn.execute("PRAGMA user_version").fetchone()[0] >= VERSAO_DADOS
    finally:
        conn.close()


def main() -> None:
    """Monta o banco em um arquivo temporario e so entao o coloca no lugar."""
    if "--se-preciso" in sys.argv[1:]:
        if banco_atualizado():
            return
        if os.path.exists(DB_PATH):
            # Volume persistente com dados de uma versao anterior: guarda uma copia.
            os.replace(DB_PATH, DB_PATH + ".anterior")
            print(f"Banco de versao anterior guardado em {DB_PATH}.anterior")
    tmp = DB_PATH + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    popular(tmp)
    os.replace(tmp, DB_PATH)


def popular(caminho: str) -> None:
    conn = sqlite3.connect(caminho)
    criar_schema(conn)

    with open(CSV_PATH, encoding="utf-8-sig") as f:
        funcionarios = list(csv.DictReader(f))

    for func in funcionarios:
        conn.execute(
            """INSERT INTO funcionarios
               (matricula, nome, sobrenome, email, data_admissao, status, departamento, cargo)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                func["matricula"], func["nome"], func["sobrenome"], func["email"],
                func["data_admissao"], func["status"], func["departamento"], func["cargo"],
            ),
        )

        conn.execute(
            "INSERT INTO dados_cadastrais (matricula, ficha) VALUES (?, ?)",
            (func["matricula"], json.dumps(func, ensure_ascii=False)),
        )

        data_admissao = datetime.strptime(func["data_admissao"], "%Y-%m-%d").date()
        inicio, fim, anos_completos = periodo_aquisitivo_atual(data_admissao, HOJE)

        if anos_completos == 0:
            # Admitido em 2025: completa 1 ano ate dezembro e ja pode tirar em 2026.
            # Admitido em 2026: so tera direito a partir de 2027.
            completa_em_2026 = data_admissao.year < ANOS[0]
            fim = _substituir_ano(data_admissao, ANOS[0]) if completa_em_2026 else data_admissao
            conn.execute(
                """INSERT INTO saldo_ferias
                   (matricula, ano, periodo_aquisitivo_inicio, periodo_aquisitivo_fim,
                    dias_direito, dias_usados)
                   VALUES (?, 2026, ?, ?, ?, 0)""",
                (func["matricula"], data_admissao.isoformat(), fim.isoformat(), 30 if completa_em_2026 else 0),
            )
        else:
            dias_direito = 30
            # Simula que parte dos funcionarios ja tirou parte das ferias do
            # periodo aquisitivo atual.
            dias_usados = random.choices(
                [0, 0, 5, 10, 15, 20, 30],
                weights=[45, 15, 10, 10, 10, 5, 5],
            )[0]
            conn.execute(
                """INSERT INTO saldo_ferias
                   (matricula, ano, periodo_aquisitivo_inicio, periodo_aquisitivo_fim,
                    dias_direito, dias_usados)
                   VALUES (?, 2026, ?, ?, ?, ?)""",
                (func["matricula"], inicio.isoformat(), fim.isoformat(), dias_direito, dias_usados),
            )

            if dias_usados > 0:
                # Registra um agendamento historico correspondente aos dias ja usados.
                data_inicio_hist = HOJE - timedelta(days=random.randint(30, 150))
                # Nunca antes de completar 1 ano de casa.
                data_inicio_hist = max(data_inicio_hist, _substituir_ano(data_admissao, data_admissao.year + 1))
                data_fim_hist = data_inicio_hist + timedelta(days=dias_usados - 1)
                conn.execute(
                    """INSERT INTO agendamentos_ferias
                       (matricula, ano, data_inicio, data_fim, dias,
                        incluir_adiantamento_13, status, criado_em, origem)
                       VALUES (?, 2026, ?, ?, ?, 0, 'confirmada', ?, 'seed')""",
                    (
                        func["matricula"], data_inicio_hist.isoformat(), data_fim_hist.isoformat(),
                        dias_usados, datetime.now().isoformat(timespec="seconds"),
                    ),
                )

        # 13o salario: ~40% ja solicitaram o adiantamento em 2026.
        solicitou = random.random() < 0.4
        data_solicitacao = None
        if solicitou:
            dt = HOJE - timedelta(days=random.randint(10, 200))
            data_solicitacao = dt.isoformat()
        conn.execute(
            """INSERT INTO decimo_terceiro_adiantamento
               (matricula, ano, solicitado, data_solicitacao)
               VALUES (?, 2026, ?, ?)""",
            (func["matricula"], int(solicitou), data_solicitacao),
        )

    criar_anos_futuros(conn, funcionarios)
    conn.execute(f"PRAGMA user_version = {VERSAO_DADOS}")
    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM funcionarios").fetchone()[0]
    print(f"Banco {DB_PATH} criado com {total} funcionarios, saldos de ferias, "
          f"adiantamentos de 13o e agendamentos historicos de teste.")
    conn.close()


if __name__ == "__main__":
    main()
