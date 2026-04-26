import sqlite3

def connect_database():
    return sqlite3.connect("database.db")

def create_tables():
    conn = connect_database()
    cur = conn.cursor()

    # USERS TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
    """)

    # QUESTIONS TABLE
    cur.execute("""
    CREATE TABLE IF NOT EXISTS questions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT,
        option1 TEXT,
        option2 TEXT,
        option3 TEXT,
        option4 TEXT
    )
    """)

    # 🔥 FORCE ADD COLUMN (important)
    try:
        cur.execute("ALTER TABLE questions ADD COLUMN answer TEXT")
    except:
        pass  # column already exists

    conn.commit()
    conn.close()

if __name__ == '__main__':
    create_tables()