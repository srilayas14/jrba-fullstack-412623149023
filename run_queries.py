import sqlite3

connection = sqlite3.connect("arena.db")
connection.row_factory = sqlite3.Row

with open("queries.sql", "r", encoding="utf-8") as file:
    sql = file.read()

for number, query in enumerate(sql.split(";"), start=1):
    query = query.strip()

    if not query:
        continue

    print(f"\nQUERY {number}")
    print("-" * 40)

    cursor = connection.execute(query)

    for row in cursor.fetchall():
        print(dict(row))

connection.close()