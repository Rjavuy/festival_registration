"""Подключение Python к базе данных SQLite проекта."""

import sqlite3
from contextlib import closing
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "festivals.sqlite"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"


def get_connection(db_path=None) -> sqlite3.Connection:
    """Открыть соединение и включить проверку внешних ключей.

    Путь читается при каждом вызове, поэтому в тестах базу можно
    подменить, изменив ``db.database.DB_PATH``.
    """
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Выполнить sql/schema.sql (CREATE TABLE IF NOT EXISTS ...)."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def fetch_all(sql: str, params=()) -> list:
    """Выполнить SELECT и вернуть все строки как sqlite3.Row.

    Значения передаются только параметрами ``?`` – не через f-строки.
    sqlite3.Row даёт доступ к полям по имени: row["name"] в Python и
    {{ row.name }} в шаблоне.
    """
    with closing(get_connection()) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(sql, params).fetchall()


def fetch_one(sql: str, params=()):
    """Выполнить SELECT и вернуть одну строку (sqlite3.Row) или None."""
    with closing(get_connection()) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(sql, params).fetchone()
