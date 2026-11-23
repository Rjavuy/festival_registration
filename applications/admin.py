"""Настройка администрирования заявок (ПР10)."""

from django.contrib import admin, messages

from .models import Application


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    """Список заявок: связанные поля, фильтры и массовые действия."""

    list_display = (
        "id",
        "festival",
        "participant",
        "festival_date",
        "status",
        "is_active",
    )
    list_display_links = ("id",)
    list_editable = ("status",)
    search_fields = (
        "festival__name",
        "participant__name",
        "participant__email",
    )
    list_filter = ("status", "festival", "festival__festival_date")
    ordering = ("-festival__festival_date", "id")
    list_per_page = 20
    date_hierarchy = "festival__festival_date"
    autocomplete_fields = ("festival", "participant")
    readonly_fields = ("id",)
    list_select_related = ("festival", "participant")
    actions = (
        "approve_applications",
        "cancel_applications",
        "restore_applications",
    )

    @admin.display(
        description="Дата фестиваля",
        ordering="festival__festival_date",
    )
    def festival_date(self, obj):
        return obj.festival.festival_date

    @admin.display(description="Активна", boolean=True)
    def is_active(self, obj):
        return obj.is_active

    @admin.action(description="Одобрить выбранные заявки")
    def approve_applications(self, request, queryset):
        count = 0
        for application in queryset:
            application.approve()
            count += 1
        self.message_user(
            request,
            f"Одобрено заявок: {count}.",
            messages.SUCCESS,
        )

    @admin.action(description="Отменить выбранные заявки")
    def cancel_applications(self, request, queryset):
        count = 0
        for application in queryset:
            application.cancel()
            count += 1
        self.message_user(
            request,
            f"Отменено заявок: {count}.",
            messages.SUCCESS,
        )

    @admin.action(description="Вернуть выбранные заявки в работу")
    def restore_applications(self, request, queryset):
        updated = queryset.update(status=Application.Status.SUBMITTED)
        self.message_user(
            request,
            f"Возвращено заявок: {updated}.",
            messages.SUCCESS,
        )
