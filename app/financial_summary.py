from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .schemas import FinancialSummaryResponse, MaturityIndexResponse
from .security import get_current_user
from .financial_calculations import (
    build_financial_summary, build_maturity_index,
    expenses_by_category, monthly_evolution,
)

router = APIRouter(prefix="/financial-summary", tags=["Financial Summary"])


@router.get("", response_model=FinancialSummaryResponse)
def get_financial_summary(
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    return build_financial_summary(
        db, current_user.id, year or today.year, month or today.month
    )


@router.get("/maturity-index", response_model=MaturityIndexResponse)
def get_maturity_index(
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    summary = build_financial_summary(
        db, current_user.id, year or today.year, month or today.month
    )
    return build_maturity_index(summary)

@router.get("/expenses-by-category")
def get_expenses_by_category(
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    return expenses_by_category(db, current_user.id, year or today.year, month or today.month)


@router.get("/monthly-evolution")
def get_monthly_evolution(
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    months: int = Query(default=6, ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    return monthly_evolution(db, current_user.id, year or today.year, month or today.month, months)