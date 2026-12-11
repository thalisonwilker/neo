from django import forms

from apps.core.forms import OwnedModelForm

from .models import Goal


class GoalForm(OwnedModelForm):
    class Meta:
        model = Goal
        fields = ("title", "description", "due_date", "status", "target_value", "current_value", "unit", "projects", "tasks")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def clean(self):
        d = super().clean()
        if d.get("target_value") is not None and d["target_value"] <= 0:
            self.add_error("target_value", "O alvo deve ser maior que zero.")
        if (d.get("current_value") or 0) < 0:
            self.add_error("current_value", "Não pode ser negativo.")
        return d
