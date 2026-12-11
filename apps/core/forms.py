from django import forms

from .models import Tag


class OwnedModelForm(forms.ModelForm):
    """ModelForm que recebe `user`, aplica classes Tabler e filtra FKs/M2Ms ao dono."""

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            w = field.widget
            if isinstance(w, forms.CheckboxInput):
                w.attrs["class"] = "form-check-input"
            elif isinstance(w, forms.Select | forms.SelectMultiple):
                w.attrs["class"] = "form-select"
            else:
                w.attrs["class"] = "form-control"
            if isinstance(field, forms.ModelChoiceField) and user is not None:
                model = field.queryset.model
                if hasattr(model, "owner"):
                    field.queryset = field.queryset.filter(owner=user)

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.user is not None and not obj.pk:
            obj.owner = self.user
        if commit:
            obj.save()
            self.save_m2m()
        return obj


class TagsField(forms.CharField):
    """Campo de tags separadas por vírgula."""

    def __init__(self, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("label", "Tags")
        kwargs.setdefault("help_text", "Separe por vírgulas.")
        super().__init__(**kwargs)


def parse_tags(user, raw):
    names = {n.strip()[:40] for n in (raw or "").split(",") if n.strip()}
    return [Tag.objects.get_or_create(owner=user, name=n)[0] for n in sorted(names)]


class TagsFormMixin:
    """Adicione ao ModelForm que possui M2M `tags` (campo `tags_text`)."""

    def init_tags(self):
        self.fields["tags_text"] = TagsField()
        self.fields["tags_text"].widget.attrs["class"] = "form-control"
        if self.instance.pk:
            self.fields["tags_text"].initial = ", ".join(t.name for t in self.instance.tags.all())

    def save_tags(self, obj):
        obj.tags.set(parse_tags(self.user, self.cleaned_data.get("tags_text")))
