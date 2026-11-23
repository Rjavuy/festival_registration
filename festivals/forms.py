"""Формы фестивалей: создание, изображение и поиск (ПР11)."""

from django import forms

from applications.models import Application

from .models import Festival


class FestivalForm(forms.ModelForm):
    """Создание и редактирование фестиваля, включая изображение."""

    class Meta:
        model = Festival
        fields = ["name", "festival_date", "max_places", "image"]
        labels = {
            "name": "Название",
            "festival_date": "Дата проведения",
            "max_places": "Количество мест",
            "image": "Изображение",
        }
        help_texts = {
            "name": "Например: «Летний рок-фестиваль».",
            "festival_date": "Дата, на которую проводится фестиваль.",
            "max_places": "Сколько участников может принять фестиваль.",
            "image": "Необязательно: афиша или фотография фестиваля.",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "festival_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"},
            ),
            "max_places": forms.NumberInput(
                attrs={"class": "form-control", "min": 1},
            ),
            "image": forms.ClearableFileInput(
                attrs={"class": "form-control"},
            ),
        }

    def clean_name(self):
        """Убрать лишние пробелы и запретить пустое название."""
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Название не может быть пустым.")
        return name

    def clean_max_places(self):
        """Фестиваль должен вмещать хотя бы одного участника."""
        max_places = self.cleaned_data["max_places"]
        if max_places < 1:
            raise forms.ValidationError(
                "Количество мест должно быть не меньше одного.",
            )
        # Нельзя уменьшить вместимость ниже числа уже занятых мест.
        if self.instance.pk:
            taken = self.instance.applications.filter(
                status__in=Application.ACTIVE_STATUSES,
            ).count()
            if max_places < taken:
                raise forms.ValidationError(
                    f"Уже занято {taken} мест – уменьшить нельзя.",
                )
        return max_places


class AvailableFestivalsForm(forms.Form):
    """Поиск фестивалей со свободными местами на выбранную дату."""

    date = forms.DateField(
        label="Дата подачи заявки",
        required=True,
        widget=forms.DateInput(
            attrs={"class": "form-control", "type": "date"},
        ),
        error_messages={
            "required": "Укажите дату.",
            "invalid": "Укажите дату в формате ГГГГ-ММ-ДД.",
        },
    )
    places = forms.IntegerField(
        label="Нужно мест",
        required=False,
        min_value=1,
        initial=1,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": 1},
        ),
        error_messages={
            "min_value": "Количество мест должно быть не меньше одного.",
            "invalid": "Введите целое число мест.",
        },
    )
