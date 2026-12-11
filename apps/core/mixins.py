from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView


class OwnedQuerysetMixin:
    """Restringe o queryset ao usuário logado (objetos alheios => 404)."""

    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


class OwnedFormMixin:
    """Injeta o usuário no formulário e define o owner no save."""

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    success_message = ""

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.success_message:
            messages.success(self.request, self.success_message)
        return response
