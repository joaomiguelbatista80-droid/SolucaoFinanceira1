from pathlib import Path
from fastapi.responses import FileResponse
from fastapi import FastAPI

from .database import engine, Base
from .auth import router as auth_router
from . import models
from .incomes import router as incomes_router
from .expenses import router as expenses_router
from .debts import router as debts_router
from .financial_summary import router as financial_summary_router
from .chat import router as chat_router


# Cria as tabelas do banco de dados
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Solução Financeira IA",
    description="Sistema de organização e educação financeira baseado em Inteligência Artificial.",
    version="0.1.0"
)

app.include_router(auth_router)
app.include_router(incomes_router)
app.include_router(expenses_router)
app.include_router(debts_router)
app.include_router(financial_summary_router)
app.include_router(chat_router)

STATIC_DIR = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(STATIC_DIR / "index.html")