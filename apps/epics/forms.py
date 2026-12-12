from django import forms
from django.core.exceptions import ValidationError

from apps.core.forms import OwnedModelForm, TagsFormMixin
from apps.workprojects.links import restrict_work_project

from . import services
from .models import Epic, EpicStatus, Milestone


class EpicForm(TagsFormMixin, OwnedModelForm):
    criteria_text = forms.CharField(
        label="Critérios de conclusão", required=False, widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Um por linha. Só é possível concluir quando todos estiverem marcados.")

    class Meta:
        model = Epic
        fields = ("name", "work_project", "description", "objective", "expected_result", "assignee", "priority", "status",
                  "start_date", "due_date", "color", "icon", "estimate")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "objective": forms.Textarea(attrs={"rows": 2}),
            "expected_result": forms.Textarea(attrs={"rows": 2}),
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "color": forms.TextInput(attrs={"type": "color"}),
        }

    def __init__(self, *a, project, **k):
        self.project = project
        super().__init__(*a, **k)
        self.instance.project = project  # o clean() do modelo valida o status contra o projeto
        self.init_tags()
        restrict_work_project(self, project)
        self.old_work_project_id = self.instance.work_project_id
        self.fields["status"].queryset = EpicStatus.objects.filter(project=project)
        if not self.instance.pk:
            self.fields["status"].initial = services.default_status(project)
        else:
            del self.fields["criteria_text"]  # edição: critérios são gerenciados na página do épico
        self.fields["color"].widget.attrs["class"] = "form-control form-control-color"
        for f in ("estimate",):
            self.fields[f].label = f"Estimativa ({project.get_effort_unit_display().lower()})"
        self.order_fields([*self.fields])

    def clean(self):
        data = super().clean()
        s, d = data.get("start_date"), data.get("due_date")
        if s and d and d < s:
            self.add_error("due_date", "O prazo não pode ser anterior ao início.")
        status = data.get("status")
        if status and self.instance.pk and status.pk != self.instance.status_id:
            try:
                services.check_transition(self.instance, status)
            except ValidationError as e:
                self.add_error("status", e)
        return data

    def save(self, commit=True):
        obj = super().save(commit=False)
        creating = not obj.pk
        obj.project = self.project
        if creating:
            obj.owner = self.user
        if not commit:
            return obj
        new_status = obj.status
        if not creating:  # a mudança de status passa pelo serviço (histórico e conclusão)
            old = Epic.objects.select_related("status").get(pk=obj.pk)
            obj.status = old.status
            obj.completed_at = old.completed_at
        obj.save()
        self.save_m2m()
        self.save_tags(obj)
        if creating:
            for i, line in enumerate(l.strip() for l in self.cleaned_data.get("criteria_text", "").splitlines() if l.strip()):
                obj.criteria.create(text=line[:240], position=i)
            if new_status.is_done:  # criado já concluído: sem critérios pendentes
                obj.completed_at = None
            obj.status = new_status
            obj.save(update_fields=["status", "completed_at"])
        else:
            if new_status.pk != obj.status_id:
                services.change_status(obj, new_status, self.user)
            if obj.work_project_id != self.old_work_project_id:
                services.sync_work_project(obj, self.old_work_project_id)
        return obj


class MilestoneForm(OwnedModelForm):
    class Meta:
        model = Milestone
        fields = ("name", "work_project", "description", "due_date", "epic", "status", "criteria")
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "description": forms.Textarea(attrs={"rows": 2}), "criteria": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *a, project, **k):
        self.project = project
        super().__init__(*a, **k)
        self.instance.project = project
        self.fields["epic"].queryset = Epic.objects.filter(project=project, owner=self.user, archived=False)
        self.fields["epic"].required = False
        restrict_work_project(self, project)

    def clean(self):
        data = super().clean()
        epic, wp = data.get("epic"), data.get("work_project")
        if epic and epic.work_project_id and wp and wp.pk != epic.work_project_id:
            self.add_error("epic", "O épico pertence a outro projeto.")
        return data

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.project = self.project
        if commit:
            obj.save()
        return obj


class StatusForm(forms.ModelForm):
    class Meta:
        model = EpicStatus
        fields = ("name", "category", "color")
        widgets = {"color": forms.TextInput(attrs={"type": "color", "class": "form-control form-control-color"})}
