"""Регистрация модели Festival в административной панели."""

from django.contrib import admin

from .models import Festival


@admin.register(Festival)
class FestivalAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "festival_date", "max_places")
    search_fields = ("name",)
