"""Тесты классовых представлений и примеси DataMixin (ПР13)."""

import pytest
from django.urls import reverse
from django.views.generic import (
    CreateView,
    DetailView,
    FormView,
    ListView,
    TemplateView,
    UpdateView,
)

from applications.views import (
    ApplicationCreateView,
    ApplicationDetailView,
    ApplicationListView,
    ApplicationUpdateView,
    StatisticsView,
)
from festival_site.utils import DataMixin
from festivals.models import Festival
from festivals.views import (
    AvailableFestivalsView,
    FestivalCreateView,
    FestivalDetailView,
    FestivalListView,
    FestivalUpdateView,
)
from homepage.views import HomePageView
from participants.models import Participant
from participants.views import ParticipantCreateView

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(client, project_data):
    """Клиент Django с данными проекта."""
    client.defaults["HTTP_HOST"] = "localhost"
    return client


@pytest.mark.parametrize(
    ("view", "base"),
    [
        (HomePageView, TemplateView),
        (FestivalListView, ListView),
        (FestivalDetailView, DetailView),
        (FestivalCreateView, CreateView),
        (FestivalUpdateView, UpdateView),
        (AvailableFestivalsView, FormView),
        (ApplicationListView, ListView),
        (ApplicationDetailView, DetailView),
        (ApplicationCreateView, CreateView),
        (ApplicationUpdateView, UpdateView),
        (StatisticsView, TemplateView),
        (ParticipantCreateView, CreateView),
    ],
)
def test_views_are_class_based(view, base):
    """Представления наследуют нужный класс Django и примесь DataMixin."""
    assert issubclass(view, base)
    assert issubclass(view, DataMixin)


def title(response):
    """Извлечь содержимое тега title из ответа."""
    html = response.content.decode("utf-8")
    start = html.index("<title>") + len("<title>")
    end = html.index("</title>", start)
    return html[start:end].strip()


def test_mixin_titles(client):
    """Заголовки страниц формируются примесью DataMixin."""
    assert title(client.get(reverse("homepage:index"))) == (
        "Главная – Фестивали"
    )
    assert title(client.get(reverse("festivals:list"))) == (
        "Список фестивалей – Фестивали"
    )
    assert title(client.get(reverse("applications:list"))) == (
        "Заявки – Фестивали"
    )
    assert title(client.get(reverse("applications:statistics"))) == (
        "Статистика – Фестивали"
    )
    assert title(client.get(reverse("applications:detail", args=[1]))) == (
        "Заявка № 1 – Фестивали"
    )
    assert title(client.get(reverse("applications:create"))) == (
        "Подать заявку – Фестивали"
    )
    assert title(client.get(reverse("applications:update", args=[1]))) == (
        "Редактировать заявку №1 – Фестивали"
    )
    assert title(client.get(reverse("participants:register"))) == (
        "Регистрация участника – Фестивали"
    )


def test_dynamic_festival_titles(client):
    """DetailView и UpdateView формируют заголовок с данными объекта."""
    festival = Festival.objects.get(pk=1)
    assert title(client.get(festival.get_absolute_url())) == (
        f"Фестиваль: {festival.name} – Фестивали"
    )
    assert title(
        client.get(reverse("festivals:update", args=[festival.slug])),
    ) == f"Редактировать «{festival.name}» – Фестивали"


def test_list_pagination_from_mixin(client):
    """ListView разбивает список на страницы по настройке примеси."""
    response = client.get(reverse("applications:list"), {"sort": "new"})
    assert response.status_code == 200
    assert response.context["paginator"].per_page == DataMixin.paginate_by
    assert len(response.context["applications"]) == DataMixin.paginate_by
    assert "page=2" in response.content.decode("utf-8")

    second = client.get(
        reverse("applications:list"),
        {"sort": "new", "page": 2},
    )
    assert len(second.context["applications"]) == 2
    assert "sort=new" in second.content.decode("utf-8")


def test_invalid_page_opens_first_page(client):
    """Нечисловой номер страницы не приводит к ошибке 404."""
    response = client.get(reverse("applications:list"), {"page": "zzz"})
    assert response.status_code == 200
    assert response.context["page_obj"].number == 1


def test_list_dynamic_context(client):
    """get_context_data() передаёт количество заявок по условиям."""
    response = client.get(reverse("applications:list"), {"status": "active"})
    assert response.context["total_applications"] == 4

    response = client.get(
        reverse("applications:list"),
        {"festival": 3, "participant": 1},
    )
    assert response.context["total_applications"] == 1


def test_create_view_initial_from_query(client):
    """CreateView заполняет форму значениями из GET-параметров."""
    response = client.get(
        reverse("applications:create"),
        {"festival": 2, "participant": 1},
    )
    form = response.context["form"]
    assert form.initial["festival"] == Festival.objects.get(pk=2)
    assert form.initial["participant"] == Participant.objects.get(pk=1)


def test_update_view_queryset_only_active(client):
    """UpdateView открывает только активные заявки."""
    active_url = reverse("applications:update", args=[1])
    assert client.get(active_url).status_code == 200
    # Заявка №5 в данных проекта отменена.
    cancelled_url = reverse("applications:update", args=[5])
    assert client.get(cancelled_url).status_code == 404
