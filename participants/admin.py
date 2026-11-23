"""Настройка администрирования участников (ПР10)."""

from django.contrib import admin
from django.db.models import Count, Q

from applications.models import Application

from .models import Participant


class ApplicationInline(admin.TabularInline):
    """Заявки участника прямо в карточке участника."""

    model = Application
    fields = ("festival", "status")
    autocomplete_fields = ("festival",)
    extra = 0
    can_delete = False
    show_change_link = True


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    """Список участников: поиск, фильтры и число активных заявок."""

    list_display = (
        "id",
        "name",
        "email",
        "phone",
        "birth_date",
        "active_applications_count",
    )
    list_display_links = ("name",)
    search_fields = ("name", "email")
    list_filter = ("birth_date",)
    ordering = ("name", "pk")
    list_per_page = 20
    date_hierarchy = "birth_date"
    readonly_fields = ("id",)
    inlines = (ApplicationInline,)

    def get_queryset(self, request):
        """Посчитать активные заявки участника одним запросом."""
        queryset = super().get_queryset(request)
        return queryset.annotate(
            active_count=Count(
                "applications",
                filter=Q(
                    applications__status__in=Application.ACTIVE_STATUSES,
                ),
            ),
        )

    @admin.display(description="Активных заявок", ordering="active_count")
    def active_applications_count(self, obj):
        return obj.active_count
