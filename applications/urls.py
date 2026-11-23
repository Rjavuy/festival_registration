from django.urls import path

from . import views

app_name = "applications"

urlpatterns = [
    path("", views.applications, name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("create/", views.application_create, name="create"),
    path(
        "<int:application_id>/edit/",
        views.application_update,
        name="update",
    ),
    path(
        "<int:application_id>/cancel/",
        views.application_cancel,
        name="cancel",
    ),
    path(
        "<int:application_id>/",
        views.application_detail,
        name="detail",
    ),
]
