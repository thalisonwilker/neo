from django import forms

from apps.core.forms import OwnedModelForm
from apps.notes.models import Note
from apps.workprojects.links import restrict_work_project

from .models import Event

DT = "%Y-%m-%dT%H:%M"


class EventForm(OwnedModelForm):
    class Meta:
        model = Event
        fields = ("title", "description", "start", "end", "all_day", "project", "work_project", "notes")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "start": forms.DateTimeInput(attrs={"type": "datetime-local"}, format=DT),
            "end": forms.DateTimeInput(attrs={"type": "datetime-local"}, format=DT),
            "notes": forms.SelectMultiple(attrs={"size": 4}),
        }

    def __init__(self, *a, workspace=None, **k):
        super().__init__(*a, **k)
        self.workspace = workspace
        for f in ("start", "end"):
            self.fields[f].input_formats = [DT, "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"]
        self.fields["project"].required = False
        self.fields["notes"].required = False
        restrict_work_project(self, workspace)
        self.fields["notes"].help_text = "Segure Ctrl/Cmd para escolher várias."
        if workspace is not None:  # no contexto do workspace o vínculo é fixo
            self.fields["project"].widget = forms.HiddenInput()
            self.fields["project"].queryset = self.fields["project"].queryset.filter(pk=workspace.pk)
            self.fields["project"].initial = workspace.pk
            self.fields["notes"].queryset = Note.objects.filter(owner=self.user, project=workspace)
        elif self.user is not None:
            self.fields["notes"].queryset = Note.objects.filter(owner=self.user)

    def clean_project(self):
        return self.workspace if self.workspace is not None else self.cleaned_data.get("project")

    def clean(self):
        d = super().clean()
        if d.get("start") and d.get("end") and d["end"] < d["start"]:
            self.add_error("end", "O fim não pode ser anterior ao início.")
        wp, project = d.get("work_project"), d.get("project")
        if wp and project and wp.workspace_id != project.pk:
            self.add_error("work_project", "Precisa pertencer ao mesmo workspace do evento.")
        return d
