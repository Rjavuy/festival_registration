"""Тесты страниц Django, получающих данные из SQLite (ПР7)."""

import os

import django
import pytest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "festival_site.settings")
django.setup()

from django.test import Client  # noqa: E402

from db import database  # noqa: E402
from db.import_json import DATA_DIR, import_all  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Клиент Django, работающий с временной копией базы."""
    db_path = tmp_path / "test.sqlite"
    connection = database.get_connection(db_path)
    import_all(connection, DATA_DIR)
    connection.commit()
    connection.close()
    monkeypatch.setattr(database, "DB_PATH", db_path)
    return Client(HTTP_HOST="localhost")


def page(client, url, status=200):
    response = client.get(url)
    assert response.status_code == status
    return response.content.decode("utf-8")


def test_festival_list(client):
    html = page(client, "/festivals/")
    assert "Городской фестиваль искусств" in html
    assert "свободно 98 из 100" in html


def test_festival_search(client):
    html = page(client, "/festivals/?q=джаз")
    assert "Зимний джазовый фестиваль" in html
    assert "Летний рок-фестиваль" not in html


def test_festival_detail(client):
    html = page(client, "/festivals/1/")
    assert "15.12.2026" in html
    assert "Анна Смирнова" in html
    page(client, "/festivals/9999/", status=404)


def test_available_festivals(client):
    html = page(client, "/festivals/available/?date=2027-01-01&places=1")
    assert "Зимний джазовый фестиваль" in html
    assert "Городской фестиваль искусств" not in html
    # на фестивале уличного театра свободных мест нет
    assert "Фестиваль уличного театра" not in html


def test_available_festivals_empty_and_invalid(client):
    html = page(client, "/festivals/available/?date=2030-01-01")
    assert "подходящих фестивалей нет" in html
    html = page(client, "/festivals/available/?date=abc")
    assert "ГГГГ-ММ-ДД" in html


def test_applications_list_and_filter(client):
    html = page(client, "/applications/")
    assert "Олег Кузнецов" in html
    html = page(client, "/applications/?status=Отменена")
    assert "№5." in html
    assert "№1." not in html


def test_application_detail(client):
    html = page(client, "/applications/1/")
    assert "Иван Петров" in html
    assert "Городской фестиваль искусств" in html
    page(client, "/applications/9999/", status=404)


def test_statistics(client):
    html = page(client, "/applications/statistics/")
    assert "активных заявок" in html
    assert "Фестиваль уличного театра" in html


def test_homepage_upcoming(client):
    html = page(client, "/")
    assert "Ближайшие фестивали" in html
