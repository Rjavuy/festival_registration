from django.urls import path

from . import views

app_name = "participants"

urlpatterns = [
    path("register/", views.register, name="register"),
]
