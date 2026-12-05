from django.urls import path

from . import views

app_name = "festivals"

urlpatterns = [
    path("", views.FestivalListView.as_view(), name="list"),
    path(
        "available/",
        views.AvailableFestivalsView.as_view(),
        name="available",
    ),
    path("create/", views.FestivalCreateView.as_view(), name="create"),
    path(
        "<slug:slug>/edit/",
        views.FestivalUpdateView.as_view(),
        name="update",
    ),
    path("<slug:slug>/", views.FestivalDetailView.as_view(), name="detail"),
]
