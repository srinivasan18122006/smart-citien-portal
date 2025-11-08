import sqlite3
from datetime import datetime

def init_db():
    conn = sqlite3.connect("smart_citizen.db")
    c = conn.cursor()

    # Drop existing tables to start fresh
    c.execute("DROP TABLE IF EXISTS admins")
    c.execute("DROP TABLE IF EXISTS reports")

    # Create admins table
    c.execute("""
        CREATE TABLE admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            district TEXT NOT NULL,
            created_at TEXT
        )
    """)

    # Create reports table with 'issued_at'
    c.execute("""
        CREATE TABLE reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            district TEXT NOT NULL,
            location TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            description TEXT,
            image_paths TEXT,
            email TEXT,
            status TEXT DEFAULT 'Pending',
            issued_at TEXT,
            resolved_at TEXT
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Database and tables created successfully (with issued_at column).")

if __name__ == "__main__":
    init_db()
