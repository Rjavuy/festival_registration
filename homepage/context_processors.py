"""Контекстный процессор с общими данными шаблонов (ПР10)."""

from applications.models import Application
from festivals.models import Festival

SITE_NAME = "Регистрация участников фестиваля"

# Для страниц административной панели счётчики не нужны:
# не выполняем лишние запросы к базе.
SKIP_PREFIXES = ("/admin/", "/__debug__/")


def site_context(request):
    """Передать название сайта и количество записей во все шаблоны."""
    context = {"site_name": SITE_NAME}
    if request.path.startswith(SKIP_PREFIXES):
        return context
    context.update(
        festivals_count=Festival.objects.count(),
        applications_count=Application.objects.count(),
    )
    return context
