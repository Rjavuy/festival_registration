"""Страницы фестивалей: данные получаются через Django ORM (ПР9)."""

from datetime import date

from django.contrib import messages
from django.db.models import (
    BooleanField,
    Count,
    ExpressionWrapper,
    F,
    Q,
    QuerySet,
)
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from applications.models import Application

from .forms import AvailableFestivalsForm, FestivalForm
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


def festival_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Карточка фестиваля и заявки на него; если не найден – 404."""
    today = date.today()
    festival = get_object_or_404(festivals_with_places(today), slug=slug)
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
    # Форма проверяет дату и число мест (ПР11); при первом открытии
    # страницы она пустая и результаты не показываются.
    form = AvailableFestivalsForm(request.GET or None)
    results = Festival.objects.none()

    if form.is_valid():
        on_date = form.cleaned_data["date"]
        places = form.cleaned_data["places"] or 1
        # Несколько условий: дата фестиваля не раньше выбранной
        # и свободных мест не меньше нужного (фильтр по аннотации –
        # аналог HAVING).
        results = (
            festivals_with_places(on_date)
            .filter(festival_date__gte=on_date, free__gte=places)
            .order_by("festival_date")
        )

    context = {
        "form": form,
        "results": results,
        "searched": form.is_bound and form.is_valid(),
    }
    return render(request, "festivals/available.html", context)


def festival_create(request: HttpRequest) -> HttpResponse:
    """Добавление фестиваля через ModelForm, в том числе с изображением."""
    if request.method == "POST":
        # request.FILES обязателен для загрузки изображения (ПР11).
        form = FestivalForm(request.POST, request.FILES)
        if form.is_valid():
            festival = form.save()
            messages.success(request, "Фестиваль добавлен.")
            return redirect(festival.get_absolute_url())
    else:
        # Начальное значение даты – сегодня (ПР11, initial).
        form = FestivalForm(initial={"festival_date": timezone.localdate()})

    context = {
        "form": form,
        "title": "Добавить фестиваль",
    }
    return render(request, "festivals/festival_form.html", context)


def festival_update(
    request: HttpRequest,
    slug: str,
) -> HttpResponse:
    """Редактирование фестиваля; форма получает существующий объект."""
    festival = get_object_or_404(Festival, slug=slug)
    if request.method == "POST":
        form = FestivalForm(
            request.POST,
            request.FILES,
            instance=festival,
        )
        if form.is_valid():
            festival = form.save()
            messages.success(request, "Фестиваль изменён.")
            return redirect(festival.get_absolute_url())
    else:
        form = FestivalForm(instance=festival)

    context = {
        "form": form,
        "title": f"Редактировать «{festival.name}»",
        "festival": festival,
    }
    return render(request, "festivals/festival_form.html", context)
