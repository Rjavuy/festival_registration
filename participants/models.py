"""Модель участника фестиваля (ПР9): таблица participants_participant."""

from django.db import models


class Participant(models.Model):
    """Участник фестиваля – пользователь предметной области.

    Это не модель аутентификации Django: вход и регистрация
    пользователей будут реализованы позже.
    """

    name = models.CharField(
        max_length=200,
        verbose_name="Имя",
    )

    # EmailField проверяет формат адреса; unique=True запрещает
    # регистрировать двух участников с одной почтой.
    email = models.EmailField(
        unique=True,
        verbose_name="Электронная почта",
    )

    # Телефон необязателен: blank=True разрешает пустое значение
    # в формах, default="" – пустая строка вместо NULL в базе.
    phone = models.CharField(
        max_length=20,
        blank=True,
        default="",
        verbose_name="Телефон",
        help_text="Необязательно, например +7 916 123-45-67.",
    )

    birth_date = models.DateField(
        verbose_name="Дата рождения",
    )

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = "Участник"
        verbose_name_plural = "Участники"

    def __str__(self) -> str:
        return self.name
