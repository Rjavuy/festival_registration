"""Страницы фестивалей: данные получаются через Django ORM (ПР9)."""

from datetime import date

from django.db.models import (
    BooleanField,
    Count,
    ExpressionWrapper,
    F,
    Q,
    QuerySet,
)
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from applications.models import Application

from .models import Festival

# Условие «заявка активна» для подсчёта занятых мест через обратную связь
# festival.applications (related_name="applications").
ACTIVE_APPLICATIONS = Q(applications__status__in=Application.ACTIVE_STATUSES)


def festivals_with_places(today: date) -> QuerySet:
    """Фестивали с вычисляемыми полями taken, free и is_open.

    Count(..., filter=Q(...)) считает только активные заявки, при этом
    фестивали без заявок остаются в выборке со значением 0 (аналог
    LEFT JOIN из ПР7).
    """
    return (
        Festival.objects
        .annotate(taken=Count("applications", filter=ACTIVE_APPLICATIONS))
        .annotate(
            free=F("max_places") - F("taken"),
            is_open=ExpressionWrapper(
                Q(festival_date__gte=today),
                output_field=BooleanField(),
            ),
        )
    )


def festivals(request: HttpRequest) -> HttpResponse:
    """Список фестивалей с поиском по названию."""
    query = request.GET.get("q", "").strip()
    items = festivals_with_places(date.today()).order_by("festival_date")
    if query:
        # Поиск по строковому полю без учёта регистра.
        items = items.filter(name__icontains=query)
    context = {
        "items": items,
        "query": query,
    }
    return render(request, "festivals/festival_list.html", context)


def festival_detail(request: HttpRequest, festival_id: int) -> HttpResponse:
    """Карточка фестиваля и заявки на него; если не найден – 404."""
    today = date.today()
    festival = get_object_or_404(festivals_with_places(today), pk=festival_id)
    # Обратная связь: заявки фестиваля вместе с участниками одним запросом.
    festival_applications = (
        festival.applications
        .select_related("participant")
        .order_by("participant__name")
    )
    context = {
        "festival": festival,
        "can_apply": (
            festival.is_registration_open(today) and festival.free > 0
        ),
        "festival_applications": festival_applications,
    }
    return render(request, "festivals/festival_detail.html", context)


def available_festivals(request: HttpRequest) -> HttpResponse:
    """Фестивали, куда на выбранную дату можно подать заявку."""
    selected_date = request.GET.get("date", "").strip()
    places_value = request.GET.get("places", "1").strip()
    places = max(int(places_value), 1) if places_value.isdigit() else 1
    error = None
    results = Festival.objects.none()

    if selected_date:
        try:
            on_date = date.fromisoformat(selected_date)
        except ValueError:
            error = "Укажите дату в формате ГГГГ-ММ-ДД."
        else:
            # Несколько условий: дата фестиваля не раньше выбранной
            # и свободных мест не меньше нужного (фильтр по аннотации –
            # аналог HAVING).
            results = (
                festivals_with_places(on_date)
                .filter(festival_date__gte=on_date, free__gte=places)
                .order_by("festival_date")
            )

    context = {
        "selected_date": selected_date,
        "places": places,
        "results": results,
        "error": error,
    }
    return render(request, "festivals/available.html", context)
