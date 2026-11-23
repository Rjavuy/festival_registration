"""Тесты административной панели и менеджера заявок (ПР10)."""

from datetime import date

import pytest
from django.contrib import admin
from django.contrib.auth.models import User
from django.urls import reverse

from applications.models import Application
from festivals.models import Festival
from participants.models import Participant


@pytest.fixture
def admin_client(client, project_data):
    """Клиент, вошедший в административную панель суперпользователем."""
    user = User.objects.create_superuser(
        username="admin",
        email="admin@example.com",
        password="secret",
    )
    client.force_login(user)
    client.defaults["HTTP_HOST"] = "localhost"
    return client


def changelist_url(model):
    opts = model._meta
    return reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist")


def change_url(obj):
    opts = obj._meta
    return reverse(
        f"admin:{opts.app_label}_{opts.model_name}_change",
        args=[obj.pk],
    )


def test_models_registered():
    """Все три модели зарегистрированы в административной панели."""
    assert Festival in admin.site._registry
    assert Participant in admin.site._registry
    assert Application in admin.site._registry


@pytest.mark.parametrize("model", [Festival, Participant, Application])
def test_changelist_opens(admin_client, model):
    """Список записей каждой модели открывается без ошибок."""
    response = admin_client.get(changelist_url(model))
    assert response.status_code == 200


@pytest.mark.parametrize("model", [Festival, Participant, Application])
def test_change_page_opens(admin_client, model):
    """Карточка редактирования модели открывается без ошибок."""
    obj = model.objects.order_by("pk").first()
    response = admin_client.get(change_url(obj))
    assert response.status_code == 200
    assert "Изменить" in response.content.decode("utf-8")


def test_admin_index_is_localized(admin_client):
    """На главной странице админки видны русские названия приложений."""
    response = admin_client.get(reverse("admin:index"))
    html = response.content.decode("utf-8")
    assert response.status_code == 200
    assert "Фестивали" in html
    assert "Участники" in html
    assert "Заявки" in html


def test_festival_columns_and_annotation(admin_client):
    """Вычисляемые столбцы фестиваля считаются одним запросом."""
    response = admin_client.get(changelist_url(Festival))
    html = response.content.decode("utf-8")
    assert "Активных заявок" in html
    assert "Свободных мест" in html
    rows = {row.pk: row for row in response.context["cl"].result_list}
    festival = Festival.objects.get(pk=1)
    assert rows[1].active_count == 2
    assert rows[1].free_places_value == festival.max_places - 2
    # Отменённая заявка не занимает место.
    assert rows[2].active_count == 0
    assert rows[2].free_places_value == Festival.objects.get(pk=2).max_places


def test_festival_search(admin_client):
    """Поиск фестивалей по названию."""
    response = admin_client.get(changelist_url(Festival), {"q": "джаз"})
    assert [obj.pk for obj in response.context["cl"].result_list] == [2]


def test_festival_inline(admin_client):
    """В карточке фестиваля отображаются связанные заявки (inline)."""
    response = admin_client.get(change_url(Festival.objects.get(pk=1)))
    html = response.content.decode("utf-8")
    assert "applications-0-id" in html
    assert "Анна Смирнова" in html


def test_application_filters_and_search(admin_client):
    """Фильтр по статусу и поиск по связанным моделям."""
    url = changelist_url(Application)
    response = admin_client.get(url, {"status__exact": "Отменена"})
    assert all(
        obj.status == Application.Status.CANCELLED
        for obj in response.context["cl"].result_list
    )
    response = admin_client.get(url, {"q": "Кузнецов"})
    assert [obj.pk for obj in response.context["cl"].result_list] == [4, 5]


def test_application_actions(admin_client):
    """Массовое действие «Отменить» меняет статус выбранных заявок."""
    url = changelist_url(Application)
    response = admin_client.post(
        url,
        {
            "action": "cancel_applications",
            "_selected_action": ["1", "2"],
        },
        follow=True,
    )
    assert response.status_code == 200
    assert Application.objects.get(pk=1).status == Application.Status.CANCELLED
    assert Application.objects.get(pk=2).status == Application.Status.CANCELLED
    assert "Отменено заявок: 2" in response.content.decode("utf-8")


def test_generated_field_recalculates(project_data):
    """GeneratedField is_large пересчитывается базой при изменении мест."""
    festival = Festival.objects.get(pk=3)
    assert festival.is_large is False
    festival.max_places = 120
    festival.save()
    festival.refresh_from_db()
    assert festival.is_large is True


def test_queryset_manager(project_data):
    """Методы собственного менеджера возвращают нужные заявки."""
    assert Application.objects.active().count() == 4
    assert Application.objects.cancelled().count() == 1
    assert list(
        Application.objects.for_date(date(2026, 12, 15)).values_list(
            "pk", flat=True,
        ),
    ) == [1, 2]
    festival = Festival.objects.get(pk=1)
    assert Application.objects.for_festival(festival).count() == 2
