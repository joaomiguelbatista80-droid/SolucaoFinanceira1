"""
Popula o banco com dados fictícios para a demonstração.

Uso (na raiz do projeto, com o .venv ativo):
    python seed_demo.py

Cria o usuário de demonstração (ou recria os dados dele, se já existir) com
6 meses de receitas e despesas e algumas dívidas. Os outros usuários do banco
não são alterados.
"""
import calendar
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

DEMO_NAME = "Usuário Demo"
DEMO_EMAIL = "demo@exemplo.com"
DEMO_PASSWORD = "demo1234"

MESES = 6
MESES_COM_FREELANCE = {4, 2}  # quantos meses atrás houve renda extra (0 = mês atual)


def _dec(valor) -> Decimal:
    return Decimal(str(round(valor, 2)))


def _mes_anterior(hoje: date, atras: int) -> tuple[int, int]:
    ano, mes = hoje.year, hoje.month - atras
    while mes <= 0:
        mes += 12
        ano -= 1
    return ano, mes


def _dia(ano: int, mes: int, dia: int) -> date:
    return date(ano, mes, min(dia, calendar.monthrange(ano, mes)[1]))


def gerar_dados(hoje: date, seed: int = 42):
    """Devolve (receitas, despesas, dívidas) sem tocar no banco."""
    rng = random.Random(seed)
    receitas, despesas = [], []

    for atras in range(MESES - 1, -1, -1):
        a, m = _mes_anterior(hoje, atras)

        receitas.append(("Salário", 5200, "Salário", _dia(a, m, 5)))
        if atras in MESES_COM_FREELANCE:
            receitas.append(("Projeto freelance", rng.randint(600, 900), "Renda extra", _dia(a, m, 18)))

        despesas.append(("Aluguel", 1350, "Moradia", _dia(a, m, 10)))
        despesas.append(("Conta de luz e água", rng.randint(180, 250), "Moradia", _dia(a, m, 15)))
        for d in (3, 12, 24):
            despesas.append(("Compras no mercado", rng.randint(320, 430), "Alimentação", _dia(a, m, d)))
        for d in (8, 20):
            despesas.append(("Restaurante", rng.randint(55, 110), "Alimentação", _dia(a, m, d)))
        for d in (6, 21):
            despesas.append(("Combustível", rng.randint(150, 200), "Transporte", _dia(a, m, d)))
        despesas.append(("Streaming", 55, "Lazer", _dia(a, m, 9)))
        despesas.append(("Saídas e lazer", rng.randint(180, 380), "Lazer", _dia(a, m, 26)))
        despesas.append(("Farmácia", rng.randint(70, 170), "Saúde", _dia(a, m, 14)))
        despesas.append(("Curso online", 120, "Educação", _dia(a, m, 11)))

    dividas = [
        {   # vencida: aparece o selo "Vencida" e reduz a pontuação de pontualidade
            "creditor": "Banco Exemplo",
            "description": "Fatura de cartão parcelada",
            "total_amount": 4500, "remaining_amount": 3200, "monthly_payment": 450,
            "interest_rate": 12.5, "due_date": hoje - timedelta(days=6), "status": "ativa",
        },
        {   # em dia
            "creditor": "Loja Exemplo",
            "description": "Financiamento de notebook",
            "total_amount": 4200, "remaining_amount": 2800, "monthly_payment": 350,
            "interest_rate": 2.1, "due_date": hoje + timedelta(days=12), "status": "ativa",
        },
        {   # quitada: não aparece na tabela nem entra nos cálculos
            "creditor": "Carlos (amigo)",
            "description": "Empréstimo pessoal",
            "total_amount": 1000, "remaining_amount": 0, "monthly_payment": 0,
            "interest_rate": 0, "due_date": hoje - timedelta(days=40), "status": "quitada",
        },
    ]
    return receitas, despesas, dividas


def main():
    if not Path("app/main.py").exists():
        raise SystemExit("Rode este script na raiz do projeto (a pasta que contém 'app').")

    from app import models
    from app.database import Base, SessionLocal, engine
    from app.security import hash_password

    Base.metadata.create_all(bind=engine)
    receitas, despesas, dividas = gerar_dados(date.today())

    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.email == DEMO_EMAIL).first()
        if user:
            for model in (models.Income, models.Expense, models.Debt):
                db.query(model).filter(model.user_id == user.id).delete()
        else:
            user = models.User(
                name=DEMO_NAME, email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD)
            )
            db.add(user)
            db.flush()

        for desc, valor, cat, dia in receitas:
            db.add(models.Income(description=desc, amount=_dec(valor), category=cat, date=dia, user_id=user.id))
        for desc, valor, cat, dia in despesas:
            db.add(models.Expense(description=desc, amount=_dec(valor), category=cat, date=dia, user_id=user.id))
        for d in dividas:
            db.add(models.Debt(
                creditor=d["creditor"], description=d["description"],
                total_amount=_dec(d["total_amount"]), remaining_amount=_dec(d["remaining_amount"]),
                monthly_payment=_dec(d["monthly_payment"]), interest_rate=_dec(d["interest_rate"]),
                due_date=d["due_date"], status=d["status"], user_id=user.id,
            ))
        db.commit()
    finally:
        db.close()

    print("Dados de demonstração criados.")
    print(f"  Receitas: {len(receitas)} | Despesas: {len(despesas)} | Dívidas: {len(dividas)}")
    print(f"  E-mail: {DEMO_EMAIL}")
    print(f"  Senha:  {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
