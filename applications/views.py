"""Страницы заявок и статистики на классовых представлениях (ПР13)."""

from django.contrib import messages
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
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from festival_site.utils import DataMixin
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

# Сортировка таблицы заполненности на странице статистики.
LOAD_SORT_FIELDS = {
    "taken": ("-taken", "name"),
    "free": ("-free", "name"),
    "name": ("name",),
    "date": ("festival_date",),
}


class ApplicationListView(DataMixin, ListView):
    """Список заявок: форма фильтрации, сортировка и пагинация."""

    model = Application
    template_name = "applications/application_list.html"
    context_object_name = "applications"
    title_page = "Заявки"
    # Пустой результат – обычная страница с сообщением, а не 404.
    allow_empty = True

    def get_queryset(self):
        """Применить проверенные GET-параметры к выборке заявок."""
        # Форма разбирает и проверяет GET-параметры (ПР11). При первом
        # открытии страницы она не связана с данными и просто пуста.
        self.filter_form = ApplicationFilterForm(self.request.GET or None)
        if self.filter_form.is_bound:
            self.filter_form.is_valid()
            data = self.filter_form.cleaned_data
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
        # Сохраняем выборку, чтобы получить её количество в контексте.
        self.applications_queryset = applications_list
        return applications_list

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = self.filter_form
        # Динамический контекст: количество заявок по выбранным условиям.
        context["total_applications"] = self.applications_queryset.count()
        context["statistics"] = (
            Application.objects
            .values("status")
            .annotate(applications_count=Count("id"))
            .order_by("status")
        )
        return self.get_mixin_context(context)

    def paginate_queryset(self, queryset, page_size):
        """Мягко обработать некорректный номер страницы.

        ListView по умолчанию отвечает 404 на нечисловой параметр page,
        а страница списка должна открывать первую страницу, как раньше
        это делал Paginator.get_page().
        """
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page = paginator.get_page(
            self.request.GET.get(self.page_kwarg) or 1,
        )
        return (paginator, page, page.object_list, page.has_other_pages())


class ApplicationDetailView(DataMixin, DetailView):
    """Карточка заявки со связанными фестивалем и участником; иначе 404."""

    model = Application
    template_name = "applications/application_detail.html"
    context_object_name = "application"
    pk_url_kwarg = "application_id"

    def get_queryset(self):
        """Загрузить связанные фестиваль и участника одним запросом."""
        return Application.objects.select_related("festival", "participant")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Заявка № {self.object.pk}",
        )


class ApplicationCreateView(DataMixin, CreateView):
    """Подача заявки через ModelForm с проверкой правил проекта."""

    model = Application
    form_class = ApplicationForm
    template_name = "applications/application_form.html"
    context_object_name = "application"
    title_page = "Подать заявку"

    def get_initial(self):
        """Подставить фестиваль и участника из ссылок-переходов."""
        initial = super().get_initial()
        festival_id = self.request.GET.get("festival", "")
        if festival_id.isdigit():
            festival = Festival.objects.filter(
                pk=int(festival_id),
            ).first()
            if festival is not None:
                initial["festival"] = festival
        participant_id = self.request.GET.get("participant", "")
        if participant_id.isdigit():
            participant = Participant.objects.filter(
                pk=int(participant_id),
            ).first()
            if participant is not None:
                initial["participant"] = participant
        return initial

    def get_success_url(self):
        """После сохранения открыть карточку новой заявки."""
        return reverse("applications:detail", args=[self.object.pk])

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Заявка №{self.object.pk} успешно подана.",
        )
        return response


class ApplicationUpdateView(DataMixin, UpdateView):
    """Редактирование активной заявки тем же ModelForm с instance."""

    model = Application
    form_class = ApplicationForm
    template_name = "applications/application_form.html"
    context_object_name = "application"
    pk_url_kwarg = "application_id"
    title_page = "Редактирование заявки"

    def get_queryset(self):
        """Редактировать можно только активные заявки."""
        return Application.objects.active()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Редактировать заявку №{self.object.pk}",
        )

    def get_success_url(self):
        """После сохранения открыть карточку изменённой заявки."""
        return reverse("applications:detail", args=[self.object.pk])

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Заявка изменена.")
        return response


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


class StatisticsView(DataMixin, TemplateView):
    """Статистика: агрегирование и аннотирование."""

    template_name = "applications/statistics.html"
    title_page = "Статистика"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        min_value = self.request.GET.get("min", "2").strip()
        min_count = int(min_value) if min_value.isdigit() else 2
        load_sort = self.request.GET.get("load_sort", "taken").strip()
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

        context.update({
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
        })
        return self.get_mixin_context(context)
