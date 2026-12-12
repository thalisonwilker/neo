from django import forms
from django.forms.models import BaseInlineFormSet, inlineformset_factory

from apps.core.forms import OwnedModelForm, TagsFormMixin

from .models import DEFAULT_COLOR, DEFAULT_ICON, Domain, Repository, Resource, WorkProject

ARCHIVED = "archived"
STATUS_CHOICES = [*WorkProject.Status.choices[:-1], (ARCHIVED, "Arquivado"), WorkProject.Status.choices[-1]]


class WorkProjectForm(TagsFormMixin, OwnedModelForm):
    """Só nome e tipo são obrigatórios; o restante pode ser preenchido depois."""

    # fora do Meta: "Arquivado" não é um valor de `status`, apenas liga `archived`
    status = forms.ChoiceField(label="Status", choices=STATUS_CHOICES, required=False)

    IDENTIFICATION = ("name", "summary", "description", "kind", "color", "icon", "tags_text", "status", "priority",
                      "favorite")
    PLANNING = (*WorkProject.PLANNING_FIELDS, "start_date", "due_date", "ongoing")
    TASKS = ("task_provider", "task_url", "task_ref")
    INFRA = ("stack",)
    FINANCE = ("budget_initial", "budget_max")

    class Meta:
        model = WorkProject
        fields = ("name", "kind", "summary", "description", "color", "icon", "priority", "favorite",
                  *WorkProject.PLANNING_FIELDS, "ongoing", "start_date", "due_date",
                  "task_provider", "task_url", "task_ref", "stack", "budget_initial", "budget_max")
        widgets = {
            "color": forms.TextInput(attrs={"type": "color"}),
            "description": forms.Textarea(attrs={"rows": 8, "data-markdown": "1"}),
            **{f: forms.Textarea(attrs={"rows": 3}) for f in WorkProject.PLANNING_FIELDS},
            # "False"/"True" são os valores que o BooleanField já entende
            "ongoing": forms.Select(choices=[("False", "Prazo definido"), ("True", "Evolução contínua")]),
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
        if "ongoing" in fields:
            fields["ongoing"].label = "Ciclo de vida"
            fields["ongoing"].help_text = "Evolução contínua não tem data de conclusão."
        fields["status"].initial = self.instance.status_key
        for name in ("priority", "color", "icon"):
            if name in fields:
                fields[name].required = False
        fields["name"].widget.attrs.update(placeholder="Ex.: Novo site institucional", autofocus=True)
        if self.instance.pk:
            fields["name"].help_text = f"Slug: {self.instance.slug} (não muda ao renomear)."
        else:
            fields["name"].help_text = "O slug é gerado automaticamente a partir do nome."
            fields["name"].widget.attrs["data-neo-slug-source"] = "1"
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
        if "task_provider" in fields:
            fields["task_provider"].help_text = ("Só registra onde as tarefas vivem: a sincronização ainda não existe "
                                                 "e nenhum token é pedido. As tarefas do Neo continuam disponíveis.")
            fields["stack"].help_text = "Separe por vírgulas. Ex.: Django, PostgreSQL, Docker."
            fields["budget_max"].help_text = "Opcional. Não pode ser menor que o inicial."

    def section(self, names):
        return [self[n] for n in names if n in self.fields]

    @property
    def identification_fields(self):
        return self.section(self.IDENTIFICATION)

    @property
    def planning_fields(self):
        return self.section(self.PLANNING)

    @property
    def task_fields(self):
        return self.section(self.TASKS)

    @property
    def infra_fields(self):
        return self.section(self.INFRA)

    @property
    def finance_fields(self):
        return self.section(self.FINANCE)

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
        if not data.get("task_provider"):  # sem provedor não há o que configurar
            data["task_url"] = data["task_ref"] = ""
        start, top = data.get("budget_initial"), data.get("budget_max")
        if start is not None and top is not None and top < start:
            self.add_error("budget_max", "O orçamento máximo não pode ser menor que o inicial.")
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


class ItemForm(OwnedModelForm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for name, field in self.fields.items():
            field.required = False
        if "status" in self.fields:
            self.fields["status"].initial = "active"

    def clean_status(self):
        return self.cleaned_data.get("status") or "active"


class ItemFormSet(BaseInlineFormSet):
    """Linhas em branco são ignoradas; marcar um novo principal desmarca o anterior."""

    def add_fields(self, form, index):
        super().add_fields(form, index)
        if "DELETE" in form.fields:
            form.fields["DELETE"].widget.attrs["class"] = "form-check-input"

    def clean(self):
        super().clean()
        new = [f for f in self.forms
               if "is_primary" in f.changed_data and f.cleaned_data.get("is_primary") and not self._removed(f)]
        if len(new) > 1:
            raise forms.ValidationError("Marque só um item como principal.")

    def _removed(self, form):
        return self.can_delete and self._should_delete_form(form)

    def save(self, commit=True):
        if not hasattr(self.model, "is_primary"):
            return super().save(commit)
        kept = [f for f in self.forms if f.cleaned_data.get("is_primary") and not self._removed(f)]
        winner = next((f for f in kept if "is_primary" in f.changed_data), kept[0] if kept else None)
        for form in self.forms:
            form.instance.is_primary = form is winner
        self.model.objects.filter(project=self.instance).update(is_primary=False)
        saved = super().save(commit)
        if winner and winner.instance.pk:  # o principal pode não ter mudado nesta edição
            self.model.objects.filter(pk=winner.instance.pk).update(is_primary=True)
        return saved


def _formset(model, fields):
    widgets = {"description": forms.Textarea(attrs={"rows": 2}),
               "renewal_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}
    return inlineformset_factory(WorkProject, model, form=ItemForm, formset=ItemFormSet, fields=fields,
                                 widgets=widgets, extra=0, can_delete=True)


FORMSETS = {
    "repositories": _formset(Repository, ("name", "provider", "url", "owner_name", "default_branch", "purpose",
                                          "description", "is_primary")),
    "domains": _formset(Domain, ("name", "domain", "url", "environment", "purpose", "registrar", "dns_provider",
                                 "renewal_date", "renewal_cost", "auto_renew", "is_primary")),
    "resources": _formset(Resource, ("name", "kind", "provider", "environment", "address", "status", "cost",
                                     "billing_period", "renewal_date", "description")),
}


def item_formsets(data, project, user):
    """Só valida o que veio no POST: sem o management form, os itens ficam como estão."""
    return {key: cls(data if data and f"{key}-TOTAL_FORMS" in data else None, instance=project, prefix=key,
                     form_kwargs={"user": user})
            for key, cls in FORMSETS.items()}
