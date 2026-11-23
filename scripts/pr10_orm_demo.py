"""Демонстрация ORM-запросов практической работы № 10.

Запуск из корня проекта:

    python scripts/pr10_orm_demo.py

Скрипт только читает данные, кроме блока с F()/update(): изменения
выполняются внутри транзакции и откатываются.
"""

import os
import sys
from datetime import date

import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "festival_site.settings")
django.setup()

from django.db import transaction  # noqa: E402
from django.db.models import (  # noqa: E402
    Avg,
    Count,
    F,
    Max,
    Min,
    Q,
    Sum,
)
from django.test.utils import CaptureQueriesContext  # noqa: E402
from django.db import connection  # noqa: E402

from applications.models import Application  # noqa: E402
from festivals.models import Festival  # noqa: E402
from participants.models import Participant  # noqa: E402


def title(text):
    print()
    print("=" * 72)
    print(text)
    print("=" * 72)


def show(label, queryset, attr="pk"):
    print(f"\n{label}")
    print(f"SQL: {queryset.query}")
    print(f"Результат: {list(queryset.values_list(attr, flat=True))}")


def main():
    title("1. all() и count()")
    print("Фестивалей:", Festival.objects.count())
    print("Участников:", Participant.objects.count())
    print("Заявок:", Application.objects.count())

    title("2. filter() по одному и нескольким условиям")
    show(
        "Активные заявки (status in ACTIVE_STATUSES):",
        Application.objects.filter(
            status__in=Application.ACTIVE_STATUSES,
        ).order_by("pk"),
    )
    show(
        "Заявки фестиваля №1:",
        Application.objects.filter(festival_id=1).order_by("pk"),
    )

    title("3. exclude()")
    show(
        "Заявки, кроме отменённых:",
        Application.objects.exclude(
            status=Application.Status.CANCELLED,
        ).order_by("pk"),
    )

    title("4. Q-объекты: OR и NOT")
    show(
        "Участники с заявкой на фестиваль №1 или №2:",
        Participant.objects.filter(
            Q(applications__festival_id=1) | Q(applications__festival_id=2),
        ).distinct().order_by("pk"),
    )
    show(
        "Фестивали без отменённых заявок:",
        Festival.objects.exclude(
            applications__status=Application.Status.CANCELLED,
        ).order_by("pk"),
    )

    title("5. order_by(), срез (LIMIT) и сдвиг (OFFSET)")
    show(
        "Три ближайших фестиваля:",
        Festival.objects.order_by("festival_date")[:3],
        "name",
    )
    show(
        "Пропустить две заявки, взять две:",
        Application.objects.order_by("pk")[2:4],
    )

    title("6. Получение одного объекта: get()")
    festival = Festival.objects.get(pk=1)
    print(f"get(pk=1): {festival}")
    print("get_absolute_url():", festival.get_absolute_url())

    title("7. values(), values_list() и annotate()")
    for row in Application.objects.values(
        "status",
    ).annotate(total=Count("id")).order_by("status"):
        print(row)
    print(
        "values_list названий фестивалей:",
        list(Festival.objects.values_list("name", flat=True)),
    )

    title("8. aggregate(): Count, Sum, Avg, Min, Max")
    print(Festival.objects.aggregate(
        count=Count("id"),
        total_places=Sum("max_places"),
        avg_places=Avg("max_places"),
        min_places=Min("max_places"),
        max_places=Max("max_places"),
    ))

    title("9. annotate() + Count(filter=Q(...)) + F()")
    rows = Festival.objects.annotate(
        taken=Count(
            "applications",
            filter=Q(
                applications__status__in=Application.ACTIVE_STATUSES,
            ),
        ),
        free=F("max_places") - Count(
            "applications",
            filter=Q(
                applications__status__in=Application.ACTIVE_STATUSES,
            ),
        ),
    ).order_by("festival_date")
    for row in rows:
        print(
            f"{row.name}: мест {row.max_places}, "
            f"занято {row.taken}, свободно {row.free}",
        )

    title("10. select_related() и проблема N+1")
    plain = Application.objects.all()
    with CaptureQueriesContext(connection) as plain_queries:
        for application in plain:
            application.festival.name
            application.participant.name
    print("Без select_related():", len(plain_queries), "запросов")

    joined = Application.objects.select_related("festival", "participant")
    with CaptureQueriesContext(connection) as joined_queries:
        for application in joined:
            application.festival.name
            application.participant.name
    print("С select_related():", len(joined_queries), "запросов")
    print("SQL:", joined.query)

    title("11. Собственный менеджер ApplicationQuerySet")
    print("active():", Application.objects.active().count())
    print("cancelled():", Application.objects.cancelled().count())
    print(
        "for_date(2026-12-15):",
        list(Application.objects.for_date(date(2026, 12, 15))),
    )
    print(
        "for_festival(festival №1):",
        Application.objects.for_festival(festival).count(),
    )

    title("12. F() и update() (изменения откатываются)")
    with transaction.atomic():
        festival = Festival.objects.get(pk=4)
        before = festival.max_places
        Festival.objects.filter(pk=4).update(max_places=F("max_places") + 10)
        festival.refresh_from_db()
        print(f"max_places: {before} -> {festival.max_places}")
        print("is_large (GeneratedField):", festival.is_large)
        transaction.set_rollback(True)
    festival.refresh_from_db()
    print("После отката max_places:", festival.max_places)


if __name__ == "__main__":
    main()
