"""Страницы фестивалей на классовых представлениях (ПР13)."""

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
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView,
    DetailView,
    FormView,
    ListView,
    UpdateView,
)

from applications.models import Application
from festival_site.utils import DataMixin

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


class FestivalListView(DataMixin, ListView):
    """Список фестивалей с поиском по названию."""

    model = Festival
    template_name = "festivals/festival_list.html"
    context_object_name = "items"
    # Пагинация нужна списку заявок; фестивали показываем все.
    paginate_by = None
    title_page = "Список фестивалей"

    def get_queryset(self):
        """Фестивали с занятыми местами и необязательным поиском."""
        self.query = self.request.GET.get("q", "").strip()
        items = festivals_with_places(date.today()).order_by("festival_date")
        if self.query:
            # Поиск по строковому полю без учёта регистра.
            items = items.filter(name__icontains=self.query)
        return items

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(context, query=self.query)


class FestivalDetailView(DataMixin, DetailView):
    """Карточка фестиваля и заявки на него; если не найден – 404."""

    model = Festival
    template_name = "festivals/festival_detail.html"
    context_object_name = "festival"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        """Фестиваль с вычисляемыми местами для текущей даты."""
        return festivals_with_places(date.today())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = date.today()
        festival = self.object
        # Обратная связь: заявки фестиваля с участниками одним запросом.
        festival_applications = (
            festival.applications
            .select_related("participant")
            .order_by("participant__name")
        )
        return self.get_mixin_context(
            context,
            can_apply=(
                festival.is_registration_open(today) and festival.free > 0
            ),
            festival_applications=festival_applications,
            title=f"Фестиваль: {festival.name}",
        )


class AvailableFestivalsView(DataMixin, FormView):
    """Фестивали, куда на выбранную дату можно подать заявку."""

    form_class = AvailableFestivalsForm
    template_name = "festivals/available.html"
    title_page = "Найти фестиваль со свободными местами"
    success_url = reverse_lazy("festivals:available")

    def get_form_kwargs(self):
        """Связать форму с GET-параметрами страницы поиска."""
        kwargs = super().get_form_kwargs()
        if self.request.method == "GET":
            kwargs["data"] = self.request.GET or None
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]
        results = Festival.objects.none()
        # Форма проверяет дату и число мест (ПР11); при первом открытии
        # страницы она пустая и результаты не показываются.
        searched = form.is_bound and form.is_valid()
        if searched:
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
        return self.get_mixin_context(
            context,
            results=results,
            searched=searched,
        )


class FestivalCreateView(DataMixin, CreateView):
    """Добавление фестиваля через ModelForm, в том числе с изображением."""

    model = Festival
    form_class = FestivalForm
    template_name = "festivals/festival_form.html"
    context_object_name = "festival"
    title_page = "Добавить фестиваль"

    def get_initial(self):
        """Подставить сегодняшнюю дату при создании фестиваля."""
        initial = super().get_initial()
        initial["festival_date"] = timezone.localdate()
        return initial

    def get_success_url(self):
        """После сохранения открыть карточку созданного фестиваля."""
        return self.object.get_absolute_url()

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Фестиваль добавлен.")
        return response


class FestivalUpdateView(DataMixin, UpdateView):
    """Редактирование фестиваля; форма получает существующий объект."""

    model = Festival
    form_class = FestivalForm
    template_name = "festivals/festival_form.html"
    context_object_name = "festival"
    slug_field = "slug"
    slug_url_kwarg = "slug"
    title_page = "Редактирование фестиваля"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Редактировать «{self.object.name}»",
        )

    def get_success_url(self):
        """После сохранения открыть карточку изменённого фестиваля."""
        return self.object.get_absolute_url()

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Фестиваль изменён.")
        return response
