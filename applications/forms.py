"""Формы заявок: фильтрация, создание и редактирование (ПР11)."""

from django import forms
from django.utils import timezone

from festivals.models import Festival
from participants.models import Participant
from utils import calculate_age
from validators import MIN_AGE

from .models import Application

# Разрешённые значения параметра sort -> поля для order_by().
SORT_FIELDS = {
    "id": ("id",),
    "date": ("festival__festival_date", "id"),
    "festival": ("festival__name", "id"),
    "participant": ("participant__name", "id"),
    "status": ("status", "id"),
    "new": ("-id",),
}
DEFAULT_SORT = "id"
SORT_CHOICES = [
    ("id", "по номеру"),
    ("new", "сначала новые"),
    ("date", "дате фестиваля"),
    ("festival", "фестивалю"),
    ("participant", "участнику"),
    ("status", "статусу"),
]

# Варианты фильтра по статусу: пустое значение и «только активные»,
# затем конкретные статусы модели.
STATUS_CHOICES = [
    ("", "Все статусы"),
    ("active", "Активные"),
] + [(value, value) for value in Application.Status.values]


class ApplicationFilterForm(forms.Form):
    """Фильтр списка заявок; данные приходят из GET-параметров."""

    q = forms.CharField(
        label="Поиск",
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "type": "search",
                "placeholder": "Участник, email или фестиваль",
            },
        ),
    )
    festival = forms.ModelChoiceField(
        label="Фестиваль",
        queryset=Festival.objects.order_by("name"),
        required=False,
        empty_label="Все фестивали",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    participant = forms.ModelChoiceField(
        label="Участник",
        queryset=Participant.objects.order_by("name"),
        required=False,
        empty_label="Все участники",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    status = forms.ChoiceField(
        label="Статус",
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    date_from = forms.DateField(
        label="Фестиваль не раньше",
        required=False,
        widget=forms.DateInput(
            attrs={"class": "form-control", "type": "date"},
        ),
        error_messages={
            "invalid": "Дата указана неверно – фильтр по дате не применён.",
        },
    )
    sort = forms.ChoiceField(
        label="Сортировать по",
        choices=SORT_CHOICES,
        required=False,
        initial=DEFAULT_SORT,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def clean_q(self):
        """Не искать по одному символу: слишком широкий результат."""
        query = self.cleaned_data["q"].strip()
        if query and len(query) < 2:
            raise forms.ValidationError(
                "Введите хотя бы два символа для поиска.",
            )
        return query


class ApplicationForm(forms.ModelForm):
    """Создание и редактирование заявки с проверкой правил проекта."""

    class Meta:
        model = Application
        fields = ["festival", "participant"]
        labels = {
            "festival": "Фестиваль",
            "participant": "Участник",
        }
        help_texts = {
            "festival": "Выберите фестиваль, на который подаётся заявка.",
            "participant": "Выберите зарегистрированного участника.",
        }
        widgets = {
            "festival": forms.Select(attrs={"class": "form-select"}),
            "participant": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        """Упорядочить списки выбора по названию."""
        super().__init__(*args, **kwargs)
        self.fields["festival"].queryset = Festival.objects.order_by("name")
        self.fields["participant"].queryset = (
            Participant.objects.order_by("name")
        )

    def clean(self):
        """Проверить возраст, дедлайн, места и повторную заявку."""
        cleaned_data = super().clean()
        festival = cleaned_data.get("festival")
        participant = cleaned_data.get("participant")
        if festival is None or participant is None:
            return cleaned_data

        today = timezone.localdate()

        # Правило проекта: участнику не меньше 14 лет.
        age = calculate_age(participant.birth_date, today)
        if age < MIN_AGE:
            self.add_error(
                "participant",
                "Участнику должно быть не меньше 14 лет.",
            )

        # Нельзя подать заявку после даты проведения фестиваля.
        if today > festival.festival_date:
            self.add_error(
                "festival",
                "Регистрация на этот фестиваль уже закрыта.",
            )

        # Активные заявки фестиваля занимают места; при редактировании
        # собственная заявка не должна учитываться дважды.
        active = Application.objects.active().filter(festival=festival)
        if self.instance.pk:
            active = active.exclude(pk=self.instance.pk)

        if active.count() >= festival.max_places:
            self.add_error(
                "festival",
                "На фестивале нет свободных мест.",
            )
        if active.filter(participant=participant).exists():
            self.add_error(
                "participant",
                "У участника уже есть активная заявка на этот фестиваль.",
            )
        return cleaned_data
