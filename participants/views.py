"""Регистрация участника через классовое представление (ПР13)."""

from django.contrib import messages
from django.urls import reverse
from django.views.generic import CreateView

from festival_site.utils import DataMixin

from .forms import ParticipantForm
from .models import Participant


class ParticipantCreateView(DataMixin, CreateView):
    """Зарегистрировать участника и предложить подать заявку."""

    model = Participant
    form_class = ParticipantForm
    template_name = "participants/participant_form.html"
    context_object_name = "participant"
    title_page = "Регистрация участника"

    def get_success_url(self):
        """Сразу открыть форму заявки с выбранным участником."""
        return (
            f"{reverse('applications:create')}"
            f"?participant={self.object.pk}"
        )

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Участник «{self.object.name}» зарегистрирован.",
        )
        return response
