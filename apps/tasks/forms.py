from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q

from apps.core.forms import OwnedModelForm

from .models import ChecklistItem, Task


class TaskForm(OwnedModelForm):
    class Meta:
        model = Task
        fields = ("title", "description", "project", "work_project", "parent", "epic", "milestone", "status", "priority", "start_date",
                  "due_date", "estimate", "spent", "acceptance_criteria", "recurrence", "recurrence_interval")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 6, "data-markdown": "1", "placeholder": "Markdown: **negrito**, listas, `código`, [links](https://…)"}),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "acceptance_criteria": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *a, workspace=None, **k):
        super().__init__(*a, **k)
        self.workspace = workspace
        self.fields["project"].required = False
        self.fields["project"].empty_label = "Caixa de entrada (sem projeto)"
        self.fields["parent"].required = False
        self.fields["epic"].required = False
        self.fields["work_project"].required = False
        self.fields["spent"].required = False
        self.fields["milestone"].required = False
        # só tarefas que ainda podem ter subtarefas (nível 0 ou 1) e nunca a própria tarefa
        self.fields["parent"].queryset = self.fields["parent"].queryset.filter(
            Q(parent__isnull=True) | Q(parent__parent__isnull=True)).exclude(pk=self.instance.pk)

        if workspace is not None:
            # Contexto do workspace: nada de seletor genérico; todas as relações ficam restritas a ele.
            self.fields["project"].widget = forms.HiddenInput()
            self.fields["project"].queryset = self.fields["project"].queryset.filter(pk=workspace.pk)
            self.fields["project"].initial = workspace.pk
            self.fields["work_project"].queryset = self.fields["work_project"].queryset.filter(workspace=workspace)
            self.fields["epic"].queryset = self.fields["epic"].queryset.filter(project=workspace)
            self.fields["milestone"].queryset = self.fields["milestone"].queryset.filter(project=workspace)
            self.fields["parent"].queryset = self.fields["parent"].queryset.filter(project=workspace)

    def clean_project(self):
        return self.workspace if self.workspace is not None else self.cleaned_data.get("project")

    @property
    def scope_map(self):
        """Para cada campo dependente do workspace: {id da opção: id do workspace} (JS filtra as opções)."""
        out = {}
        for name, attr in (("work_project", "workspace_id"), ("epic", "project_id"), ("milestone", "project_id"), ("parent", "project_id")):
            out[name] = {str(o.pk): getattr(o, attr) for o in self.fields[name].queryset}
        return out

    def clean_spent(self):
        return self.cleaned_data.get("spent") or 0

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
            data["epic"] = parent.epic  # e o épico
        project = data.get("project")
        wp = data.get("work_project")
        if wp and (project is None or wp.workspace_id != project.pk):
            self.add_error("work_project", "Precisa pertencer ao mesmo workspace da tarefa.")
        for name in ("epic", "milestone"):
            obj = data.get(name)
            if obj and (project is None or obj.project_id != project.pk):
                self.add_error(name, "Precisa pertencer ao mesmo projeto da tarefa.")
        for name in ("epic", "milestone"):
            linked = getattr(data.get(name), "work_project", None)
            if linked and wp and linked.pk != wp.pk:
                self.add_error(name, "Pertence a outro projeto.")
            elif linked and not wp:
                wp = data["work_project"] = linked
        if data.get("start_date") and data.get("due_date") and data["due_date"] < data["start_date"]:
            self.add_error("due_date", "O prazo não pode ser anterior ao início.")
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
