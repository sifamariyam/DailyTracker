import sqlite3

# Connect to database (creates file if not exists)
conn = sqlite3.connect("database.db")

# Cursor lets us execute SQL commands
cursor = conn.cursor()

# ---------- USERS TABLE ----------
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL
)
""")

# ---------- HABITS TABLE ----------
cursor.execute("""
CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id)
)
""")

# ---------- HABIT LOGS TABLE ----------
cursor.execute("""
CREATE TABLE IF NOT EXISTS habit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (habit_id) REFERENCES habits (id)
)
""")

# Save changes & close connection
conn.commit()
conn.close()

print("✅ Database created successfully")