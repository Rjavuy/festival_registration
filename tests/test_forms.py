"""Тесты форм Django: фильтрация, валидация и CRUD (ПР11)."""

from datetime import date, timedelta
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from applications.forms import ApplicationFilterForm, ApplicationForm
from applications.models import Application
from festivals.forms import AvailableFestivalsForm, FestivalForm
from festivals.models import Festival
from participants.forms import ParticipantForm
from participants.models import Participant

pytestmark = pytest.mark.django_db


def make_png() -> bytes:
    """Создать корректный PNG для проверки ImageField."""
    stream = BytesIO()
    Image.new("RGB", (1, 1), "white").save(stream, format="PNG")
    return stream.getvalue()


PNG_BYTES = make_png()


@pytest.fixture
def page_client(client, project_data):
    """Клиент с данными проекта; host разрешён в ALLOWED_HOSTS."""
    client.defaults["HTTP_HOST"] = "localhost"
    return client


# --- Форма фильтрации -------------------------------------------------


def test_filter_form_accepts_valid_values(project_data):
    """Форма принимает статус, фестиваль, участника и дату."""
    form = ApplicationFilterForm(
        {
            "q": "театр",
            "status": "active",
            "festival": "3",
            "participant": "1",
            "date_from": "2027-01-01",
            "sort": "new",
        },
    )
    assert form.is_valid(), form.errors
    assert form.cleaned_data["festival"] == Festival.objects.get(pk=3)
    assert form.cleaned_data["participant"] == Participant.objects.get(pk=1)
    assert form.cleaned_data["date_from"] == date(2027, 1, 1)


def test_filter_form_rejects_short_query():
    """Поиск по одному символу отклоняется."""
    form = ApplicationFilterForm({"q": "a"})
    assert not form.is_valid()
    assert "хотя бы два символа" in form.errors["q"][0]


def test_filter_form_invalid_date_message():
    """Неверная дата даёт понятное сообщение."""
    form = ApplicationFilterForm({"date_from": "xx"})
    assert not form.is_valid()
    assert "Дата указана неверно" in form.errors["date_from"][0]


def test_filter_view_shows_form_error(page_client):
    """Ошибка формы выводится на странице, остальные заявки видны."""
    response = page_client.get("/applications/", {"q": "a"})
    html = response.content.decode("utf-8")
    assert response.status_code == 200
    assert "Введите хотя бы два символа" in html
    assert "Найдено: 5." in html


# --- Форма участника --------------------------------------------------


def test_participant_form_creates_participant():
    """Корректные данные сохраняют участника."""
    form = ParticipantForm(
        {
            "name": "  Мария Иванова ",
            "email": "MARIA@EXAMPLE.COM",
            "phone": "+79161112233",
            "birth_date": "2001-04-12",
        },
    )
    assert form.is_valid(), form.errors
    participant = form.save()
    assert participant.name == "Мария Иванова"
    assert participant.email == "maria@example.com"


def test_participant_form_rejects_underage():
    """Участнику должно быть не меньше 14 лет."""
    underage = timezone.localdate() - timedelta(days=365 * 10)
    form = ParticipantForm(
        {
            "name": "Ребёнок",
            "email": "child@example.com",
            "phone": "",
            "birth_date": underage.isoformat(),
        },
    )
    assert not form.is_valid()
    assert "не меньше 14 лет" in form.errors["birth_date"][0]


def test_participant_form_rejects_bad_phone():
    """Телефон проверяется по формату из ПР1."""
    form = ParticipantForm(
        {
            "name": "Иван",
            "email": "ivan@example.com",
            "phone": "123",
            "birth_date": "2000-01-01",
        },
    )
    assert not form.is_valid()
    assert "Телефон" in form.errors["phone"][0]


def test_participant_register_view(page_client):
    """Регистрация через страницу перенаправляет к форме заявки."""
    response = page_client.post(
        reverse("participants:register"),
        {
            "name": "Новый Участник",
            "email": "new@example.com",
            "phone": "",
            "birth_date": "2000-02-02",
        },
    )
    assert response.status_code == 302
    participant = Participant.objects.get(email="new@example.com")
    assert response["Location"].endswith(
        f"{reverse('applications:create')}?participant={participant.pk}",
    )


# --- Форма фестиваля и изображение ------------------------------------


def test_festival_form_rejects_zero_places():
    """Фестиваль должен вмещать хотя бы одного участника."""
    form = FestivalForm(
        {
            "name": "Новый фестиваль",
            "festival_date": "2027-09-01",
            "max_places": 0,
        },
    )
    assert not form.is_valid()
    assert "не меньше одного" in form.errors["max_places"][0]


def test_festival_form_keeps_places_above_taken(project_data):
    """Нельзя уменьшить число мест ниже занятых заявками."""
    festival = Festival.objects.get(pk=1)
    form = FestivalForm(
        {
            "name": festival.name,
            "festival_date": festival.festival_date.isoformat(),
            "max_places": 1,
        },
        instance=festival,
    )
    assert not form.is_valid()
    assert "Уже занято 2 мест" in form.errors["max_places"][0]


def test_festival_create_with_image(page_client, settings, tmp_path):
    """Изображение сохраняется в MEDIA_ROOT и выводится на странице."""
    settings.MEDIA_ROOT = tmp_path
    image = SimpleUploadedFile(
        "afisha.png",
        PNG_BYTES,
        content_type="image/png",
    )
    response = page_client.post(
        reverse("festivals:create"),
        {
            "name": "Фестиваль с афишей",
            "festival_date": "2027-09-01",
            "max_places": 30,
            "image": image,
        },
    )
    assert response.status_code == 302
    festival = Festival.objects.get(name="Фестиваль с афишей")
    assert festival.image.name.startswith("festivals/")
    assert (tmp_path / festival.image.name).exists()
    html = page_client.get(festival.get_absolute_url()).content.decode()
    assert festival.image.url in html


def test_festival_create_without_image(page_client):
    """Изображение необязательно."""
    response = page_client.post(
        reverse("festivals:create"),
        {
            "name": "Фестиваль без афиши",
            "festival_date": "2027-10-01",
            "max_places": 20,
        },
    )
    assert response.status_code == 302
    festival = Festival.objects.get(name="Фестиваль без афиши")
    assert not festival.image
    assert "Изображение не загружено" not in page_client.get(
        festival.get_absolute_url(),
    ).content.decode()


def test_festival_update(page_client):
    """Редактирование фестиваля сохраняет изменения."""
    festival = Festival.objects.get(pk=2)
    response = page_client.post(
        reverse("festivals:update", args=[festival.slug]),
        {
            "name": festival.name,
            "festival_date": festival.festival_date.isoformat(),
            "max_places": 80,
        },
    )
    assert response.status_code == 302
    festival.refresh_from_db()
    assert festival.max_places == 80


# --- ModelForm заявки -------------------------------------------------


def test_application_form_creates_active_application(project_data):
    """Новая заявка получает статус «Отправлена»."""
    form = ApplicationForm({"festival": 2, "participant": 1})
    assert form.is_valid(), form.errors
    application = form.save()
    assert application.status == Application.Status.SUBMITTED
    assert application.is_active


def test_application_form_rejects_closed_festival(project_data):
    """Нельзя подать заявку на прошедший фестиваль."""
    form = ApplicationForm({"festival": 4, "participant": 1})
    assert not form.is_valid()
    assert "уже закрыта" in form.errors["festival"][0]


def test_application_form_rejects_full_festival(project_data):
    """Нельзя подать заявку, если свободных мест нет."""
    form = ApplicationForm({"festival": 3, "participant": 2})
    assert not form.is_valid()
    assert "нет свободных мест" in form.errors["festival"][0]


def test_application_form_rejects_duplicate(project_data):
    """У участника не может быть двух активных заявок на фестиваль."""
    form = ApplicationForm({"festival": 1, "participant": 1})
    assert not form.is_valid()
    assert "уже есть активная заявка" in form.errors["participant"][0]


def test_application_form_rejects_underage_participant(project_data):
    """Возраст участника проверяется и в форме заявки."""
    participant = Participant.objects.create(
        name="Юный участник",
        email="young@example.com",
        phone="",
        birth_date=timezone.localdate() - timedelta(days=365 * 10),
    )
    form = ApplicationForm({"festival": 2, "participant": participant.pk})
    assert not form.is_valid()
    assert "не меньше 14 лет" in form.errors["participant"][0]


def test_application_form_edit_excludes_self(project_data):
    """При редактировании собственная заявка не считается дублем."""
    application = Application.objects.get(pk=1)
    form = ApplicationForm(
        {
            "festival": application.festival_id,
            "participant": application.participant_id,
        },
        instance=application,
    )
    assert form.is_valid(), form.errors


# --- Представления создания, редактирования и отмены ------------------


def test_application_create_get(page_client):
    """Форма создания открывается и содержит CSRF-токен."""
    response = page_client.get(reverse("applications:create"))
    html = response.content.decode("utf-8")
    assert response.status_code == 200
    assert "csrfmiddlewaretoken" in html
    assert "Подать заявку" in html


def test_application_create_post(page_client):
    """Корректная форма создаёт заявку и перенаправляет на её карточку."""
    before = Application.objects.count()
    response = page_client.post(
        reverse("applications:create"),
        {"festival": 2, "participant": 1},
    )
    assert response.status_code == 302
    assert Application.objects.count() == before + 1
    application = Application.objects.latest("pk")
    assert response["Location"] == reverse(
        "applications:detail",
        args=[application.pk],
    )


def test_application_create_post_invalid(page_client):
    """Некорректная форма возвращается с ошибкой и не создаёт запись."""
    before = Application.objects.count()
    response = page_client.post(
        reverse("applications:create"),
        {"festival": 1, "participant": 1},
    )
    html = response.content.decode("utf-8")
    assert response.status_code == 200
    assert "уже есть активная заявка" in html
    assert Application.objects.count() == before


def test_application_update_post(page_client):
    """Редактирование меняет участника активной заявки."""
    response = page_client.post(
        reverse("applications:update", args=[1]),
        {"festival": 1, "participant": 3},
    )
    assert response.status_code == 302
    assert Application.objects.get(pk=1).participant_id == 3


def test_application_cancel_post(page_client):
    """POST-запрос отменяет заявку, не удаляя запись."""
    response = page_client.post(reverse("applications:cancel", args=[1]))
    assert response.status_code == 302
    application = Application.objects.get(pk=1)
    assert application.status == Application.Status.CANCELLED
    assert not application.is_active


def test_application_cancel_get_is_forbidden(page_client):
    """Отмена через GET-запрос запрещена."""
    assert page_client.get(
        reverse("applications:cancel", args=[1]),
    ).status_code == 405


def test_application_cancel_twice_is_404(page_client):
    """Повторная отмена уже отменённой заявки даёт 404."""
    page_client.post(reverse("applications:cancel", args=[1]))
    response = page_client.post(reverse("applications:cancel", args=[1]))
    assert response.status_code == 404


def test_post_without_csrf_is_rejected(project_data):
    """POST без CSRF-токена отклоняется."""
    csrf_client = Client(enforce_csrf_checks=True)
    csrf_client.defaults["HTTP_HOST"] = "localhost"
    response = csrf_client.post(
        reverse("applications:create"),
        {"festival": 2, "participant": 1},
    )
    assert response.status_code == 403


def test_post_with_csrf_token_succeeds(project_data):
    """С CSRF-токеном форма сохраняет заявку."""
    csrf_client = Client(enforce_csrf_checks=True)
    csrf_client.defaults["HTTP_HOST"] = "localhost"
    url = reverse("applications:create")
    csrf_client.get(url)
    token = csrf_client.cookies["csrftoken"].value
    response = csrf_client.post(
        url,
        {
            "festival": 2,
            "participant": 1,
            "csrfmiddlewaretoken": token,
        },
    )
    assert response.status_code == 302


# --- Форма поиска свободных фестивалей --------------------------------


def test_available_form_requires_date():
    """Без даты форма поиска невалидна."""
    form = AvailableFestivalsForm({"places": 2})
    assert not form.is_valid()
    assert "Укажите дату" in form.errors["date"][0]


def test_available_form_rejects_zero_places():
    """Количество мест должно быть положительным."""
    form = AvailableFestivalsForm({"date": "2027-01-01", "places": 0})
    assert not form.is_valid()
    assert "не меньше одного" in form.errors["places"][0]
