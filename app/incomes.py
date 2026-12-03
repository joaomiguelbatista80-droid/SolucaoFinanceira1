
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import Income, User
from .schemas import IncomeCreate, IncomeResponse, IncomeUpdate
from .security import get_current_user


router = APIRouter(
    prefix="/incomes",
    tags=["Incomes"]
)


# CADASTRAR RECEITA
@router.post("/", response_model=IncomeResponse, status_code=201)
def create_income(
    income: IncomeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if income.amount <= 0:
        raise HTTPException(
            status_code=422,
            detail="O valor da receita deve ser maior que zero."
        )

    new_income = Income(
        description=income.description,
        amount=income.amount,
        category=income.category,
        date=income.date or date.today(),
        user_id=current_user.id
    )

    db.add(new_income)
    db.commit()
    db.refresh(new_income)

    return new_income


# LISTAR RECEITAS
@router.get("/", response_model=list[IncomeResponse])
def list_incomes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    incomes = db.query(Income).filter(
        Income.user_id == current_user.id
    ).order_by(Income.date.desc()).all()

    return incomes


# ATUALIZAR RECEITA
@router.put("/{income_id}", response_model=IncomeResponse)
def update_income(
    income_id: int,
    income_data: IncomeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    income = db.query(Income).filter(
        Income.id == income_id,
        Income.user_id == current_user.id
    ).first()

    if not income:
        raise HTTPException(
            status_code=404,
            detail="Receita não encontrada."
        )

    update_data = income_data.dict(exclude_unset=True)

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
            detail="O valor da receita deve ser maior que zero."
        )

    for key, value in update_data.items():
        setattr(income, key, value)

    db.commit()
    db.refresh(income)

    return income


# EXCLUIR RECEITA
@router.delete("/{income_id}")
def delete_income(
    income_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    income = db.query(Income).filter(
        Income.id == income_id,
        Income.user_id == current_user.id
    ).first()

    if not income:
        raise HTTPException(
            status_code=404,
            detail="Receita não encontrada."
        )

    db.delete(income)
    db.commit()

    return {
        "message": "Receita excluída com sucesso."
    }
