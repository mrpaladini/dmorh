"""
Gerador de dataset ficticio de funcionarios para demo de sistema de folha de pagamento.

Uso:
    python generate_dataset.py

Gera o arquivo funcionarios.csv na mesma pasta, com 200 registros ficticios.
Todos os nomes, CPFs, contas bancarias, telefones e enderecos sao inventados
por combinacao aleatoria e NAO correspondem a pessoas reais.
"""

import csv
import random
from datetime import date, timedelta

random.seed(42)  # reprodutibilidade: rodar de novo gera o mesmo dataset

NOMES_M = [
    "Joao", "Pedro", "Lucas", "Gabriel", "Matheus", "Rafael", "Bruno", "Diego",
    "Thiago", "Felipe", "Rodrigo", "Marcos", "Carlos", "Eduardo", "Andre",
    "Ricardo", "Fernando", "Leonardo", "Vinicius", "Gustavo", "Daniel", "Paulo",
    "Alexandre", "Renato", "Igor", "Caio", "Henrique", "Marcelo", "Cesar", "Otavio",
]
NOMES_F = [
    "Maria", "Ana", "Juliana", "Camila", "Fernanda", "Patricia", "Aline", "Bruna",
    "Larissa", "Mariana", "Beatriz", "Carolina", "Amanda", "Tatiane", "Vanessa",
    "Renata", "Priscila", "Gabriela", "Leticia", "Debora", "Sabrina", "Natalia",
    "Isabela", "Cristina", "Simone", "Adriana", "Monica", "Roberta", "Elaine", "Viviane",
]
SOBRENOMES = [
    "Silva", "Santos", "Oliveira", "Souza", "Rodrigues", "Ferreira", "Alves",
    "Pereira", "Lima", "Gomes", "Costa", "Ribeiro", "Martins", "Carvalho",
    "Almeida", "Lopes", "Soares", "Fernandes", "Vieira", "Barbosa", "Rocha",
    "Dias", "Monteiro", "Cardoso", "Teixeira", "Correia", "Nascimento", "Araujo",
    "Melo", "Cavalcanti",
]

DEPARTAMENTOS_CARGOS = {
    "Tecnologia da Informacao": [
        "Analista de Sistemas Jr", "Analista de Sistemas Pl", "Analista de Sistemas Sr",
        "Desenvolvedor Backend", "Desenvolvedor Frontend", "Coordenador de TI",
        "Analista de Suporte", "Gerente de TI",
    ],
    "Recursos Humanos": [
        "Analista de RH Jr", "Analista de RH Pl", "Analista de DP", "Coordenador de RH",
        "Assistente de RH", "Gerente de RH",
    ],
    "Financeiro": [
        "Analista Financeiro Jr", "Analista Financeiro Pl", "Analista de Contas a Pagar",
        "Assistente Financeiro", "Coordenador Financeiro", "Gerente Financeiro",
    ],
    "Comercial": [
        "Vendedor Interno", "Executivo de Contas", "Coordenador Comercial",
        "Assistente Comercial", "Gerente Comercial",
    ],
    "Operacoes": [
        "Auxiliar de Operacoes", "Analista de Operacoes", "Supervisor de Operacoes",
        "Coordenador de Operacoes",
    ],
    "Atendimento ao Cliente": [
        "Atendente de Suporte", "Analista de Atendimento", "Supervisor de Atendimento",
    ],
    "Marketing": [
        "Analista de Marketing Jr", "Analista de Marketing Pl", "Designer Grafico",
        "Coordenador de Marketing",
    ],
    "Juridico": [
        "Assistente Juridico", "Analista Juridico", "Advogado", "Coordenador Juridico",
    ],
}

FAIXA_SALARIAL_POR_NIVEL = {
    "Jr": (1800, 3200),
    "Pl": (3200, 5500),
    "Sr": (5500, 9500),
    "Assistente": (1700, 2600),
    "Auxiliar": (1600, 2400),
    "Analista": (2800, 5000),
    "Coordenador": (6000, 9000),
    "Supervisor": (4500, 7000),
    "Gerente": (10000, 18000),
    "Advogado": (6000, 12000),
    "Vendedor": (1800, 3500),
    "Executivo": (3500, 7000),
    "Designer": (2800, 5500),
    "Atendente": (1700, 2500),
    "Desenvolvedor": (4500, 9000),
}

FILIAIS = [
    ("Sao Paulo", "SP"), ("Rio de Janeiro", "RJ"), ("Belo Horizonte", "MG"),
    ("Curitiba", "PR"), ("Porto Alegre", "RS"), ("Salvador", "BA"),
    ("Recife", "PE"), ("Fortaleza", "CE"), ("Brasilia", "DF"), ("Campinas", "SP"),
]

BANCOS = [
    ("001", "Banco do Brasil"), ("104", "Caixa Economica Federal"),
    ("237", "Bradesco"), ("341", "Itau Unibanco"), ("033", "Santander"),
    ("260", "Nubank"), ("077", "Inter"),
]

CARGA_HORARIA = {"CLT": 44, "PJ": 40, "Estagio": 30, "Aprendiz": 20}
STATUS_PESOS = [("Ativo", 90), ("Ferias", 5), ("Afastado", 3), ("Inativo", 2)]

CARGOS_LIDERANCA = ("Gerente", "Coordenador", "Supervisor", "Advogado")
CARGOS_JUNIOR = ("Jr", "Assistente", "Auxiliar", "Atendente")


def tipo_contrato_para_cargo(cargo: str) -> str:
    if cargo.startswith(CARGOS_LIDERANCA) or any(p in cargo for p in CARGOS_LIDERANCA):
        return random.choices(["CLT", "PJ"], weights=[80, 20], k=1)[0]
    if any(p in cargo for p in CARGOS_JUNIOR):
        return random.choices(
            ["CLT", "PJ", "Estagio", "Aprendiz"], weights=[55, 10, 25, 10], k=1
        )[0]
    return random.choices(["CLT", "PJ"], weights=[85, 15], k=1)[0]


def salario_para_cargo(cargo: str) -> float:
    for chave, faixa in FAIXA_SALARIAL_POR_NIVEL.items():
        if chave in cargo:
            return round(random.uniform(*faixa), 2)
    return round(random.uniform(2000, 6000), 2)


def data_aleatoria(inicio: date, fim: date) -> date:
    delta = (fim - inicio).days
    return inicio + timedelta(days=random.randint(0, delta))


def status_aleatorio() -> str:
    opcoes, pesos = zip(*STATUS_PESOS)
    return random.choices(opcoes, weights=pesos, k=1)[0]


def gerar_cpf() -> str:
    """Gera um numero no formato de CPF com digitos verificadores validos
    (algoritmo publico), apenas para parecer realista. NAO e um CPF real."""
    corpo = [random.randint(0, 9) for _ in range(9)]

    def digito_verificador(nums):
        soma = sum(n * peso for n, peso in zip(nums, range(len(nums) + 1, 1, -1)))
        resto = (soma * 10) % 11
        return 0 if resto == 10 else resto

    d1 = digito_verificador(corpo)
    d2 = digito_verificador(corpo + [d1])
    numeros = corpo + [d1, d2]
    s = "".join(map(str, numeros))
    return f"{s[0:3]}.{s[3:6]}.{s[6:9]}-{s[9:11]}"


def gerar_telefone() -> str:
    ddd = random.choice([11, 21, 31, 41, 51, 61, 71, 81, 85])
    numero = random.randint(90000000, 99999999)
    return f"({ddd}) 9{numero}"[0:15]


def gerar_conta() -> str:
    return f"{random.randint(10000, 99999)}-{random.randint(0, 9)}"


def main():
    hoje = date(2026, 7, 29)
    usados_email = set()
    linhas = []

    for i in range(1, 201):
        genero = random.choice(["M", "F"])
        nome = random.choice(NOMES_M if genero == "M" else NOMES_F)
        sobrenome1 = random.choice(SOBRENOMES)
        sobrenome2 = random.choice(SOBRENOMES)
        sobrenome_completo = f"{sobrenome1} {sobrenome2}"

        base_email = f"{nome}.{sobrenome1}".lower()
        email = f"{base_email}@empresaexemplo.com.br"
        contador = 1
        while email in usados_email:
            contador += 1
            email = f"{base_email}{contador}@empresaexemplo.com.br"
        usados_email.add(email)

        data_nascimento = data_aleatoria(date(1962, 1, 1), date(2006, 12, 31))
        idade_18 = data_nascimento.replace(year=data_nascimento.year + 18)
        limite_admissao_inicio = max(idade_18, date(2015, 1, 1))
        data_admissao = data_aleatoria(limite_admissao_inicio, hoje)

        departamento = random.choice(list(DEPARTAMENTOS_CARGOS.keys()))
        cargo = random.choice(DEPARTAMENTOS_CARGOS[departamento])
        cidade, estado = random.choice(FILIAIS)
        tipo_contrato = tipo_contrato_para_cargo(cargo)
        codigo_banco, nome_banco = random.choice(BANCOS)

        linhas.append({
            "matricula": f"F{i:04d}",
            "nome": nome,
            "sobrenome": sobrenome_completo,
            "email": email,
            "cpf": gerar_cpf(),
            "data_nascimento": data_nascimento.isoformat(),
            "genero": genero,
            "departamento": departamento,
            "cargo": cargo,
            "filial": f"{cidade}/{estado}",
            "cidade": cidade,
            "estado": estado,
            "tipo_contrato": tipo_contrato,
            "status": status_aleatorio(),
            "data_admissao": data_admissao.isoformat(),
            "carga_horaria_semanal": CARGA_HORARIA[tipo_contrato],
            "salario_base": f"{salario_para_cargo(cargo):.2f}",
            "dependentes": random.choices([0, 1, 2, 3, 4], weights=[40, 25, 20, 10, 5])[0],
            "telefone": gerar_telefone(),
            "banco": f"{codigo_banco} - {nome_banco}",
            "agencia": f"{random.randint(1000, 9999)}",
            "conta": gerar_conta(),
            "pix": email,
        })

    colunas = list(linhas[0].keys())
    saida = "funcionarios.csv"
    with open(saida, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=colunas, delimiter=",")
        writer.writeheader()
        writer.writerows(linhas)

    print(f"Gerado {len(linhas)} registros em {saida}")


if __name__ == "__main__":
    main()
