from datetime import date
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import Income, Expense, Debt


def month_range(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _dec(value) -> Decimal:
    return Decimal(str(value or 0))


def _pct(part: Decimal, whole: Decimal) -> Decimal:
    if whole <= 0:
        return Decimal("0")
    return (part / whole * Decimal("100")).quantize(Decimal("0.01"))


def build_financial_summary(db: Session, user_id: int, year: int, month: int) -> dict:
    start, end = month_range(year, month)

    total_income = _dec(
        db.query(func.coalesce(func.sum(Income.amount), 0))
        .filter(Income.user_id == user_id, Income.date >= start, Income.date < end)
        .scalar()
    )
    total_expenses = _dec(
        db.query(func.coalesce(func.sum(Expense.amount), 0))
        .filter(Expense.user_id == user_id, Expense.date >= start, Expense.date < end)
        .scalar()
    )

    open_debts = [
        Debt.user_id == user_id,
        Debt.status != "quitada",
        Debt.remaining_amount > 0,
    ]

    total_debt = _dec(
        db.query(func.coalesce(func.sum(Debt.remaining_amount), 0))
        .filter(*open_debts).scalar()
    )
    debt_payments = _dec(
        db.query(func.coalesce(func.sum(Debt.monthly_payment), 0))
        .filter(*open_debts).scalar()
    )

    overdue_debts = (
        db.query(func.count(Debt.id))
        .filter(*open_debts, Debt.due_date.isnot(None),
                Debt.due_date < min(end, date.today()))
        .scalar()
    ) or 0

    monthly_balance = total_income - total_expenses - debt_payments

    if total_income == 0 and total_expenses == 0 and debt_payments == 0:
        status = "no_data"
    elif monthly_balance < 0:
        status = "deficit"
    elif total_debt > 0:
        status = "debt"
    else:
        status = "positive"

    return {
        "year": year,
        "month": month,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "debt_payments": debt_payments,
        "monthly_balance": monthly_balance,
        "total_debt": total_debt,
        "overdue_debts": overdue_debts,
        "expenses_percentage": _pct(total_expenses, total_income),
        "debt_percentage": _pct(debt_payments, total_income),
        "committed_income_percentage": _pct(total_expenses + debt_payments, total_income),
        "financial_status": status,
    }


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def build_maturity_index(summary: dict) -> dict:
    income = float(summary["total_income"])
    if income <= 0:
        return {"score": 0, "level": "Sem dados", "components": {}, "weakest": None}

    expenses = float(summary["total_expenses"])
    payments = float(summary["debt_payments"])
    overdue = summary["overdue_debts"]

    savings_rate = (income - expenses - payments) / income
    spend_ratio = expenses / income
    debt_ratio = payments / income

    comps = {
        "poupanca": 25 * _clamp(savings_rate / 0.20),
        "gastos": 25 * _clamp((1.0 - spend_ratio) / 0.30),
        "endividamento": 25 * _clamp((0.45 - debt_ratio) / 0.30),
        "pontualidade": max(0.0, 25 - 10 * overdue),
    }
    score = round(sum(comps.values()))
    level = ("Crítico" if score < 30 else "Frágil" if score < 55
             else "Em construção" if score < 80 else "Saudável")

    return {
        "score": score,
        "level": level,
        "components": {k: round(v, 1) for k, v in comps.items()},
        "weakest": min(comps, key=comps.get),
    }

def expenses_by_category(db: Session, user_id: int, year: int, month: int) -> list[dict]:
    start, end = month_range(year, month)
    total = func.sum(Expense.amount)
    rows = (
        db.query(Expense.category, total)
        .filter(Expense.user_id == user_id, Expense.date >= start, Expense.date < end)
        .group_by(Expense.category)
        .order_by(total.desc())
        .all()
    )
    return [{"category": category, "total": _dec(value)} for category, value in rows]


def monthly_evolution(db: Session, user_id: int, year: int, month: int, months: int = 6) -> list[dict]:
    result = []
    y, m = year, month
    for _ in range(months):
        start, end = month_range(y, m)
        income = _dec(
            db.query(func.coalesce(func.sum(Income.amount), 0))
            .filter(Income.user_id == user_id, Income.date >= start, Income.date < end)
            .scalar()
        )
        expenses = _dec(
            db.query(func.coalesce(func.sum(Expense.amount), 0))
            .filter(Expense.user_id == user_id, Expense.date >= start, Expense.date < end)
            .scalar()
        )
        result.append({"year": y, "month": m, "income": income, "expenses": expenses})
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return list(reversed(result))