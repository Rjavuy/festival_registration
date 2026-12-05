from django.urls import path

from . import views

app_name = "applications"

urlpatterns = [
    path("", views.ApplicationListView.as_view(), name="list"),
    path("statistics/", views.StatisticsView.as_view(), name="statistics"),
    path("create/", views.ApplicationCreateView.as_view(), name="create"),
    path(
        "<int:application_id>/edit/",
        views.ApplicationUpdateView.as_view(),
        name="update",
    ),
    path(
        "<int:application_id>/cancel/",
        views.application_cancel,
        name="cancel",
    ),
    path(
        "<int:application_id>/",
        views.ApplicationDetailView.as_view(),
        name="detail",
    ),
]
