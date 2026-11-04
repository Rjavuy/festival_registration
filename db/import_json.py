"""Перенос данных из JSON-файлов (ПР2–ПР6) в базу SQLite.

Запуск из корня проекта:

    python -m db.import_json

Скрипт создаёт таблицы (если их нет), очищает их и заново заполняет
данными из data/*.json, поэтому его можно запускать повторно.
"""

import json
from pathlib import Path

from db.database import BASE_DIR, create_schema, get_connection

DATA_DIR = BASE_DIR / "data"
FESTIVALS_FILE = DATA_DIR / "festivals.json"
PARTICIPANTS_FILE = DATA_DIR / "participants.json"
APPLICATIONS_FILE = DATA_DIR / "applications.json"


def load_json(filename: Path) -> list:
    with open(filename, encoding="utf-8") as file:
        return json.load(file)


def clear_tables(conn) -> None:
    """Удалить старые записи: сначала зависимую таблицу заявок."""
    conn.execute("DELETE FROM applications")
    conn.execute("DELETE FROM participants")
    conn.execute("DELETE FROM festivals")


def import_festivals(conn, filename: Path = FESTIVALS_FILE) -> None:
    festivals = load_json(filename)
    conn.executemany(
        """
        INSERT INTO festivals (id, name, festival_date, max_places)
        VALUES (?, ?, ?, ?)
        """,
        [
            (
                festival["id"],
                festival["name"],
                festival["festival_date"],
                festival["max_places"],
            )
            for festival in festivals
        ],
    )


def import_participants(conn, filename: Path = PARTICIPANTS_FILE) -> None:
    participants = load_json(filename)
    conn.executemany(
        """
        INSERT INTO participants (id, name, email, phone, birth_date)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                participant["id"],
                participant["name"],
                participant["email"],
                # пустой телефон хранится как NULL
                participant.get("phone") or None,
                participant["birth_date"],
            )
            for participant in participants
        ],
    )


def import_applications(conn, filename: Path = APPLICATIONS_FILE) -> None:
    applications = load_json(filename)
    conn.executemany(
        """
        INSERT INTO applications (id, festival_id, participant_id, status)
        VALUES (?, ?, ?, ?)
        """,
        [
            (
                application["id"],
                application["festival_id"],
                application["participant_id"],
                application["status"],
            )
            for application in applications
        ],
    )


def import_all(conn, data_dir: Path = DATA_DIR) -> None:
    """Порядок важен: заявки ссылаются на фестивали и участников."""
    create_schema(conn)
    clear_tables(conn)
    import_festivals(conn, data_dir / "festivals.json")
    import_participants(conn, data_dir / "participants.json")
    import_applications(conn, data_dir / "applications.json")


def main() -> None:
    conn = get_connection()
    try:
        import_all(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print("Данные перенесены из JSON в SQLite.")


if __name__ == "__main__":
    main()
