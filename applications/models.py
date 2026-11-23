"""Модель заявки на участие (ПР9): таблица applications_application."""

from django.db import models

from festivals.models import Festival
from participants.models import Participant


class ApplicationQuerySet(models.QuerySet):
    """Повторно используемые условия выборки заявок (ПР10)."""

    def active(self):
        """Только активные заявки, занимающие место на фестивале."""
        return self.filter(status__in=Application.ACTIVE_STATUSES)

    def cancelled(self):
        """Только отменённые заявки."""
        return self.filter(status=Application.Status.CANCELLED)

    def for_date(self, on_date):
        """Заявки на фестивали, которые проводятся в указанную дату."""
        return self.filter(festival__festival_date=on_date)

    def for_festival(self, festival):
        """Заявки выбранного фестиваля."""
        return self.filter(festival=festival)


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
        help_text=(
            "Отменённые и отклонённые заявки не занимают места "
            "на фестивале."
        ),
    )

    # Менеджер с методами active(), cancelled(), for_date(), for_festival().
    objects = ApplicationQuerySet.as_manager()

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

    def approve(self) -> None:
        """Одобрить заявку и сохранить только поле status."""
        self.status = self.Status.APPROVED
        self.save(update_fields=["status"])

    def reject(self) -> None:
        """Отклонить заявку и сохранить только поле status."""
        self.status = self.Status.REJECTED
        self.save(update_fields=["status"])

    def cancel(self) -> None:
        """Отменить заявку и сохранить только поле status."""
        self.status = self.Status.CANCELLED
        self.save(update_fields=["status"])
