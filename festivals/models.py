"""Модель фестиваля (ПР9, ПР10): таблица festivals_festival."""

from datetime import date

from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode


def transliterate(text: str) -> str:
    """Перевести русский текст в латиницу и привести его к формату URL."""
    return slugify(unidecode(text))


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
        help_text="Сколько участников может принять фестиваль.",
    )

    # Изображение (ПР11): файл хранится в MEDIA_ROOT/festivals/,
    # в базе данных остаётся путь к нему.
    image = models.ImageField(
        upload_to="festivals/",
        blank=True,
        null=True,
        verbose_name="Изображение",
        help_text="Необязательно: афиша или фотография фестиваля.",
    )

    # Вычисляемое поле базы данных (ПР10): признак крупного фестиваля.
    # Значение формирует СУБД и пересчитывает при изменении max_places.
    is_large = models.GeneratedField(
        expression=models.Case(
            models.When(max_places__gte=100, then=models.Value(True)),
            default=models.Value(False),
            output_field=models.BooleanField(),
        ),
        output_field=models.BooleanField(),
        db_persist=True,
        verbose_name="Крупный фестиваль",
    )

    # Англоязычный идентификатор для адреса страницы (ПР10).
    slug = models.SlugField(
        max_length=180,
        unique=True,
        editable=False,
        verbose_name="URL-идентификатор",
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

    def save(self, *args, **kwargs):
        """Сформировать slug при первом сохранении объекта."""
        if not self.slug:
            base_slug = transliterate(self.name) or "festival"
            if self.pk:
                self.slug = f"{base_slug}-{self.pk}"
            else:
                # Новому объекту нужен первичный ключ для уникального slug.
                super().save(*args, **kwargs)
                self.slug = f"{base_slug}-{self.pk}"
                super().save(update_fields=["slug"])
                return
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        """Вернуть адрес подробной страницы фестиваля."""
        return reverse("festivals:detail", kwargs={"slug": self.slug})
