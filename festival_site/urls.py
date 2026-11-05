"""Корневая маршрутизация проекта."""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("homepage.urls")),
    path("festivals/", include("festivals.urls")),
    path("applications/", include("applications.urls")),
]

if settings.DEBUG_TOOLBAR:
    urlpatterns.append(path("__debug__/", include("debug_toolbar.urls")))

handler404 = "homepage.views.page_not_found"
