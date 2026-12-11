from django import forms

from apps.core.forms import OwnedModelForm

from .models import Event

DT = "%Y-%m-%dT%H:%M"


class EventForm(OwnedModelForm):
    class Meta:
        model = Event
        fields = ("title", "description", "start", "end", "all_day", "project")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "start": forms.DateTimeInput(attrs={"type": "datetime-local"}, format=DT),
            "end": forms.DateTimeInput(attrs={"type": "datetime-local"}, format=DT),
        }

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in ("start", "end"):
            self.fields[f].input_formats = [DT, "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"]
        self.fields["project"].required = False

    def clean(self):
        d = super().clean()
        if d.get("start") and d.get("end") and d["end"] < d["start"]:
            self.add_error("end", "O fim não pode ser anterior ao início.")
        return d
