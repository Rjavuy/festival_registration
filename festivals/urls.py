from django.urls import path

from . import views

app_name = "festivals"

urlpatterns = [
    path("", views.festivals, name="list"),
    path("available/", views.available_festivals, name="available"),
    path("<int:festival_id>/", views.festival_detail, name="detail"),
]
