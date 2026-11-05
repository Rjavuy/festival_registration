"""Инспекция исходной базы ПР7 перед переносом данных (только чтение).

Запуск из корня проекта:

    python db/inspect_source_db.py
"""

import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_DB = BASE_DIR / "data" / "festivals.sqlite"


def inspect(source_db: Path = SOURCE_DB) -> None:
    if not source_db.exists():
        raise FileNotFoundError(f"Исходная база не найдена: {source_db}")

    with sqlite3.connect(source_db) as connection:
        connection.row_factory = sqlite3.Row
        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()

        for (table_name,) in tables:
            print(f"\nТаблица: {table_name}")
            # Имя таблицы взято из sqlite_master, а не из ввода пользователя.
            columns = connection.execute(
                f'PRAGMA table_info("{table_name}")'
            ).fetchall()
            print("Столбцы:")
            for column in columns:
                print(
                    f"  имя={column['name']}, тип={column['type']}, "
                    f"NOT NULL={column['notnull']}, "
                    f"PRIMARY KEY={column['pk']}"
                )
            count = connection.execute(
                f'SELECT COUNT(*) FROM "{table_name}"'
            ).fetchone()[0]
            print(f"Количество записей: {count}")

        # Заявки должны ссылаться на существующие фестивали и участников.
        broken = connection.execute(
            """
            SELECT COUNT(*)
            FROM applications
            LEFT JOIN festivals ON applications.festival_id = festivals.id
            LEFT JOIN participants
                ON applications.participant_id = participants.id
            WHERE festivals.id IS NULL OR participants.id IS NULL
            """
        ).fetchone()[0]
        print(f"\nЗаявок с неверными ссылками: {broken}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    inspect()
