"""Страницы заявок и статистики: данные из SQLite SQL-запросами (ПР7)."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from db.database import fetch_all, fetch_one

ACTIVE_STATUSES = ("Отправлена", "Одобрена")
ALL_STATUSES = ("Отправлена", "Одобрена", "Отклонена", "Отменена")

# Полная информация о заявках: JOIN трёх таблиц (sql/queries.sql, запрос 8);
# при выбранном статусе – фильтр WHERE (запрос 5).
APPLICATIONS_SQL = """
    SELECT
        applications.id,
        applications.status,
        applications.status IN (?, ?) AS is_active,
        festivals.id AS festival_id,
        festivals.name AS festival_name,
        strftime('%d.%m.%Y', festivals.festival_date) AS festival_date,
        participants.name AS participant_name
    FROM applications
    JOIN festivals
        ON applications.festival_id = festivals.id
    JOIN participants
        ON applications.participant_id = participants.id
    WHERE ? = '' OR applications.status = ?
    ORDER BY applications.id;
"""

# Карточка заявки (запрос 9).
APPLICATION_SQL = """
    SELECT
        applications.id,
        applications.status,
        applications.status IN (?, ?) AS is_active,
        festivals.id AS festival_id,
        festivals.name AS festival_name,
        strftime('%d.%m.%Y', festivals.festival_date) AS festival_date,
        participants.name AS participant_name,
        participants.email,
        participants.phone
    FROM applications
    JOIN festivals
        ON applications.festival_id = festivals.id
    JOIN participants
        ON applications.participant_id = participants.id
    WHERE applications.id = ?;
"""

# Количество заявок по статусам (запрос 13: GROUP BY).
STATUS_COUNTS_SQL = """
    SELECT
        status,
        COUNT(*) AS applications_count
    FROM applications
    GROUP BY status
    ORDER BY status;
"""

# Количество активных заявок (запрос 11: COUNT).
ACTIVE_COUNT_SQL = """
    SELECT COUNT(*) AS active_count
    FROM applications
    WHERE status IN (?, ?);
"""

# Сводка по фестивалям (запрос 12: COUNT, SUM, AVG, MIN, MAX).
FESTIVALS_SUMMARY_SQL = """
    SELECT
        COUNT(*) AS festivals_count,
        SUM(max_places) AS total_places,
        ROUND(AVG(max_places), 1) AS avg_places,
        strftime('%d.%m.%Y', MIN(festival_date)) AS first_date,
        strftime('%d.%m.%Y', MAX(festival_date)) AS last_date
    FROM festivals;
"""

# Заполненность фестивалей (запрос 14: LEFT JOIN + GROUP BY).
FESTIVAL_LOAD_SQL = """
    SELECT
        festivals.id,
        festivals.name,
        festivals.max_places,
        COUNT(applications.id) AS taken,
        festivals.max_places - COUNT(applications.id) AS free
    FROM festivals
    LEFT JOIN applications
        ON applications.festival_id = festivals.id
        AND applications.status IN (?, ?)
    GROUP BY festivals.id, festivals.name, festivals.max_places
    ORDER BY taken DESC, festivals.name;
"""

# Популярные фестивали (запрос 16: GROUP BY + HAVING).
POPULAR_SQL = """
    SELECT
        festivals.id,
        festivals.name,
        COUNT(applications.id) AS active_count
    FROM festivals
    JOIN applications
        ON applications.festival_id = festivals.id
    WHERE applications.status IN (?, ?)
    GROUP BY festivals.id, festivals.name
    HAVING COUNT(applications.id) >= ?
    ORDER BY active_count DESC, festivals.name;
"""

# Активность участников (запрос 17: LEFT JOIN + GROUP BY + SUM).
PARTICIPANTS_ACTIVITY_SQL = """
    SELECT
        participants.name,
        COUNT(applications.id) AS total_count,
        SUM(CASE WHEN applications.status IN (?, ?)
            THEN 1 ELSE 0 END) AS active_count
    FROM participants
    LEFT JOIN applications
        ON applications.participant_id = participants.id
    GROUP BY participants.id, participants.name
    ORDER BY total_count DESC, participants.name;
"""


def applications(request: HttpRequest) -> HttpResponse:
    """Список заявок с фильтром по статусу и количеством по статусам."""
    status = request.GET.get("status", "")
    if status not in ALL_STATUSES:
        status = ""
    context = {
        "applications": fetch_all(
            APPLICATIONS_SQL,
            (*ACTIVE_STATUSES, status, status),
        ),
        "statistics": fetch_all(STATUS_COUNTS_SQL),
        "statuses": ALL_STATUSES,
        "selected_status": status,
    }
    return render(request, "applications/application_list.html", context)


def application_detail(
    request: HttpRequest,
    application_id: int,
) -> HttpResponse:
    """Карточка заявки со сведениями о фестивале и участнике; иначе 404."""
    application = fetch_one(
        APPLICATION_SQL,
        (*ACTIVE_STATUSES, application_id),
    )
    context = {
        "application": application,
    }
    return render(
        request,
        "applications/application_detail.html",
        context,
        status=404 if application is None else 200,
    )


def statistics(request: HttpRequest) -> HttpResponse:
    """Статистика: агрегатные запросы и группировка."""
    min_count_value = request.GET.get("min", "2")
    min_count = int(min_count_value) if min_count_value.isdigit() else 2
    context = {
        "active_count": fetch_one(
            ACTIVE_COUNT_SQL, ACTIVE_STATUSES,
        )["active_count"],
        "summary": fetch_one(FESTIVALS_SUMMARY_SQL),
        "status_counts": fetch_all(STATUS_COUNTS_SQL),
        "festival_load": fetch_all(FESTIVAL_LOAD_SQL, ACTIVE_STATUSES),
        "popular": fetch_all(POPULAR_SQL, (*ACTIVE_STATUSES, min_count)),
        "min_count": min_count,
        "participants": fetch_all(
            PARTICIPANTS_ACTIVITY_SQL, ACTIVE_STATUSES,
        ),
    }
    return render(request, "applications/statistics.html", context)
