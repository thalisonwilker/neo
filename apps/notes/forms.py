from django import forms

from apps.core.forms import OwnedModelForm, TagsFormMixin
from apps.workprojects.links import restrict_work_project

from .models import Note


class NoteForm(TagsFormMixin, OwnedModelForm):
    class Meta:
        model = Note
        fields = ("title", "body", "project", "work_project", "epic", "task", "favorite")
        widgets = {"body": forms.Textarea(attrs={"rows": 12})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.init_tags()
        self.fields["project"].required = False
        self.fields["task"].required = False
        self.fields["epic"].required = False
        restrict_work_project(self)

    def clean(self):
        data = super().clean()
        wp, workspace = data.get("work_project"), data.get("project")
        if wp and workspace and wp.workspace_id != workspace.pk:
            self.add_error("work_project", "Precisa pertencer ao mesmo workspace da anotação.")
        return data

    def save(self, commit=True):
        obj = super().save(commit)
        if commit:
            self.save_tags(obj)
        return obj
