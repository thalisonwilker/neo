from django import forms

from apps.core.forms import OwnedModelForm
from apps.workprojects.models import WorkProject

from .models import Meeting


class MeetingForm(OwnedModelForm):
    class Meta:
        model = Meeting
        fields = ("title", "starts_at", "ends_at", "location", "work_project", "status", "participants", "agenda", "minutes", "decisions")
        widgets = {
            "starts_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "ends_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "participants": forms.Textarea(attrs={"rows": 3}),
            "agenda": forms.Textarea(attrs={"rows": 3}),
            "minutes": forms.Textarea(attrs={"rows": 4}),
            "decisions": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *a, workspace=None, **k):
        super().__init__(*a, **k)
        self.workspace = workspace
        self.fields["work_project"].required = False
        self.fields["work_project"].queryset = WorkProject.objects.filter(workspace=workspace, owner=self.user)
        for f in ("starts_at", "ends_at"):
            self.fields[f].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]

    def clean(self):
        data = super().clean()
        if data.get("starts_at") and data.get("ends_at") and data["ends_at"] < data["starts_at"]:
            self.add_error("ends_at", "O fim não pode ser anterior ao início.")
        return data

    def save(self, commit=True):
        self.instance.workspace = self.workspace
        return super().save(commit)
