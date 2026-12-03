
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import Debt, User
from .schemas import DebtCreate, DebtResponse, DebtUpdate
from .security import get_current_user


router = APIRouter(
    prefix="/debts",
    tags=["Debts"]
)


# CADASTRAR DÍVIDA
@router.post("/", response_model=DebtResponse, status_code=201)
def create_debt(
    debt: DebtCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if debt.total_amount <= 0:
        raise HTTPException(
            status_code=422,
            detail="O valor total deve ser maior que zero."
        )

    if debt.remaining_amount < 0:
        raise HTTPException(
            status_code=422,
            detail="O saldo devedor não pode ser negativo."
        )

    if debt.remaining_amount > debt.total_amount:
        raise HTTPException(
            status_code=422,
            detail="O saldo devedor não pode superar o valor original."
        )

    if debt.interest_rate < 0:
        raise HTTPException(
            status_code=422,
            detail="A taxa de juros não pode ser negativa."
        )

    if debt.monthly_payment < 0:
        raise HTTPException(
            status_code=422,
            detail="A parcela mensal não pode ser negativa."
        )

    new_debt = Debt(
        creditor=debt.creditor,
        description=debt.description,
        total_amount=debt.total_amount,
        remaining_amount=debt.remaining_amount,
        interest_rate=debt.interest_rate,
        due_date=debt.due_date,
        user_id=current_user.id,
        status="ativa"
    )

    db.add(new_debt)
    db.commit()
    db.refresh(new_debt)

    return new_debt


# LISTAR DÍVIDAS
@router.get("/", response_model=list[DebtResponse])
def list_debts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    debts = db.query(Debt).filter(
        Debt.user_id == current_user.id
    ).order_by(Debt.id.desc()).all()

    return debts


# CONSULTAR UMA DÍVIDA
@router.get("/{debt_id}", response_model=DebtResponse)
def get_debt(
    debt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    debt = db.query(Debt).filter(
        Debt.id == debt_id,
        Debt.user_id == current_user.id
    ).first()

    if not debt:
        raise HTTPException(
            status_code=404,
            detail="Dívida não encontrada."
        )

    return debt


# ATUALIZAR DÍVIDA
@router.put("/{debt_id}", response_model=DebtResponse)
def update_debt(
    debt_id: int,
    debt_data: DebtUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    debt = db.query(Debt).filter(
        Debt.id == debt_id,
        Debt.user_id == current_user.id
    ).first()

    if not debt:
        raise HTTPException(
            status_code=404,
            detail="Dívida não encontrada."
        )

    update_data = debt_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="Nenhum dado informado para atualização."
        )

    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=422,
            detail="Os campos enviados não podem ser nulos."
        )

    new_payment = update_data.get("monthly_payment", debt.monthly_payment)

    if new_payment < 0:
         raise HTTPException(
            status_code=422,
            detail="A parcela mensal não pode ser negativa."
        )


    new_total = update_data.get("total_amount", debt.total_amount)
    new_remaining = update_data.get(
        "remaining_amount",
        debt.remaining_amount
    )
    new_interest = update_data.get("interest_rate", debt.interest_rate)

    if new_total <= 0:
        raise HTTPException(
            status_code=422,
            detail="O valor total deve ser maior que zero."
        )

    if new_remaining < 0 or new_remaining > new_total:
        raise HTTPException(
            status_code=422,
            detail="O saldo devedor deve estar entre zero e o valor total."
        )

    if new_interest < 0:
        raise HTTPException(
            status_code=422,
            detail="A taxa de juros não pode ser negativa."
        )

    for key, value in update_data.items():
        setattr(debt, key, value)

    if debt.remaining_amount == 0:
        debt.status = "quitada"
    elif debt.status == "quitada":
        debt.status = "ativa"

    db.commit()
    db.refresh(debt)

    return debt


# EXCLUIR DÍVIDA
@router.delete("/{debt_id}")
def delete_debt(
    debt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    debt = db.query(Debt).filter(
        Debt.id == debt_id,
        Debt.user_id == current_user.id
    ).first()

    if not debt:
        raise HTTPException(
            status_code=404,
            detail="Dívida não encontrada."
        )

    db.delete(debt)
    db.commit()

    return {
        "message": "Dívida excluída com sucesso."
    }
