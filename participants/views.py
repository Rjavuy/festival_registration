"""Регистрация участника через форму Django (ПР11)."""

from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import ParticipantForm


def register(request: HttpRequest) -> HttpResponse:
    """Зарегистрировать участника и предложить подать заявку."""
    if request.method == "POST":
        form = ParticipantForm(request.POST)
        if form.is_valid():
            participant = form.save()
            messages.success(
                request,
                f"Участник «{participant.name}» зарегистрирован.",
            )
            # Сразу открываем форму заявки с выбранным участником.
            return redirect(
                f"{reverse('applications:create')}"
                f"?participant={participant.pk}",
            )
    else:
        form = ParticipantForm()

    context = {
        "form": form,
        "title": "Регистрация участника",
    }
    return render(request, "participants/participant_form.html", context)
