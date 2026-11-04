"""Страницы фестивалей: данные получаются из SQLite SQL-запросами (ПР7)."""

from datetime import date

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from db.database import fetch_all, fetch_one

# Активные заявки занимают место на фестивале.
ACTIVE_STATUSES = ("Отправлена", "Одобрена")

# Занятые и свободные места каждого фестиваля (sql/queries.sql, запрос 14);
# необязательный фильтр по части названия (запрос 4).
FESTIVALS_SQL = """
    SELECT
        festivals.id,
        festivals.name,
        festivals.festival_date,
        strftime('%d.%m.%Y', festivals.festival_date) AS date_display,
        festivals.max_places,
        COUNT(applications.id) AS taken,
        festivals.max_places - COUNT(applications.id) AS free,
        festivals.festival_date >= ? AS is_open
    FROM festivals
    LEFT JOIN applications
        ON applications.festival_id = festivals.id
        AND applications.status IN (?, ?)
    WHERE festivals.name LIKE '%' || ? || '%'
    GROUP BY festivals.id, festivals.name, festivals.festival_date,
        festivals.max_places
    ORDER BY festivals.festival_date;
"""

FESTIVAL_SQL = """
    SELECT
        festivals.id,
        festivals.name,
        festivals.festival_date,
        strftime('%d.%m.%Y', festivals.festival_date) AS date_display,
        festivals.max_places,
        COUNT(applications.id) AS taken,
        festivals.max_places - COUNT(applications.id) AS free,
        festivals.festival_date >= ? AS is_open
    FROM festivals
    LEFT JOIN applications
        ON applications.festival_id = festivals.id
        AND applications.status IN (?, ?)
    WHERE festivals.id = ?
    GROUP BY festivals.id;
"""

# Заявки на фестиваль с именами участников (запрос 10).
FESTIVAL_APPLICATIONS_SQL = """
    SELECT
        applications.id,
        applications.status,
        applications.status IN (?, ?) AS is_active,
        participants.name AS participant_name
    FROM applications
    JOIN participants
        ON applications.participant_id = participants.id
    WHERE applications.festival_id = ?
    ORDER BY participants.name;
"""

# Фестивали, открытые для заявок на дату, со свободными местами
# не меньше заданного числа (запрос 15: GROUP BY + HAVING).
AVAILABLE_SQL = """
    SELECT
        festivals.id,
        festivals.name,
        festivals.festival_date,
        strftime('%d.%m.%Y', festivals.festival_date) AS date_display,
        festivals.max_places,
        festivals.max_places - COUNT(applications.id) AS free
    FROM festivals
    LEFT JOIN applications
        ON applications.festival_id = festivals.id
        AND applications.status IN (?, ?)
    WHERE festivals.festival_date >= ?
    GROUP BY festivals.id, festivals.name, festivals.festival_date,
        festivals.max_places
    HAVING festivals.max_places - COUNT(applications.id) >= ?
    ORDER BY festivals.festival_date;
"""


def festivals(request: HttpRequest) -> HttpResponse:
    """Список фестивалей со свободными местами и поиском по названию."""
    query = request.GET.get("q", "").strip()
    items = fetch_all(
        FESTIVALS_SQL,
        (date.today().isoformat(), *ACTIVE_STATUSES, query),
    )
    context = {
        "items": items,
        "query": query,
    }
    return render(request, "festivals/festival_list.html", context)


def festival_detail(request: HttpRequest, festival_id: int) -> HttpResponse:
    """Карточка фестиваля и заявки на него; если не найден – код 404."""
    festival = fetch_one(
        FESTIVAL_SQL,
        (date.today().isoformat(), *ACTIVE_STATUSES, festival_id),
    )
    context = {
        "festival": festival,
    }
    if festival is not None:
        context.update({
            "can_apply": festival["is_open"] and festival["free"] > 0,
            "festival_applications": fetch_all(
                FESTIVAL_APPLICATIONS_SQL,
                (*ACTIVE_STATUSES, festival_id),
            ),
        })
    return render(
        request,
        "festivals/festival_detail.html",
        context,
        status=404 if festival is None else 200,
    )


def available_festivals(request: HttpRequest) -> HttpResponse:
    """Поиск фестивалей, куда можно подать заявку на выбранную дату."""
    selected_date = request.GET.get("date", "")
    places_value = request.GET.get("places", "1")
    places = int(places_value) if places_value.isdigit() else 1
    places = max(places, 1)
    error = None
    results = []

    if selected_date:
        try:
            date.fromisoformat(selected_date)
        except ValueError:
            error = "Укажите дату в формате ГГГГ-ММ-ДД."
        else:
            results = fetch_all(
                AVAILABLE_SQL,
                (*ACTIVE_STATUSES, selected_date, places),
            )

    context = {
        "selected_date": selected_date,
        "places": places,
        "results": results,
        "error": error,
    }
    return render(request, "festivals/available.html", context)
