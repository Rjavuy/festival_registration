"""Перенос данных из базы ПР7 (data/festivals.sqlite) в модели Django ORM.

Исходная база только читается. Записи создаются в базе Django
(db.sqlite3) с сохранением идентификаторов и связей. Перед запуском
должны быть применены миграции (python manage.py migrate).

Запуск из корня проекта:

    python db/import_sqlite_to_orm.py
"""

import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

import django

BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_DB = BASE_DIR / "data" / "festivals.sqlite"

# Корень проекта – в пути поиска модулей, чтобы найти festival_site.
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "festival_site.settings")
django.setup()

from django.db import transaction  # noqa: E402

from applications.models import Application  # noqa: E402
from festivals.models import Festival  # noqa: E402
from participants.models import Participant  # noqa: E402


def read_source(source_db: Path) -> tuple:
    """Прочитать три таблицы исходной базы."""
    if not source_db.exists():
        raise FileNotFoundError(f"Исходная база не найдена: {source_db}")
    with sqlite3.connect(source_db) as connection:
        connection.row_factory = sqlite3.Row
        festivals = connection.execute(
            "SELECT id, name, festival_date, max_places "
            "FROM festivals ORDER BY id"
        ).fetchall()
        participants = connection.execute(
            "SELECT id, name, email, phone, birth_date "
            "FROM participants ORDER BY id"
        ).fetchall()
        applications = connection.execute(
            "SELECT id, festival_id, participant_id, status "
            "FROM applications ORDER BY id"
        ).fetchall()
    return festivals, participants, applications


def import_from_sqlite(source_db: Path = SOURCE_DB) -> dict:
    """Перенести данные; повторный запуск обновляет записи по pk."""
    festivals, participants, applications = read_source(source_db)

    # Одна транзакция: при ошибке не сохранится ничего.
    with transaction.atomic():
        # Сначала независимые сущности, затем ссылающиеся на них заявки.
        for row in festivals:
            Festival.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "name": row["name"],
                    # строка YYYY-MM-DD -> объект date для DateField
                    "festival_date": date.fromisoformat(row["festival_date"]),
                    "max_places": row["max_places"],
                },
            )
        for row in participants:
            Participant.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "name": row["name"],
                    "email": row["email"],
                    # NULL в исходной базе -> пустая строка в модели
                    "phone": row["phone"] or "",
                    "birth_date": date.fromisoformat(row["birth_date"]),
                },
            )
        for row in applications:
            Application.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "festival_id": row["festival_id"],
                    "participant_id": row["participant_id"],
                    "status": row["status"],
                },
            )

    return {
        "festivals": Festival.objects.count(),
        "participants": Participant.objects.count(),
        "applications": Application.objects.count(),
    }


def main() -> None:
    counts = import_from_sqlite()
    print("Перенос данных завершён.")
    print(f"Фестивалей: {counts['festivals']}")
    print(f"Участников: {counts['participants']}")
    print(f"Заявок: {counts['applications']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
