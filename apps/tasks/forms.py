from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q

from apps.core.forms import OwnedModelForm

from .models import ChecklistItem, Task


class TaskForm(OwnedModelForm):
    class Meta:
        model = Task
        fields = ("title", "description", "project", "parent", "status", "priority", "due_date",
                  "recurrence", "recurrence_interval")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["project"].required = False
        self.fields["project"].empty_label = "Caixa de entrada (sem projeto)"
        self.fields["parent"].required = False
        # só tarefas que ainda podem ter subtarefas (nível 0 ou 1) e nunca a própria tarefa
        self.fields["parent"].queryset = self.fields["parent"].queryset.filter(
            Q(parent__isnull=True) | Q(parent__parent__isnull=True)).exclude(pk=self.instance.pk)

    def clean(self):
        data = super().clean()
        parent = data.get("parent")
        if parent:
            if self.instance.pk:
                if parent.pk == self.instance.pk or self.instance.pk in [a.pk for a in parent.ancestors()]:
                    self.add_error("parent", "Uma tarefa não pode ser subtarefa de si mesma ou de suas subtarefas.")
                elif parent.depth + 1 + self.instance.height() > Task.MAX_DEPTH:
                    self.add_error("parent", "Limite excedido: são permitidos até 2 níveis de subtarefas.")
            elif not parent.can_have_subtasks:
                self.add_error("parent", "Limite excedido: são permitidos até 2 níveis de subtarefas.")
            data["project"] = parent.project  # subtarefa herda o projeto
        if data.get("recurrence") != Task.Recurrence.NONE and not data.get("due_date"):
            self.add_error("due_date", "Informe um prazo para tarefas recorrentes.")
        if (data.get("recurrence_interval") or 0) < 1:
            self.add_error("recurrence_interval", "Deve ser ao menos 1.")
        return data

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.user is not None and not obj.pk:
            obj.owner = self.user
        if obj.pk:  # mudança de status via formulário segue a mesma regra de conclusão
            old = Task.objects.get(pk=obj.pk)
            new_status = obj.status
            obj.status = old.status
            obj.completed_at = old.completed_at
            if commit:
                obj.save()
                obj.set_status(new_status)
        elif commit:
            obj.save()
            if obj.status == Task.Status.DONE:
                from django.utils import timezone
                obj.completed_at = timezone.now()
                obj.save(update_fields=["completed_at"])
        return obj


class ChecklistForm(forms.ModelForm):
    class Meta:
        model = ChecklistItem
        fields = ("text",)
        widgets = {"text": forms.TextInput(attrs={"class": "form-control", "placeholder": "Novo item…"})}
