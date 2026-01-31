import sqlite3

def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        coins TEXT DEFAULT ''
    )
    """)

    # Add a coins column if it doesn't exist
    c.execute("ALTER TABLE users ADD COLUMN coins TEXT")
    c.execute("""
    INSERT OR IGNORE INTO users (username, password)
    VALUES ('admin','1234')
    """)

    conn.commit()
    conn.close()

init_db()
