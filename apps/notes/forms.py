from django import forms

from apps.core.forms import OwnedModelForm, TagsFormMixin

from .models import Note


class NoteForm(TagsFormMixin, OwnedModelForm):
    class Meta:
        model = Note
        fields = ("title", "body", "project", "epic", "task", "favorite")
        widgets = {"body": forms.Textarea(attrs={"rows": 12})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.init_tags()
        self.fields["project"].required = False
        self.fields["task"].required = False
        self.fields["epic"].required = False

    def save(self, commit=True):
        obj = super().save(commit)
        if commit:
            self.save_tags(obj)
        return obj
