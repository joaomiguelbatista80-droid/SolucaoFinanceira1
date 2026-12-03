import sqlite3
import os

caminho = os.path.abspath("financeiro.db")

print("Diretório atual:", os.getcwd())
print("Banco consultado:", caminho)
print("Banco existe:", os.path.exists(caminho))

conexao = sqlite3.connect(caminho)
cursor = conexao.cursor()

cursor.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
)

print("Tabelas encontradas:", cursor.fetchall())

cursor.execute("PRAGMA table_info(debts)")
for coluna in cursor.fetchall():
    print(coluna[1])

conexao.close()