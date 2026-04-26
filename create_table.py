import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user TEXT,
    score INTEGER,
    total INTEGER,
    percentage REAL
)
""")

conn.commit()
conn.close()

print("Table created ✅")