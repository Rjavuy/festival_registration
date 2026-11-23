"""Настройка администрирования фестивалей (ПР10)."""

from django.contrib import admin
from django.db.models import Count, F, Q
from django.utils.html import format_html

from applications.models import Application

from .models import Festival


class ApplicationInline(admin.TabularInline):
    """Заявки на фестиваль прямо в карточке фестиваля."""

    model = Application
    fields = ("participant", "status")
    autocomplete_fields = ("participant",)
    extra = 0
    can_delete = False
    show_change_link = True


@admin.register(Festival)
class FestivalAdmin(admin.ModelAdmin):
    """Список фестивалей: связанные данные, поиск и фильтры."""

    list_display = (
        "id",
        "name",
        "festival_date",
        "max_places",
        "is_large",
        "active_applications_count",
        "free_places",
        "site_link",
    )
    list_display_links = ("name",)
    search_fields = ("name",)
    list_filter = ("festival_date", "is_large")
    ordering = ("festival_date", "pk")
    list_per_page = 20
    date_hierarchy = "festival_date"
    readonly_fields = ("id", "is_large", "slug")
    inlines = (ApplicationInline,)
    view_on_site = True

    def get_queryset(self, request):
        """Добавить вычисляемые столбцы одним запросом."""
        queryset = super().get_queryset(request)
        return queryset.annotate(
            active_count=Count(
                "applications",
                filter=Q(
                    applications__status__in=Application.ACTIVE_STATUSES,
                ),
            ),
        ).annotate(
            free_places_value=F("max_places") - F("active_count"),
        )

    @admin.display(description="Активных заявок", ordering="active_count")
    def active_applications_count(self, obj):
        return obj.active_count

    @admin.display(description="Свободных мест", ordering="free_places_value")
    def free_places(self, obj):
        return obj.free_places_value

    @admin.display(description="Страница на сайте")
    def site_link(self, obj):
        return format_html(
            '<a href="{}" target="_blank">Открыть</a>',
            obj.get_absolute_url(),
        )
