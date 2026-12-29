"""
Completa app/funcionarios.csv ate TOTAL funcionarios ficticios.

Mantem os F0001 a F0200 como estao e reaproveita as listas e funcoes de
generate_dataset.py, desta pasta. Rodar de novo gera o mesmo arquivo.

    python ferramentas/gerar_funcionarios.py
"""

import csv
import random
import sys
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.dont_write_bytecode = True
import generate_dataset as g  # noqa: E402

TOTAL = 500
ORIGINAIS = 200
CSV = AQUI.parent / "app" / "funcionarios.csv"
HOJE = date(2026, 7, 29)


def cpf_invalido() -> str:
    """CPF com digito verificador errado de proposito: nunca sera o de alguem."""
    cpf = g.gerar_cpf()
    return cpf[:-1] + str((int(cpf[-1]) + 1) % 10)


def main() -> None:
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        linhas = list(csv.DictReader(f))[:ORIGINAIS]
    random.seed(2028)
    emails = {l["email"] for l in linhas}
    nomes = {(l["nome"], l["sobrenome"]) for l in linhas}

    while len(linhas) < TOTAL:
        genero = random.choice("MF")
        nome = random.choice(g.NOMES_M if genero == "M" else g.NOMES_F)
        s1, s2 = random.sample(g.SOBRENOMES, 2)
        if (nome, f"{s1} {s2}") in nomes:
            continue
        nomes.add((nome, f"{s1} {s2}"))

        base = f"{nome}.{s1}".lower()
        email, n = f"{base}@empresaexemplo.com.br", 1
        while email in emails:
            n += 1
            email = f"{base}{n}@empresaexemplo.com.br"
        emails.add(email)

        nascimento = g.data_aleatoria(date(1962, 1, 1), date(2006, 12, 31))
        maioridade = date(nascimento.year + 18, nascimento.month, min(nascimento.day, 28))
        departamento = random.choice(list(g.DEPARTAMENTOS_CARGOS))
        cargo = random.choice(g.DEPARTAMENTOS_CARGOS[departamento])
        cidade, estado = random.choice(g.FILIAIS)
        contrato = g.tipo_contrato_para_cargo(cargo)
        banco = random.choice(g.BANCOS)
        linhas.append({
            "matricula": f"F{len(linhas) + 1:04d}",
            "nome": nome,
            "sobrenome": f"{s1} {s2}",
            "email": email,
            "cpf": cpf_invalido(),
            "data_nascimento": nascimento.isoformat(),
            "genero": genero,
            "departamento": departamento,
            "cargo": cargo,
            "filial": f"{cidade}/{estado}",
            "cidade": cidade,
            "estado": estado,
            "tipo_contrato": contrato,
            "status": g.status_aleatorio(),
            "data_admissao": g.data_aleatoria(max(maioridade, date(2015, 1, 1)), HOJE).isoformat(),
            "carga_horaria_semanal": g.CARGA_HORARIA[contrato],
            "salario_base": f"{g.salario_para_cargo(cargo):.2f}",
            "dependentes": random.choices([0, 1, 2, 3, 4], weights=[40, 25, 20, 10, 5])[0],
            "telefone": g.gerar_telefone(),
            "banco": f"{banco[0]} - {banco[1]}",
            "agencia": f"{random.randint(1000, 9999)}",
            "conta": g.gerar_conta(),
            "pix": email,
        })

    with open(CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(f"{len(linhas)} funcionarios em {CSV}")


if __name__ == "__main__":
    main()
