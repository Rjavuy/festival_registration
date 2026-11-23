"""Тесты моделей, связей, миграций и переноса данных (ПР9)."""

from datetime import date
from io import StringIO

import pytest
from django.core.management import call_command
from django.db.models import ProtectedError

from applications.models import Application
from festivals.models import Festival
from participants.models import Participant


def test_no_missing_migrations(db):
    """Модели и миграции согласованы (makemigrations --check)."""
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


def test_transfer_counts(project_data):
    assert project_data == {
        "festivals": 4,
        "participants": 3,
        "applications": 5,
    }


def test_transfer_keeps_ids_and_links(project_data):
    application = Application.objects.select_related(
        "festival", "participant",
    ).get(pk=5)
    assert application.festival.name == "Зимний джазовый фестиваль"
    assert application.participant.name == "Олег Кузнецов"
    assert application.status == Application.Status.CANCELLED
    assert Festival.objects.get(pk=1).festival_date == date(2026, 12, 15)


def test_transfer_can_be_repeated(project_data, source_db):
    from db.import_sqlite_to_orm import import_from_sqlite

    assert import_from_sqlite(source_db) == project_data


def test_reverse_relations(project_data):
    festival = Festival.objects.get(pk=3)
    names = set(
        festival.applications.values_list("participant__name", flat=True)
    )
    assert names == {"Иван Петров", "Олег Кузнецов"}
    assert Participant.objects.get(pk=1).applications.count() == 2


def test_is_active_and_cancel(project_data):
    application = Application.objects.get(pk=2)
    assert application.is_active
    application.cancel()
    application.refresh_from_db()
    assert application.status == Application.Status.CANCELLED
    assert not application.is_active


def test_protect_on_delete(project_data):
    with pytest.raises(ProtectedError):
        Festival.objects.get(pk=1).delete()


def test_crud(db):
    festival = Festival.objects.create(
        name="Тестовый фестиваль",
        festival_date=date(2027, 1, 1),
        max_places=10,
    )
    festival.max_places = 20
    festival.save()
    assert Festival.objects.get(pk=festival.pk).max_places == 20
    festival.delete()
    assert not Festival.objects.filter(pk=festival.pk).exists()


def test_select_related_removes_n_plus_one(
    project_data,
    django_assert_num_queries,
):
    """select_related() заменяет N+1 запросов одним запросом с JOIN."""
    with django_assert_num_queries(1):
        for application in Application.objects.select_related(
            "festival", "participant",
        ):
            application.festival.name
            application.participant.name

    with django_assert_num_queries(1 + 2 * Application.objects.count()):
        for application in Application.objects.all():
            application.festival.name
            application.participant.name


def test_manager_methods(project_data):
    """Методы ApplicationQuerySet выбирают заявки по статусу и дате."""
    assert Application.objects.active().count() == 4
    assert Application.objects.cancelled().count() == 1
    assert list(
        Application.objects.for_date(date(2026, 12, 15)).values_list(
            "pk", flat=True,
        ),
    ) == [1, 2]
    assert Application.objects.for_festival(
        Festival.objects.get(pk=3),
    ).count() == 2


def test_default_status_and_phone(db):
    festival = Festival.objects.create(
        name="Ф", festival_date=date(2027, 1, 1), max_places=1,
    )
    participant = Participant.objects.create(
        name="Без телефона",
        email="nophone@example.com",
        birth_date=date(2000, 1, 1),
    )
    application = Application.objects.create(
        festival=festival, participant=participant,
    )
    assert application.status == Application.Status.SUBMITTED
    assert participant.phone == ""
