from django import forms

from apps.core.forms import OwnedModelForm

from .models import WorkProject


class WorkProjectForm(OwnedModelForm):
    class Meta:
        model = WorkProject
        fields = ("name", "description", "status", "priority", "start_date", "due_date")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *a, workspace=None, **k):
        super().__init__(*a, **k)
        self.workspace = workspace

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        qs = WorkProject.objects.filter(workspace=self.workspace, name__iexact=name).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Já existe um projeto com esse nome neste workspace.")
        return name

    def clean(self):
        data = super().clean()
        if data.get("start_date") and data.get("due_date") and data["due_date"] < data["start_date"]:
            self.add_error("due_date", "O prazo não pode ser anterior ao início.")
        return data

    def save(self, commit=True):
        self.instance.workspace = self.workspace
        return super().save(commit)
