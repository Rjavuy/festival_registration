"""Тесты страниц Django, получающих данные через ORM (ПР9)."""

import pytest


@pytest.fixture
def client(client, project_data):
    """Клиент Django с перенесёнными данными проекта."""
    client.defaults["HTTP_HOST"] = "localhost"
    return client


def page(client, url, status=200):
    response = client.get(url)
    assert response.status_code == status
    return response.content.decode("utf-8")


def test_festival_list(client):
    html = page(client, "/festivals/")
    assert "Городской фестиваль искусств" in html
    assert "свободно 98 из 100" in html
    # фестиваль без заявок не пропадает из списка
    assert "свободно 50 из 50" in html


def test_festival_search(client):
    # icontains в SQLite не учитывает регистр только для латиницы
    html = page(client, "/festivals/?q=джаз")
    assert "Зимний джазовый фестиваль" in html
    assert "Летний рок-фестиваль" not in html


def test_festival_detail(client, project_data):
    from festivals.models import Festival

    festival = Festival.objects.get(pk=1)
    html = page(client, festival.get_absolute_url())
    assert "15.12.2026" in html
    assert "Анна Смирнова" in html
    assert festival.slug in festival.get_absolute_url()
    page(client, "/festivals/net-takogo-festivalya/", status=404)


def test_available_festivals(client):
    html = page(client, "/festivals/available/?date=2027-01-01&places=1")
    assert "Зимний джазовый фестиваль" in html
    assert "Городской фестиваль искусств" not in html
    assert "Фестиваль уличного театра" not in html


def test_available_festivals_empty_and_invalid(client):
    html = page(client, "/festivals/available/?date=2030-01-01")
    assert "подходящих фестивалей нет" in html
    html = page(client, "/festivals/available/?date=abc")
    assert "ГГГГ-ММ-ДД" in html


def test_applications_filter_by_status(client):
    html = page(client, "/applications/?status=Отменена")
    assert "№5." in html
    assert "№1." not in html
    html = page(client, "/applications/?status=active&sort=new")
    assert "Найдено: 4." in html


def test_applications_filter_by_related_fields(client):
    html = page(client, "/applications/?festival=3&participant=1")
    assert "Найдено: 1." in html
    assert "№3." in html
    html = page(client, "/applications/?date_from=2027-03-01")
    assert "Найдено: 2." in html


def test_applications_search_multiple_fields(client):
    assert "Найдено: 2." in page(client, "/applications/?q=oleg.k")
    assert "Найдено: 2." in page(client, "/applications/?q=театр")


def test_applications_invalid_params(client):
    html = page(
        client,
        "/applications/?date_from=xx&festival=abc&sort=drop&page=zzz",
    )
    assert "Дата указана неверно" in html
    assert "Найдено: 5." in html


def test_applications_sort_and_pagination(client):
    html = page(client, "/applications/?sort=new")
    assert html.index("№5.") < html.index("№4.")
    assert "№1." not in html  # третья запись уходит на вторую страницу
    html = page(client, "/applications/?sort=new&page=2")
    assert "№2." in html and "№1." in html
    assert "sort=new" in html  # ссылки пагинации сохраняют параметры


def test_application_detail(client):
    html = page(client, "/applications/1/")
    assert "Иван Петров" in html
    assert "Городской фестиваль искусств" in html
    page(client, "/applications/9999/", status=404)


def test_statistics(client):
    html = page(client, "/applications/statistics/")
    assert "активных заявок" in html
    assert "88,0" in html
    html = page(client, "/applications/statistics/?min=5")
    assert "Нет фестивалей с таким числом заявок" in html


def test_homepage(client):
    html = page(client, "/")
    assert "Ближайшие фестивали" in html
    assert "Заявок в работе (кроме отменённых и отклонённых): 4" in html
