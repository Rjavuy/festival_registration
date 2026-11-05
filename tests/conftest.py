"""Общие фикстуры: тестовая база Django с данными проекта."""

import pytest

from db import database
from db.import_json import DATA_DIR, import_all


@pytest.fixture
def source_db(tmp_path):
    """Временная база ПР7, собранная из JSON-файлов проекта."""
    path = tmp_path / "source.sqlite"
    connection = database.get_connection(path)
    import_all(connection, DATA_DIR)
    connection.commit()
    connection.close()
    return path


@pytest.fixture
def project_data(db, source_db):
    """Тестовая база Django, заполненная скриптом переноса ПР9."""
    from db.import_sqlite_to_orm import import_from_sqlite

    return import_from_sqlite(source_db)
