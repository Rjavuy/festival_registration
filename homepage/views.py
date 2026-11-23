"""Главная страница и обработчик ошибки 404."""

from datetime import date

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from applications.models import Application
from festivals.models import Festival

# Сколько ближайших фестивалей показывать на главной.
UPCOMING_LIMIT = 3


def index(request: HttpRequest) -> HttpResponse:
    """Главная страница: ближайшие фестивали (срез QuerySet = LIMIT)."""
    upcoming = (
        Festival.objects
        .filter(festival_date__gte=date.today())
        .order_by("festival_date")[:UPCOMING_LIMIT]
    )
    context = {
        "upcoming": upcoming,
        # Метод менеджера: только активные заявки (ПР10).
        "applications_in_work": Application.objects.active().count(),
    }
    return render(request, "homepage/index.html", context)


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Собственная страница ошибки 404."""
    return render(request, "homepage/404.html", status=404)
