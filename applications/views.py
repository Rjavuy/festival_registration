"""Страницы заявок и статистики: данные через Django ORM (ПР9)."""

from datetime import date

from django.core.paginator import Paginator
from django.db.models import (
    Avg,
    BooleanField,
    Count,
    ExpressionWrapper,
    F,
    Max,
    Min,
    Q,
    Sum,
)
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from festivals.models import Festival
from participants.models import Participant

from .models import Application

ACTIVE = Application.ACTIVE_STATUSES

# Записей на странице списка заявок.
APPLICATIONS_PER_PAGE = 3

# Разрешённые значения параметра sort -> поля для order_by().
# Пользовательский ввод не передаётся в order_by() напрямую.
SORT_FIELDS = {
    "id": ("id",),
    "date": ("festival__festival_date", "id"),
    "festival": ("festival__name", "id"),
    "participant": ("participant__name", "id"),
    "status": ("status", "id"),
    "new": ("-id",),
}
DEFAULT_SORT = "id"


def applications(request: HttpRequest) -> HttpResponse:
    """Список заявок: поиск, фильтры, сортировка и пагинация."""
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    festival_id = request.GET.get("festival", "").strip()
    participant_id = request.GET.get("participant", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    sort = request.GET.get("sort", DEFAULT_SORT).strip()
    errors = []

    applications_list = Application.objects.all()

    # Поиск по нескольким полям связанных моделей (условие «ИЛИ»).
    if query:
        applications_list = applications_list.filter(
            Q(participant__name__icontains=query)
            | Q(participant__email__icontains=query)
            | Q(festival__name__icontains=query)
        )

    # Фильтр по одному полю; неизвестный статус игнорируется.
    if status in Application.Status.values:
        applications_list = applications_list.filter(status=status)
    elif status == "active":
        # Метод собственного менеджера заявок (ПР10).
        applications_list = applications_list.active()
    else:
        status = ""

    # Фильтры по внешним ключам; нечисловые значения игнорируются.
    if festival_id.isdigit():
        applications_list = applications_list.filter(
            festival_id=int(festival_id)
        )
    else:
        festival_id = ""
    if participant_id.isdigit():
        applications_list = applications_list.filter(
            participant_id=int(participant_id)
        )
    else:
        participant_id = ""

    # Фильтр по полю связанной модели с проверкой даты.
    if date_from:
        try:
            on_date = date.fromisoformat(date_from)
        except ValueError:
            errors.append("Дата указана неверно – фильтр по дате не применён.")
        else:
            applications_list = applications_list.filter(
                festival__festival_date__gte=on_date
            )

    if sort not in SORT_FIELDS:
        sort = DEFAULT_SORT

    # Только нужные поля: значения связанных моделей через F(),
    # результат – словари (values()), JOIN формирует ORM.
    applications_list = (
        applications_list
        .annotate(
            festival_name=F("festival__name"),
            festival_date=F("festival__festival_date"),
            participant_name=F("participant__name"),
            is_active=ExpressionWrapper(
                Q(status__in=ACTIVE),
                output_field=BooleanField(),
            ),
        )
        .order_by(*SORT_FIELDS[sort])
        .values(
            "id",
            "status",
            "is_active",
            "festival_id",
            "festival_name",
            "festival_date",
            "participant_name",
        )
    )

    # Пагинация после фильтрации и сортировки;
    # get_page() сам обрабатывает некорректный номер страницы.
    paginator = Paginator(applications_list, APPLICATIONS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "applications": page_obj,
        "page_obj": page_obj,
        "statistics": (
            Application.objects
            .values("status")
            .annotate(applications_count=Count("id"))
            .order_by("status")
        ),
        "statuses": Application.Status.values,
        "festivals": Festival.objects.order_by("name"),
        "participants": Participant.objects.order_by("name"),
        "query": query,
        "selected_status": status,
        "selected_festival": festival_id,
        "selected_participant": participant_id,
        "date_from": date_from,
        "sort": sort,
        "errors": errors,
    }
    return render(request, "applications/application_list.html", context)


def application_detail(
    request: HttpRequest,
    application_id: int,
) -> HttpResponse:
    """Карточка заявки со связанными фестивалем и участником; иначе 404."""
    application = get_object_or_404(
        Application.objects.select_related("festival", "participant"),
        pk=application_id,
    )
    context = {
        "application": application,
    }
    return render(request, "applications/application_detail.html", context)


# Сортировка таблицы заполненности на странице статистики.
LOAD_SORT_FIELDS = {
    "taken": ("-taken", "name"),
    "free": ("-free", "name"),
    "name": ("name",),
    "date": ("festival_date",),
}


def statistics(request: HttpRequest) -> HttpResponse:
    """Статистика: агрегирование и аннотирование."""
    min_value = request.GET.get("min", "2").strip()
    min_count = int(min_value) if min_value.isdigit() else 2
    load_sort = request.GET.get("load_sort", "taken").strip()
    if load_sort not in LOAD_SORT_FIELDS:
        load_sort = "taken"

    active_applications = Count("applications", filter=Q(
        applications__status__in=ACTIVE,
    ))

    # Сводные показатели по всем фестивалям – один словарь.
    summary = Festival.objects.aggregate(
        festivals_count=Count("id"),
        total_places=Sum("max_places"),
        avg_places=Avg("max_places"),
        first_date=Min("festival_date"),
        last_date=Max("festival_date"),
    )

    # Показатель для каждого фестиваля: фестивали без заявок
    # остаются в результате со значением 0.
    festival_load = (
        Festival.objects
        .annotate(taken=active_applications)
        .annotate(free=F("max_places") - F("taken"))
        .order_by(*LOAD_SORT_FIELDS[load_sort])
    )

    context = {
        "active_count": Application.objects.active().count(),
        "summary": summary,
        "status_counts": (
            Application.objects
            .values("status")
            .annotate(applications_count=Count("id"))
            .order_by("status")
        ),
        "festival_load": festival_load,
        "load_sort": load_sort,
        "popular": (
            Festival.objects
            .annotate(active_count=active_applications)
            .filter(active_count__gte=min_count)
            .order_by("-active_count", "name")
        ),
        "min_count": min_count,
        "participants": (
            Participant.objects
            .annotate(
                total_count=Count("applications"),
                active_count=active_applications,
            )
            .order_by("-total_count", "name")
        ),
    }
    return render(request, "applications/statistics.html", context)
