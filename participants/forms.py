"""Форма регистрации участника (ПР11)."""

from django import forms
from django.utils import timezone

from utils import calculate_age
from validators import MIN_AGE, validate_phone

from .models import Participant


class ParticipantForm(forms.ModelForm):
    """Регистрация участника с проверкой email, телефона и возраста."""

    class Meta:
        model = Participant
        fields = ["name", "email", "phone", "birth_date"]
        labels = {
            "name": "Имя и фамилия",
            "email": "Электронная почта",
            "phone": "Телефон",
            "birth_date": "Дата рождения",
        }
        help_texts = {
            "phone": "Необязательно, например +7 916 123-45-67.",
            "birth_date": "Участнику должно быть не меньше 14 лет.",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "birth_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"},
            ),
        }

    def clean_name(self):
        """Убрать лишние пробелы и запретить пустое имя."""
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Имя не может быть пустым.")
        return name

    def clean_email(self):
        """Привести email к нижнему регистру."""
        return self.cleaned_data["email"].strip().lower()

    def clean_phone(self):
        """Проверить формат необязательного телефона."""
        phone = self.cleaned_data["phone"].strip()
        if phone and not validate_phone(phone):
            raise forms.ValidationError(
                "Телефон должен быть в формате +7XXXXXXXXXX или 8XXXXXXXXXX.",
            )
        return phone

    def clean_birth_date(self):
        """Проверить дату рождения и возраст участника."""
        birth_date = self.cleaned_data["birth_date"]
        today = timezone.localdate()
        if birth_date > today:
            raise forms.ValidationError(
                "Дата рождения не может быть в будущем.",
            )
        if calculate_age(birth_date, today) < MIN_AGE:
            raise forms.ValidationError(
                "Участнику должно быть не меньше 14 лет.",
            )
        return birth_date
