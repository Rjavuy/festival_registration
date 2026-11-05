"""Регистрация модели Application в административной панели."""

from django.contrib import admin

from .models import Application


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("id", "festival", "participant", "status")
    list_filter = ("status", "festival")
    list_select_related = ("festival", "participant")
