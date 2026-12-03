
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import Expense, User
from .schemas import ExpenseCreate, ExpenseResponse, ExpenseUpdate
from .security import get_current_user


router = APIRouter(
    prefix="/expenses",
    tags=["Expenses"]
)


# CADASTRAR DESPESA
@router.post("/", response_model=ExpenseResponse, status_code=201)
def create_expense(
    expense: ExpenseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if expense.amount <= 0:
        raise HTTPException(
            status_code=422,
            detail="O valor da despesa deve ser maior que zero."
        )

    new_expense = Expense(
        description=expense.description,
        amount=expense.amount,
        category=expense.category,
        date=expense.date or date.today(),
        user_id=current_user.id
    )

    db.add(new_expense)
    db.commit()
    db.refresh(new_expense)

    return new_expense


# LISTAR DESPESAS
@router.get("/", response_model=list[ExpenseResponse])
def list_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    expenses = db.query(Expense).filter(
        Expense.user_id == current_user.id
    ).order_by(Expense.date.desc()).all()

    return expenses


# ATUALIZAR DESPESA
@router.put("/{expense_id}", response_model=ExpenseResponse)
def update_expense(
    expense_id: int,
    expense_data: ExpenseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == current_user.id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Despesa não encontrada."
        )

    update_data = expense_data.dict(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="Nenhum dado foi informado para atualização."
        )

    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=422,
            detail="Os campos enviados não podem ser nulos."
        )

    if "amount" in update_data and update_data["amount"] <= 0:
        raise HTTPException(
            status_code=422,
            detail="O valor da despesa deve ser maior que zero."
        )

    for key, value in update_data.items():
        setattr(expense, key, value)

    db.commit()
    db.refresh(expense)

    return expense


# EXCLUIR DESPESA
@router.delete("/{expense_id}")
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == current_user.id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Despesa não encontrada."
        )

    db.delete(expense)
    db.commit()

    return {
        "message": "Despesa excluída com sucesso."
    }
