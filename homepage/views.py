"""Главная страница (TemplateView, ПР13) и обработчик ошибки 404."""

from datetime import date

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

from applications.models import Application
from festivals.models import Festival
from festival_site.utils import DataMixin

# Сколько ближайших фестивалей показывать на главной.
UPCOMING_LIMIT = 3


class HomePageView(DataMixin, TemplateView):
    """Главная страница: ближайшие фестивали (срез QuerySet = LIMIT)."""

    template_name = "homepage/index.html"
    title_page = "Главная"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        upcoming = (
            Festival.objects
            .filter(festival_date__gte=date.today())
            .order_by("festival_date")[:UPCOMING_LIMIT]
        )
        return self.get_mixin_context(
            context,
            upcoming=upcoming,
            # Метод менеджера: только активные заявки (ПР10).
            applications_in_work=Application.objects.active().count(),
        )


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Собственная страница ошибки 404."""
    return render(request, "homepage/404.html", status=404)
