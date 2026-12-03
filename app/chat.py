import json
import os
from datetime import date

from dotenv import load_dotenv
from fastapi import APIRouter, Depends
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from .database import get_db
from .models import Debt, User
from .schemas import ChatRequest, ChatResponse
from .security import get_current_user
from .financial_calculations import build_financial_summary, build_maturity_index

load_dotenv(override=True)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

router = APIRouter(prefix="/chat", tags=["Chat IA"])

SYSTEM_PROMPT = """Você é o assistente de uma plataforma de educação financeira.
Responda em português do Brasil, de forma clara, acolhedora e objetiva.

Regras:
- Use SEMPRE as ferramentas para obter números. Nunca invente nem recalcule valores.
- Os cálculos já vêm prontos do sistema: seu papel é interpretar e explicar.
- Ao explicar o índice de maturidade, destaque o componente mais fraco ("weakest") e
  sugira ações práticas de organização financeira.
- Não recomende investimentos nem produtos financeiros específicos.
- Se não houver dados no período, diga isso e sugira cadastrar receitas, despesas e dívidas.
- Valores em reais, no formato R$ 1.234,56.

Hoje é {today}."""

NOMES = {
    "poupanca": "poupança",
    "gastos": "controle de gastos",
    "endividamento": "endividamento",
    "pontualidade": "pontualidade",
}


# ---------- Dados (usados pela IA e pelo modo demonstração) ----------

def _clean(data):
    """Converte Decimal e date em tipos simples (JSON)."""
    return json.loads(json.dumps(data, default=str))


def _period(year: int, month: int) -> tuple[int, int]:
    today = date.today()
    year = year or today.year
    month = month or today.month
    if not (2000 <= year <= 2100 and 1 <= month <= 12):
        raise ValueError("Período inválido.")
    return year, month


def data_summary(db: Session, user_id: int, year: int = 0, month: int = 0) -> dict:
    y, m = _period(year, month)
    return build_financial_summary(db, user_id, y, m)


def data_index(db: Session, user_id: int, year: int = 0, month: int = 0) -> dict:
    return build_maturity_index(data_summary(db, user_id, year, month))


def data_debts(db: Session, user_id: int) -> list[dict]:
    debts = (
        db.query(Debt)
        .filter(Debt.user_id == user_id, Debt.status != "quitada", Debt.remaining_amount > 0)
        .order_by(Debt.due_date)
        .all()
    )
    return [
        {
            "creditor": d.creditor,
            "description": d.description,
            "remaining_amount": d.remaining_amount,
            "monthly_payment": d.monthly_payment,
            "interest_rate": d.interest_rate,
            "due_date": d.due_date,
        }
        for d in debts
    ]


# ---------- Modo demonstração (sem IA) ----------

def brl(value) -> str:
    texto = f"{float(value):,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def demo_reply(message: str, db: Session, user_id: int, tools_used: list[str]) -> str:
    texto = message.lower()

    if any(p in texto for p in ("índice", "indice", "maturidade", "score", "pontuação", "pontuacao")):
        tools_used.append("get_maturity_index")
        idx = data_index(db, user_id)
        if not idx["components"]:
            return "Ainda não há receitas neste mês para calcular o índice. Cadastre suas receitas e despesas."
        partes = ", ".join(f"{NOMES[k]}: {v}/25" for k, v in idx["components"].items())
        return (
            f"Seu Índice de Maturidade Financeira é {idx['score']}/100 (nível: {idx['level']}). "
            f"Componentes: {partes}. O ponto mais fraco é {NOMES[idx['weakest']]}."
        )

    if any(p in texto for p in ("dívida", "divida", "devo", "parcela", "credor")):
        tools_used.append("get_debts")
        debts = data_debts(db, user_id)
        if not debts:
            return "Você não tem dívidas em aberto cadastradas."
        linhas = [
            f"- {d['creditor']}: saldo {brl(d['remaining_amount'])}, parcela {brl(d['monthly_payment'])}"
            + (f", vence em {d['due_date']}" if d["due_date"] else "")
            for d in debts
        ]
        return "Suas dívidas em aberto:\n" + "\n".join(linhas)

    tools_used.append("get_financial_summary")
    s = data_summary(db, user_id)
    if s["financial_status"] == "no_data":
        return "Ainda não há movimentações neste mês. Cadastre receitas, despesas e dívidas para ver seu resultado."
    resposta = (
        f"Neste mês: receitas {brl(s['total_income'])}, despesas {brl(s['total_expenses'])}, "
        f"parcelas de dívidas {brl(s['debt_payments'])}. Saldo: {brl(s['monthly_balance'])}."
    )
    if s["overdue_debts"]:
        resposta += f" Atenção: você tem {s['overdue_debts']} dívida(s) vencida(s)."
    return resposta


# ---------- Endpoint ----------

@router.post("", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user_id = current_user.id  # vem do token JWT, nunca da IA
    tools_used: list[str] = []

    # Ferramentas da IA. Ficam dentro da rota para enxergar db e user_id sem expô-los ao modelo.
    def get_financial_summary(year: int = 0, month: int = 0) -> dict:
        """Resultado financeiro do mês: receitas, despesas, parcelas de dívidas, saldo mensal,
        dívida total, dívidas vencidas e percentuais da renda. year e month iguais a 0 usam o mês atual."""
        tools_used.append("get_financial_summary")
        try:
            return _clean(data_summary(db, user_id, year, month))
        except ValueError as e:
            return {"error": str(e)}

    def get_maturity_index(year: int = 0, month: int = 0) -> dict:
        """Índice de Maturidade Financeira (0 a 100) do mês, com nível, pontuação de cada
        componente (poupanca, gastos, endividamento, pontualidade) e o componente mais fraco.
        year e month iguais a 0 usam o mês atual."""
        tools_used.append("get_maturity_index")
        try:
            return _clean(data_index(db, user_id, year, month))
        except ValueError as e:
            return {"error": str(e)}

    def get_debts() -> dict:
        """Lista as dívidas em aberto do usuário, com saldo, parcela mensal, juros e vencimento."""
        tools_used.append("get_debts")
        return {"debts": _clean(data_debts(db, user_id))}

    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        try:
            client = genai.Client(api_key=api_key)

            contents = [
                types.Content(
                    role="model" if m.role == "assistant" else "user",
                    parts=[types.Part(text=m.content)],
                )
                for m in body.history
            ]
            contents.append(types.Content(role="user", parts=[types.Part(text=body.message)]))

            resp = client.models.generate_content(
                model=MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT.format(today=date.today().isoformat()),
                    tools=[get_financial_summary, get_maturity_index, get_debts],
                    temperature=0.3,
                ),
            )
            if resp.text:
                return ChatResponse(reply=resp.text, tools_used=tools_used, mode="ia")
        except Exception as e:
            # Limite gratuito, internet, modelo inexistente etc.: cai no modo demonstração.
            print(f"[chat] Gemini indisponível, usando modo demonstração: {e}")

    tools_used = []
    reply = demo_reply(body.message, db, user_id, tools_used)
    return ChatResponse(reply=reply, tools_used=tools_used, mode="demo")