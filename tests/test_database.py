"""Тесты слоя базы данных SQLite (ПР7)."""

import sqlite3

import pytest

from db import database
from db.import_json import DATA_DIR, import_all


@pytest.fixture
def conn(tmp_path):
    """Временная база с данными из JSON-файлов проекта."""
    connection = database.get_connection(tmp_path / "test.sqlite")
    import_all(connection, DATA_DIR)
    connection.commit()
    yield connection
    connection.close()


def test_tables_created(conn):
    tables = {
        row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    assert {"festivals", "participants", "applications"} <= tables


def test_foreign_keys_declared(conn):
    references = {
        row[2] for row in conn.execute("PRAGMA foreign_key_list(applications)")
    }
    assert references == {"festivals", "participants"}


def test_import_counts_match_json(conn):
    counts = {
        table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ("festivals", "participants", "applications")
    }
    assert counts == {"festivals": 4, "participants": 3, "applications": 5}


def test_import_can_be_repeated(conn):
    import_all(conn, DATA_DIR)
    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
    assert count == 5


def test_foreign_key_is_checked(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO applications (festival_id, participant_id) "
            "VALUES (?, ?)",
            (999, 1),
        )


def test_status_is_checked(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO applications (festival_id, participant_id, status) "
            "VALUES (?, ?, ?)",
            (1, 1, "Неизвестно"),
        )


def test_default_status(conn):
    cursor = conn.execute(
        "INSERT INTO applications (festival_id, participant_id) VALUES (?, ?)",
        (2, 1),
    )
    status = conn.execute(
        "SELECT status FROM applications WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()[0]
    assert status == "Отправлена"


def test_parameter_is_not_part_of_sql(conn):
    rows = conn.execute(
        "SELECT id FROM festivals WHERE name = ?",
        ("x' OR '1' = '1",),
    ).fetchall()
    assert rows == []


def test_free_places_query(conn):
    rows = conn.execute(
        """
        SELECT festivals.id,
               festivals.max_places - COUNT(applications.id) AS free
        FROM festivals
        LEFT JOIN applications
            ON applications.festival_id = festivals.id
            AND applications.status IN ('Отправлена', 'Одобрена')
        GROUP BY festivals.id
        ORDER BY festivals.id
        """
    ).fetchall()
    assert rows == [(1, 98), (2, 50), (3, 0), (4, 200)]


def test_fetch_all_returns_rows_by_name(tmp_path, monkeypatch):
    db_path = tmp_path / "test.sqlite"
    connection = database.get_connection(db_path)
    import_all(connection, DATA_DIR)
    connection.commit()
    connection.close()
    monkeypatch.setattr(database, "DB_PATH", db_path)

    row = database.fetch_one(
        "SELECT name FROM festivals WHERE id = ?", (2,)
    )
    assert row["name"] == "Зимний джазовый фестиваль"
    assert database.fetch_one(
        "SELECT name FROM festivals WHERE id = ?", (999,)
    ) is None
