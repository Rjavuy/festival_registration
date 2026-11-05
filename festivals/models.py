"""Модель фестиваля (ПР9): таблица festivals_festival."""

from datetime import date

from django.db import models


class Festival(models.Model):
    """Фестиваль: название, дата проведения и количество мест."""

    # Название фестиваля – строка ограниченной длины, обязательное поле.
    name = models.CharField(
        max_length=200,
        verbose_name="Название",
    )

    # Дата хранится как дата (DateField), а не строка:
    # сравнения и сортировка выполняются по датам.
    festival_date = models.DateField(
        verbose_name="Дата проведения",
    )

    # Количество мест – неотрицательное целое число.
    max_places = models.PositiveIntegerField(
        verbose_name="Количество мест",
    )

    class Meta:
        # Сортировка по умолчанию: по дате, затем по идентификатору.
        ordering = ["festival_date", "pk"]
        verbose_name = "Фестиваль"
        verbose_name_plural = "Фестивали"

    def __str__(self) -> str:
        return f"{self.name} ({self.festival_date:%d.%m.%Y})"

    def is_registration_open(self, on_date: date) -> bool:
        """Принимаются ли заявки на дату (фестиваль ещё не прошёл)."""
        return on_date <= self.festival_date
