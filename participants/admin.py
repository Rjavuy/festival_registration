"""Регистрация модели Participant в административной панели."""

from django.contrib import admin

from .models import Participant


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "email", "phone", "birth_date")
    search_fields = ("name", "email")
