"""Модель заявки на участие (ПР9): таблица applications_application."""

from django.db import models

from festivals.models import Festival
from participants.models import Participant


class Application(models.Model):
    """Заявка участника на фестиваль."""

    class Status(models.TextChoices):
        # Значения совпадают с данными ПР2–ПР7.
        SUBMITTED = "Отправлена", "Отправлена"
        APPROVED = "Одобрена", "Одобрена"
        REJECTED = "Отклонена", "Отклонена"
        CANCELLED = "Отменена", "Отменена"

    # Активные заявки занимают место на фестивале.
    ACTIVE_STATUSES = (Status.SUBMITTED, Status.APPROVED)

    # Многие к одному: у фестиваля много заявок, у заявки один фестиваль.
    # PROTECT запрещает удалить фестиваль, на который есть заявки, –
    # история заявок не теряется.
    # related_name="applications": festival.applications.all().
    festival = models.ForeignKey(
        Festival,
        on_delete=models.PROTECT,
        related_name="applications",
        verbose_name="Фестиваль",
    )

    participant = models.ForeignKey(
        Participant,
        on_delete=models.PROTECT,
        related_name="applications",
        verbose_name="Участник",
    )

    # choices ограничивает допустимые значения,
    # default – статус новой заявки.
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
        verbose_name="Статус",
    )

    class Meta:
        ordering = ["pk"]
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"

    def __str__(self) -> str:
        return f"№{self.pk}: {self.participant} – {self.festival.name}"

    @property
    def is_active(self) -> bool:
        """Занимает ли заявка место на фестивале."""
        return self.status in self.ACTIVE_STATUSES

    def cancel(self) -> None:
        """Отменить заявку и сохранить только поле status."""
        self.status = self.Status.CANCELLED
        self.save(update_fields=["status"])
