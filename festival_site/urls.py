"""Корневая маршрутизация проекта."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("homepage.urls")),
    path("festivals/", include("festivals.urls")),
    path("applications/", include("applications.urls")),
    path("participants/", include("participants.urls")),
]

if settings.DEBUG_TOOLBAR:
    urlpatterns.append(path("__debug__/", include("debug_toolbar.urls")))

# В режиме разработки Django раздаёт загруженные изображения (ПР11).
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )

handler404 = "homepage.views.page_not_found"
