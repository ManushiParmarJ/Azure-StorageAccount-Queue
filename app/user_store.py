import hashlib
import os
import sqlite3
from typing import Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
USERS_DB_PATH = os.path.join(BASE_DIR, "users.db")


def _get_connection() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(USERS_DB_PATH), exist_ok=True)
    connection = sqlite3.connect(USERS_DB_PATH, check_same_thread=False)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT NOT NULL
        )
        """
    )
    connection.commit()
    return connection


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_user(username: str, password: str, display_name: str) -> bool:
    username = username.strip().lower()
    display_name = display_name.strip()
    if not username or not password or not display_name:
        return False

    password_hash = hash_password(password)
    connection = _get_connection()
    try:
        connection.execute(
            "INSERT INTO users (username, password_hash, display_name) VALUES (?, ?, ?)",
            (username, password_hash, display_name),
        )
        connection.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        connection.close()


def authenticate_user(username: str, password: str) -> Optional[dict]:
    username = username.strip().lower()
    password_hash = hash_password(password)
    connection = _get_connection()
    try:
        row = connection.execute(
            "SELECT username, display_name, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        if row and row[2] == password_hash:
            return {"username": row[0], "display_name": row[1]}
        return None
    finally:
        connection.close()
