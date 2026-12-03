import sqlite3

conexao = sqlite3.connect("financeiro.db")
cursor = conexao.cursor()
cursor.execute(
    "ALTER TABLE debts ADD COLUMN monthly_payment NUMERIC(10, 2) NOT NULL DEFAULT 0"
)
conexao.commit()
conexao.close()
print("Coluna adicionada.")