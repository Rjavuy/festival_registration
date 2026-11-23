"""Страницы заявок и статистики: данные через Django ORM (ПР9)."""

from django.contrib import messages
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
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from festivals.models import Festival
from participants.models import Participant

from .forms import (
    DEFAULT_SORT,
    SORT_FIELDS,
    ApplicationFilterForm,
    ApplicationForm,
)
from .models import Application

ACTIVE = Application.ACTIVE_STATUSES

# Записей на странице списка заявок.
APPLICATIONS_PER_PAGE = 3


def applications(request: HttpRequest) -> HttpResponse:
    """Список заявок: форма фильтрации, сортировка и пагинация."""
    # Форма разбирает и проверяет GET-параметры (ПР11). При первом
    # открытии страницы она не связана с данными и просто пуста.
    form = ApplicationFilterForm(request.GET or None)
    if form.is_bound:
        form.is_valid()
        data = form.cleaned_data
    else:
        data = {}

    query = data.get("q", "")
    status = data.get("status", "")
    festival = data.get("festival")
    participant = data.get("participant")
    date_from = data.get("date_from")
    sort = data.get("sort") or DEFAULT_SORT
    if sort not in SORT_FIELDS:
        sort = DEFAULT_SORT

    applications_list = Application.objects.all()

    # Поиск по нескольким полям связанных моделей (условие «ИЛИ»).
    if query:
        applications_list = applications_list.filter(
            Q(participant__name__icontains=query)
            | Q(participant__email__icontains=query)
            | Q(festival__name__icontains=query)
        )

    # Фильтр по статусу: конкретный статус или только активные.
    if status in Application.Status.values:
        applications_list = applications_list.filter(status=status)
    elif status == "active":
        applications_list = applications_list.active()

    # Фильтры по выбранным объектам формы.
    if festival is not None:
        applications_list = applications_list.filter(festival=festival)
    if participant is not None:
        applications_list = applications_list.filter(
            participant=participant,
        )

    # Фильтр по дате фестиваля: поле формы уже проверено.
    if date_from is not None:
        applications_list = applications_list.filter(
            festival__festival_date__gte=date_from,
        )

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
        "form": form,
        "applications": page_obj,
        "page_obj": page_obj,
        "statistics": (
            Application.objects
            .values("status")
            .annotate(applications_count=Count("id"))
            .order_by("status")
        ),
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


def application_create(request: HttpRequest) -> HttpResponse:
    """Подача заявки через ModelForm с проверкой правил проекта."""
    if request.method == "POST":
        form = ApplicationForm(request.POST)
        if form.is_valid():
            application = form.save()
            messages.success(
                request,
                f"Заявка №{application.pk} успешно подана.",
            )
            return redirect(
                "applications:detail",
                application_id=application.pk,
            )
    else:
        # Начальные значения из ссылок «Подать заявку» на страницах
        # фестиваля и участника.
        initial = {}
        festival_id = request.GET.get("festival", "")
        if festival_id.isdigit():
            festival = Festival.objects.filter(
                pk=int(festival_id),
            ).first()
            if festival is not None:
                initial["festival"] = festival
        participant_id = request.GET.get("participant", "")
        if participant_id.isdigit():
            participant = Participant.objects.filter(
                pk=int(participant_id),
            ).first()
            if participant is not None:
                initial["participant"] = participant
        form = ApplicationForm(initial=initial)

    context = {
        "form": form,
        "title": "Подать заявку",
    }
    return render(request, "applications/application_form.html", context)


def application_update(
    request: HttpRequest,
    application_id: int,
) -> HttpResponse:
    """Редактирование активной заявки тем же ModelForm с instance."""
    application = get_object_or_404(
        Application.objects.active(),
        pk=application_id,
    )
    if request.method == "POST":
        form = ApplicationForm(request.POST, instance=application)
        if form.is_valid():
            form.save()
            messages.success(request, "Заявка изменена.")
            return redirect(
                "applications:detail",
                application_id=application.pk,
            )
    else:
        form = ApplicationForm(instance=application)

    context = {
        "form": form,
        "title": f"Редактировать заявку №{application.pk}",
    }
    return render(request, "applications/application_form.html", context)


@require_POST
def application_cancel(
    request: HttpRequest,
    application_id: int,
) -> HttpResponse:
    """Отменить активную заявку POST-запросом (не удаляя запись)."""
    application = get_object_or_404(
        Application.objects.active(),
        pk=application_id,
    )
    application.cancel()
    messages.success(request, f"Заявка №{application.pk} отменена.")
    return redirect("applications:detail", application_id=application.pk)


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
