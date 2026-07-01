"""
Database helper for the SnapConnect social media lab app.

WARNING: This module is part of a security lab target application.
Do not reuse this code in production.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "snapconnect.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            bio TEXT DEFAULT '',
            is_admin INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            body TEXT,
            image TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS connections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            follower_id INTEGER NOT NULL,
            followee_id INTEGER NOT NULL
        );
        """
    )
    conn.commit()

    # Seed an admin account with a hardcoded, weakly hashed password.
    import hashlib

    cur.execute("SELECT COUNT(*) AS c FROM users")
    if cur.fetchone()["c"] == 0:
        admin_pw = hashlib.md5("admin123".encode()).hexdigest()
        cur.execute(
            "INSERT INTO users (username, password, bio, is_admin) VALUES (?, ?, ?, ?)",
            ("admin", admin_pw, "I run this place.", 1),
        )
        alice_pw = hashlib.md5("password".encode()).hexdigest()
        cur.execute(
            "INSERT INTO users (username, password, bio, is_admin) VALUES (?, ?, ?, ?)",
            ("alice", alice_pw, "Hello world!", 0),
        )
        conn.commit()

    conn.close()


if __name__ == "__main__":
    init_db()
    print("Initialized snapconnect.db")
