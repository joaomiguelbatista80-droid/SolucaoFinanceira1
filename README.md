# Solução Financeira IA

Sistema web de organização e educação financeira. O usuário cadastra receitas, despesas e dívidas, acompanha um dashboard com gráficos e um **Índice de Maturidade Financeira**, e conversa com um assistente de IA que explica os resultados.

**Princípio de projeto:** todos os cálculos são feitos em Python, com regras determinísticas e auditáveis. A IA **não calcula nem inventa números**: ela consulta os resultados prontos do sistema (por meio de ferramentas) e os interpreta, explicando a situação e sugerindo ações práticas de organização financeira.

## Funcionalidades

- Cadastro e login de usuários (JWT); cada usuário só acessa os próprios dados.
- CRUD de receitas, despesas e dívidas (com parcela mensal, juros e vencimento).
- Resultado financeiro mensal: receitas − despesas − parcelas de dívidas.
- Índice de Maturidade Financeira (0 a 100), com pontuação por componente.
- Dashboard web: cartões-resumo, gráfico de despesas por categoria, evolução de receitas × despesas, lista de lançamentos e dívidas em aberto.
- Chat com IA (Google Gemini) usando *function calling*, com **modo demonstração** de reserva quando a IA está indisponível.

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy |
| Banco de dados | SQLite (arquivo `financeiro.db`, criado automaticamente) |
| Autenticação | JWT (`python-jose`) e senhas com bcrypt (`passlib`) |
| IA | Google Gemini (`google-genai`) com chamada de funções |
| Front-end | HTML, CSS e JavaScript puros, com Chart.js (gráficos) |

## Como rodar

Pré-requisito: Python 3.11 ou superior.

**1. Crie e ative o ambiente virtual** (na raiz do projeto):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**2. Instale as dependências:**

```powershell
python -m pip install -r requirements.txt
```

**3. Crie o arquivo `.env` na raiz** (use o `.env.example` como modelo):

```
SECRET_KEY=uma_chave_longa_e_aleatoria
GEMINI_API_KEY=sua_chave_do_google_ai_studio
GEMINI_MODEL=gemini-3.1-flash-lite
```

- `SECRET_KEY`: gere uma com `python -c "import secrets; print(secrets.token_hex(32))"`.
- `GEMINI_API_KEY`: crie em [aistudio.google.com](https://aistudio.google.com) (há camada gratuita). **Sem essa chave o sistema funciona normalmente**, e o chat responde em modo demonstração.
- `GEMINI_MODEL`: se der erro de modelo indisponível, troque por outro disponível na sua conta.

**4. (Opcional) Carregue dados de demonstração:**

```powershell
python seed_demo.py
```

Cria o usuário `demo@exemplo.com` (senha `demo1234`) com 6 meses de lançamentos e algumas dívidas.

**5. Suba o servidor:**

```powershell
python -m uvicorn app.main:app --reload
```

- Aplicação: <http://127.0.0.1:8000/>
- Documentação interativa da API (Swagger): <http://127.0.0.1:8000/docs>

> Execute sempre os comandos na **raiz** do projeto: o banco `financeiro.db` é criado ali.

## Estrutura do projeto

```
.
├── app/
│   ├── main.py                  # aplicação FastAPI e registro das rotas
│   ├── database.py              # conexão com o banco (SQLAlchemy)
│   ├── models.py                # tabelas: users, incomes, expenses, debts
│   ├── schemas.py               # modelos de entrada e saída (Pydantic)
│   ├── security.py              # hash de senha, JWT e usuário autenticado
│   ├── auth.py                  # /auth: cadastro, login, perfil
│   ├── incomes.py               # /incomes
│   ├── expenses.py              # /expenses
│   ├── debts.py                 # /debts
│   ├── financial_calculations.py# cálculos: resumo mensal, índice, gráficos
│   ├── financial_summary.py     # /financial-summary
│   ├── chat.py                  # /chat: assistente de IA
│   └── static/index.html        # interface web (dashboard + chat)
├── seed_demo.py                 # dados de demonstração
├── Verify_DB.py                 # utilitário: lista tabelas e colunas do banco
├── requirements.txt
└── .env                         # configurações locais (não vai para o Git)
```

## Principais endpoints

Todos, exceto os de `/auth`, exigem o cabeçalho `Authorization: Bearer <token>`.

| Método | Rota | Descrição |
|---|---|---|
| POST | `/auth/register` | Cria usuário |
| POST | `/auth/login` | Retorna o token de acesso (válido por 2 horas) |
| GET | `/auth/me` | Dados do usuário autenticado |
| POST, GET, PUT, DELETE | `/incomes`, `/expenses`, `/debts` | CRUD de lançamentos e dívidas |
| GET | `/financial-summary` | Resumo do mês (`year`, `month` opcionais) |
| GET | `/financial-summary/maturity-index` | Índice de Maturidade Financeira |
| GET | `/financial-summary/expenses-by-category` | Despesas agrupadas por categoria |
| GET | `/financial-summary/monthly-evolution` | Receitas e despesas dos últimos meses |
| POST | `/chat` | Pergunta ao assistente (`message` e `history`) |

## Como o índice é calculado

O índice vai de 0 a 100 e soma quatro componentes, de 0 a 25 pontos cada:

| Componente | Cálculo | Pontuação máxima quando... |
|---|---|---|
| Poupança | (receitas − despesas − parcelas) ÷ receitas | taxa de poupança ≥ 20% |
| Controle de gastos | despesas ÷ receitas | despesas ≤ 70% da renda |
| Endividamento | parcelas de dívidas ÷ receitas | parcelas ≤ 15% da renda |
| Pontualidade | dívidas vencidas em aberto | nenhuma (cada vencida tira 10 pontos) |

A pontuação cai de forma linear até zero em cada componente. Níveis: **Crítico** (< 30), **Frágil** (< 55), **Em construção** (< 80) e **Saudável** (≥ 80). Os limites foram escolhidos com base em referências comuns de educação financeira, como a regra 50/30/20 e o limite de comprometimento da renda com dívidas, e podem ser ajustados em `financial_calculations.py`. São parâmetros didáticos, não uma avaliação financeira oficial.

## Como a IA é usada

O assistente recebe três ferramentas, que chamam as **mesmas funções** usadas pelo dashboard:

- `get_financial_summary`: resultado financeiro do mês.
- `get_maturity_index`: índice e pontuação por componente.
- `get_debts`: dívidas em aberto.

O identificador do usuário vem do token de login, nunca da IA, então o modelo não consegue acessar dados de outras pessoas. O *prompt* de sistema proíbe recalcular valores e recomendar investimentos. Cada resposta indica se veio da IA ou do modo demonstração e quais dados foram consultados.

## Limitações e cuidados

- **Privacidade:** na camada gratuita do Gemini, o Google pode usar o conteúdo enviado para melhorar seus produtos. Use apenas **dados fictícios** enquanto estiver nesse plano.
- **Sem recomendação financeira:** o assistente organiza e explica; não indica investimentos nem produtos.
- A dívida guarda só o valor **atual** da parcela e um único vencimento, sem histórico de pagamentos. Por isso as parcelas não entram no gráfico de evolução, e uma dívida vencida conta como vencida em qualquer mês consultado.
- O projeto roda localmente, com SQLite. Para uso real seria preciso outro banco, HTTPS e revisão de segurança.
- Ainda não há testes automatizados.
