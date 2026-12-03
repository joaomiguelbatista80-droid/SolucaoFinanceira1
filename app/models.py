
from sqlalchemy import Column, Integer, String, Numeric, Date, ForeignKey
from datetime import date

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)


class Income(Base):
    __tablename__ = "incomes"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(String, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String, nullable=False)
    date = Column(Date, default=date.today, nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(String, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String, nullable=False)
    date = Column(Date, default=date.today, nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)


class Debt(Base):
    __tablename__ = "debts"

    id = Column(Integer, primary_key=True, index=True)
    creditor = Column(String, nullable=False)
    description = Column(String, nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    remaining_amount = Column(Numeric(10, 2), nullable=False)
    monthly_payment = Column(Numeric(10, 2), nullable=False, default=0)
    interest_rate = Column(Numeric(5, 2), default=0, nullable=False)
    due_date = Column(Date, nullable=True)
    status = Column(String, default="ativa", nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
