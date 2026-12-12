from django import forms

from apps.core.forms import OwnedModelForm, TagsFormMixin

from .models import DEFAULT_COLOR, DEFAULT_ICON, WorkProject

ARCHIVED = "archived"
STATUS_CHOICES = [*WorkProject.Status.choices[:-1], (ARCHIVED, "Arquivado"), WorkProject.Status.choices[-1]]


class WorkProjectForm(TagsFormMixin, OwnedModelForm):
    """Só nome e tipo são obrigatórios; o restante pode ser preenchido depois."""

    # fora do Meta: "Arquivado" não é um valor de `status`, apenas liga `archived`
    status = forms.ChoiceField(label="Status", choices=STATUS_CHOICES, required=False)

    IDENTIFICATION = ("name", "kind", "summary", "description", "color", "icon", "tags_text", "status", "priority",
                      "favorite")
    PLANNING = (*WorkProject.PLANNING_FIELDS, "ongoing", "start_date", "due_date")

    class Meta:
        model = WorkProject
        fields = ("name", "kind", "summary", "description", "color", "icon", "priority", "favorite",
                  *WorkProject.PLANNING_FIELDS, "ongoing", "start_date", "due_date")
        widgets = {
            "color": forms.TextInput(attrs={"type": "color"}),
            "description": forms.Textarea(attrs={"rows": 8, "data-markdown": "1"}),
            **{f: forms.Textarea(attrs={"rows": 3}) for f in WorkProject.PLANNING_FIELDS},
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *a, workspace=None, **k):
        super().__init__(*a, **k)
        self.workspace = workspace
        fields = self.fields
        if "color" in fields:  # só o formulário completo edita tags
            self.init_tags()
        fields["status"].widget.attrs["class"] = "form-select"
        fields["status"].initial = self.instance.status_key
        for name in ("priority", "color", "icon"):
            if name in fields:
                fields[name].required = False
        fields["name"].widget.attrs.update(placeholder="Ex.: Novo site institucional", autofocus=True)
        fields["kind"].required = True
        if not self.instance.pk:
            self.initial["kind"] = ""
            fields["kind"].choices = [("", "Selecione o tipo"), *WorkProject.Kind.choices]
        if "color" in fields:
            fields["color"].widget.attrs["class"] = "form-control form-control-color"
        if "description" in fields:
            fields["description"].widget.attrs["placeholder"] = "Markdown: **negrito**, listas, `código`, [links](https://…)"
        if "due_date" in fields:
            fields["due_date"].help_text = "Ignorado em projetos de evolução contínua."

    def section(self, names):
        return [self[n] for n in names if n in self.fields]

    @property
    def identification_fields(self):
        return self.section(self.IDENTIFICATION)

    @property
    def planning_fields(self):
        return self.section(self.PLANNING)

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        qs = WorkProject.objects.filter(workspace=self.workspace, name__iexact=name).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Já existe um projeto com esse nome neste workspace.")
        return name

    def clean_priority(self):
        return self.cleaned_data.get("priority") or self.instance.priority or 2

    def clean_color(self):
        return self.cleaned_data.get("color") or DEFAULT_COLOR

    def clean_icon(self):
        return self.cleaned_data.get("icon") or DEFAULT_ICON

    def clean(self):
        data = super().clean()
        if data.get("ongoing"):
            data["due_date"] = None
        elif data.get("start_date") and data.get("due_date") and data["due_date"] < data["start_date"]:
            self.add_error("due_date", "O prazo não pode ser anterior ao início.")
        return data

    def save(self, commit=True):
        self.instance.workspace = self.workspace
        status = self.cleaned_data.get("status")
        if status == ARCHIVED:
            self.instance.archived = True
        elif status:
            self.instance.status, self.instance.archived = status, False
        obj = super().save(commit)
        if commit and "tags_text" in self.fields:
            self.save_tags(obj)
        return obj


class QuickProjectForm(WorkProjectForm):
    """Criação rápida pelo cabeçalho: só o essencial (o restante fica no formulário completo)."""

    class Meta(WorkProjectForm.Meta):
        fields = ("name", "kind", "summary", "priority")

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.order_fields(("name", "kind", "summary", "status", "priority"))
