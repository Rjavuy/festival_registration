"""Главная страница и обработчик ошибки 404."""

from datetime import date

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from db.database import fetch_all

# Ближайшие фестивали: ORDER BY + LIMIT (sql/queries.sql, запрос 3).
UPCOMING_SQL = """
    SELECT
        id,
        name,
        strftime('%d.%m.%Y', festival_date) AS date_display
    FROM festivals
    WHERE festival_date >= ?
    ORDER BY festival_date
    LIMIT ?;
"""


def index(request: HttpRequest) -> HttpResponse:
    """Главная страница: описание приложения и ближайшие фестивали."""
    context = {
        "upcoming": fetch_all(UPCOMING_SQL, (date.today().isoformat(), 3)),
    }
    return render(request, "homepage/index.html", context)


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Собственная страница ошибки 404."""
    return render(request, "homepage/404.html", status=404)
