from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr

    class Config:
        from_attributes = True


from datetime import date as DateType
from decimal import Decimal


class IncomeCreate(BaseModel):
    description: str
    amount: Decimal
    category: str
    date: DateType | None = None


class IncomeResponse(BaseModel):
    id: int
    description: str
    amount: Decimal
    category: str
    date: DateType
    user_id: int

    class Config:
        from_attributes = True


class IncomeUpdate(BaseModel):
    description: str | None = None
    amount: Decimal | None = None
    category: str | None = None
    date: DateType | None = None


class ExpenseCreate(BaseModel):
    description: str
    amount: Decimal
    category: str
    date: DateType | None = None


class ExpenseResponse(BaseModel):
    id: int
    description: str
    amount: Decimal
    category: str
    date: DateType
    user_id: int

    class Config:
        from_attributes = True


class ExpenseUpdate(BaseModel):
    description: str | None = None
    amount: Decimal | None = None
    category: str | None = None
    date: DateType | None = None


class DebtCreate(BaseModel):
    creditor: str
    description: str
    total_amount: Decimal
    remaining_amount: Decimal
    monthly_payment: Decimal = Decimal("0")
    interest_rate: Decimal = Decimal("0")
    due_date: DateType | None = None


class DebtResponse(BaseModel):
    id: int
    creditor: str
    description: str
    total_amount: Decimal
    remaining_amount: Decimal
    monthly_payment: Decimal
    interest_rate: Decimal
    due_date: DateType | None
    status: str
    user_id: int

    class Config:
        from_attributes = True


class DebtUpdate(BaseModel):
    creditor: str | None = None
    description: str | None = None
    total_amount: Decimal | None = None
    remaining_amount: Decimal | None = None
    monthly_payment: Decimal | None = None
    interest_rate: Decimal | None = None
    due_date: DateType | None = None
    status: str | None = None


class FinancialSummaryResponse(BaseModel):
    year: int
    month: int
    total_income: Decimal
    total_expenses: Decimal
    debt_payments: Decimal
    monthly_balance: Decimal
    total_debt: Decimal
    overdue_debts: int
    expenses_percentage: Decimal
    debt_percentage: Decimal
    committed_income_percentage: Decimal
    financial_status: str


class MaturityIndexResponse(BaseModel):
    score: int
    level: str
    components: dict[str, float]
    weakest: str | None

from typing import Literal


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []


class ChatResponse(BaseModel):
    reply: str
    tools_used: list[str] = []
    mode: str = "ia"