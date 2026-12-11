from django import forms
from django.core.exceptions import ValidationError

from apps.core.forms import OwnedModelForm, TagsFormMixin

from .models import Project, ProjectType


class ProjectTypeForm(OwnedModelForm):
    class Meta:
        model = ProjectType
        fields = ("name", "description", "color", "icon")
        widgets = {"color": forms.TextInput(attrs={"type": "color"})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["color"].widget.attrs["class"] = "form-control form-control-color"

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        qs = ProjectType.objects.filter(owner=self.user, name__iexact=name).exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("Você já possui um tipo com este nome.")
        return name


class ProjectForm(TagsFormMixin, OwnedModelForm):
    class Meta:
        model = Project
        fields = ("name", "description", "type", "status", "priority", "start_date", "due_date", "ongoing",
                  "epics_enabled", "finance_enabled", "epic_label", "epic_label_plural", "progress_method", "effort_unit")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.init_tags()
        for f in ("progress_method", "effort_unit"):
            self.fields[f].required = False
        types = ProjectType.objects.filter(owner=self.user)
        if self.instance.pk:
            types = types.filter(archived=False) | types.filter(pk=self.instance.type_id)
        else:
            types = types.filter(archived=False)
        self.fields["type"].queryset = types.distinct()

    def clean_progress_method(self):
        return self.cleaned_data.get("progress_method") or "count"

    def clean_effort_unit(self):
        return self.cleaned_data.get("effort_unit") or "hours"

    def clean(self):
        data = super().clean()
        start, due = data.get("start_date"), data.get("due_date")
        if data.get("ongoing"):
            data["due_date"] = None
        elif start and due and due < start:
            self.add_error("due_date", "O prazo não pode ser anterior à data de início.")
        return data

    def save(self, commit=True):
        obj = super().save(commit)
        if commit:
            self.save_tags(obj)
        return obj
