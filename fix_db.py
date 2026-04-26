import sqlite3

conn = sqlite3.connect("database.db")
cur = conn.cursor()

try:
    cur.execute("ALTER TABLE questions ADD COLUMN answer TEXT")
    print("Column added ✅")
except:
    print("Column already exists 👍")

conn.commit()
conn.close()