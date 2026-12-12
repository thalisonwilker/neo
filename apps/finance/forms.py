import os

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.core.forms import OwnedModelForm, TagsFormMixin
from apps.epics.models import Epic, Milestone
from apps.projects.models import Project
from apps.tasks.models import Task
from apps.workprojects.links import restrict_work_project

from . import services as svc
from .models import (CURRENCIES, PAYMENT_METHODS, FinancePreference, FinancialAccount, FinancialAttachment,
                     FinancialBudget, FinancialCategory, FinancialInstallment, FinancialRecurrence,
                     FinancialTransaction as Tx, Kind, Status)

DATE = lambda: forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")  # noqa: E731
ALLOWED_EXT = {"pdf", "png", "jpg", "jpeg", "webp", "xml", "txt", "csv", "xlsx", "ofx"}
MAX_UPLOAD = 5 * 1024 * 1024


class MoneyField(forms.CharField):
    """Aceita '1.234,56' ou '1234.56' e devolve Decimal (nunca float)."""

    def __init__(self, **kw):
        kw.setdefault("widget", forms.TextInput(attrs={"inputmode": "decimal", "placeholder": "0,00"}))
        super().__init__(**kw)

    def to_python(self, value):
        value = super().to_python(value)
        if value in (None, ""):
            return None
        return svc.D(value)


def _style(form):
    for f in form.fields.values():
        w = f.widget
        if isinstance(w, forms.CheckboxInput):
            w.attrs["class"] = "form-check-input"
        elif isinstance(w, (forms.Select, forms.SelectMultiple)):
            w.attrs["class"] = "form-select"
        elif not isinstance(w, forms.FileInput):
            w.attrs["class"] = "form-control"


class TransactionForm(TagsFormMixin, OwnedModelForm):
    planned_amount = MoneyField(label="Valor previsto")
    status = forms.ChoiceField(label="Situação", choices=[(Status.PLANNED, "Previsto"), (Status.PENDING, "Pendente")], initial=Status.PENDING)
    settle_now = forms.BooleanField(label="Já foi pago/recebido (liquidar agora)", required=False)

    class Meta:
        model = Tx
        fields = ("kind", "title", "work_project", "planned_amount", "currency", "category", "competence_date", "due_date", "status",
                  "payment_method", "account", "to_account", "counterparty", "epic", "task", "milestone", "refund_of",
                  "description", "notes")
        widgets = {"competence_date": DATE(), "due_date": DATE(), "description": forms.Textarea(attrs={"rows": 2}),
                   "notes": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *a, project, kind=None, **k):
        self.project = project
        super().__init__(*a, **k)
        self.instance.project = project
        if self.instance.owner_id is None and self.user is not None:
            self.instance.owner = self.user
        u = self.user
        if kind and not self.instance.pk:
            self.fields["kind"].initial = kind
        self.fields["currency"].initial = project.finance_currency
        self.fields["category"].queryset = FinancialCategory.objects.filter(project=project, owner=u, active=True)
        from . import selectors
        accounts = selectors.accounts_for(u, project)
        self.fields["account"].queryset = accounts
        self.fields["to_account"].queryset = accounts
        self.fields["epic"].queryset = Epic.objects.filter(project=project, owner=u, archived=False)
        self.fields["task"].queryset = Task.objects.filter(project=project, owner=u).exclude(status="canceled")
        self.fields["milestone"].queryset = Milestone.objects.filter(project=project, owner=u)
        self.fields["refund_of"].queryset = Tx.objects.filter(project=project, owner=u, kind__in=(Kind.INCOME, Kind.EXPENSE)).exclude(status=Status.CANCELED)
        for f in ("category", "account", "to_account", "epic", "task", "milestone", "refund_of", "due_date", "payment_method", "currency"):
            self.fields[f].required = False
        self.fields["payment_method"].choices = PAYMENT_METHODS
        self.fields["currency"].choices = CURRENCIES
        self.fields["refund_of"].label = "Movimentação estornada (só para estornos)"
        if self.instance.pk:
            del self.fields["settle_now"]
            if self.instance.status in (Status.SETTLED, Status.PARTIAL, Status.CANCELED):
                del self.fields["status"]
            if self.instance.settlements.filter(reversed_at__isnull=True).exists():
                for f in ("kind", "currency"):
                    self.fields[f].disabled = True
        self.init_tags()
        restrict_work_project(self, project)
        _style(self)
        self.fields["kind"].widget.attrs["data-fin-kind"] = "1"

    def clean(self):
        data = super().clean()
        if not data.get("currency"):
            data["currency"] = self.project.finance_currency
        if not data.get("due_date") and data.get("kind") != Kind.TRANSFER:
            data["due_date"] = data.get("competence_date")
        return data

    def _post_clean(self):
        # monta a instância e valida regras do modelo (relações entre projetos etc.)
        try:
            super()._post_clean()
        except ValidationError as exc:
            self.add_error(None, exc)

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.project = self.project
        obj.owner = self.user
        before = svc.snapshot(Tx.objects.get(pk=obj.pk)) if obj.pk else None
        if before is not None and "status" not in self.cleaned_data:
            obj.status = Tx.objects.get(pk=obj.pk).status
        try:
            svc.save_transaction(obj, self.user, before=before)
        except ValidationError as exc:
            raise exc
        self.save_tags(obj)
        if self.cleaned_data.get("settle_now") and obj.status != Status.SETTLED:
            due = self.cleaned_data.get("due_date")
            svc.settle(obj, self.user, obj.planned_amount, due if due and due <= timezone.localdate() else None)
        return obj


class SettleForm(forms.Form):
    amount = MoneyField(label="Valor")
    date = forms.DateField(label="Data", widget=DATE())
    account = forms.ModelChoiceField(label="Conta", queryset=FinancialAccount.objects.none(), required=False)
    payment_method = forms.ChoiceField(label="Forma de pagamento", choices=PAYMENT_METHODS, required=False)
    notes = forms.CharField(label="Observação", max_length=200, required=False)

    def __init__(self, *a, user, project, tx=None, **k):
        super().__init__(*a, **k)
        from . import selectors
        self.fields["account"].queryset = selectors.accounts_for(user, project)
        if tx is not None:
            self.fields["amount"].initial = str(tx.remaining).replace(".", ",")
            self.fields["account"].initial = tx.account_id
            self.fields["payment_method"].initial = tx.payment_method
        self.fields["date"].initial = timezone.localdate()
        _style(self)


class RefundForm(forms.Form):
    amount = MoneyField(label="Valor do estorno")
    date = forms.DateField(label="Data", widget=DATE())

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["date"].initial = timezone.localdate()
        _style(self)


class CategoryForm(OwnedModelForm):
    class Meta:
        model = FinancialCategory
        fields = ("name", "description", "kind", "color", "icon", "parent", "active")
        widgets = {"color": forms.TextInput(attrs={"type": "color"})}

    def __init__(self, *a, project, **k):
        self.project = project
        super().__init__(*a, **k)
        self.instance.project = project
        self.fields["parent"].queryset = FinancialCategory.objects.filter(project=project, owner=self.user, parent__isnull=True).exclude(pk=self.instance.pk)
        self.fields["parent"].required = False
        self.fields["color"].widget.attrs["class"] = "form-control form-control-color"

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if FinancialCategory.objects.filter(project=self.project, name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise ValidationError("Já existe uma categoria com este nome no projeto.")
        return name

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.project = self.project
        if commit:
            obj.save()
        return obj


class AccountForm(OwnedModelForm):
    opening_balance = MoneyField(label="Saldo inicial", required=False)

    class Meta:
        model = FinancialAccount
        fields = ("name", "kind", "currency", "opening_balance", "institution", "active", "projects")

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["projects"].queryset = Project.objects.filter(owner=self.user, finance_enabled=True)
        self.fields["projects"].required = False
        self.fields["projects"].help_text = "Vazio = disponível para todos os projetos financeiros. Nunca guarde senhas aqui."
        self.fields["opening_balance"].initial = "0,00"

    def clean_opening_balance(self):
        return self.cleaned_data.get("opening_balance") or svc.ZERO


class BudgetForm(OwnedModelForm):
    amount = MoneyField(label="Valor limite")

    class Meta:
        model = FinancialBudget
        fields = ("name", "work_project", "amount", "currency", "start_date", "end_date", "category", "epic", "milestone", "alert_levels",
                  "status", "block_on_exceed")
        widgets = {"start_date": DATE(), "end_date": DATE()}

    def __init__(self, *a, project, **k):
        self.project = project
        super().__init__(*a, **k)
        self.instance.project = project
        u = self.user
        self.fields["category"].queryset = FinancialCategory.objects.filter(project=project, owner=u, active=True, kind__in=("expense", "both"))
        self.fields["epic"].queryset = Epic.objects.filter(project=project, owner=u, archived=False)
        self.fields["milestone"].queryset = Milestone.objects.filter(project=project, owner=u)
        for f in ("category", "epic", "milestone"):
            self.fields[f].required = False
        self.fields["currency"].initial = project.finance_currency
        restrict_work_project(self, project)

    def clean(self):
        d = super().clean()
        if d.get("start_date") and d.get("end_date") and d["end_date"] < d["start_date"]:
            self.add_error("end_date", "O término não pode ser anterior ao início.")
        if d.get("amount") is not None and d["amount"] <= 0:
            self.add_error("amount", "O valor limite deve ser maior que zero.")
        raw = d.get("alert_levels", "")
        if raw and not all(p.strip().isdigit() and 0 < int(p) <= 1000 for p in raw.split(",") if p.strip()):
            self.add_error("alert_levels", "Use números inteiros separados por vírgula (ex.: 50,75,90,100).")
        return d

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.project = self.project
        if commit:
            obj.save()
        return obj


class RecurrenceForm(OwnedModelForm):
    amount = MoneyField(label="Valor")

    class Meta:
        model = FinancialRecurrence
        fields = ("kind", "title", "work_project", "amount", "currency", "category", "account", "counterparty", "frequency",
                  "interval_days", "start_date", "end_date", "occurrences", "due_day", "is_subscription")
        widgets = {"start_date": DATE(), "end_date": DATE()}

    def __init__(self, *a, project, **k):
        self.project = project
        super().__init__(*a, **k)
        self.instance.project = project
        from . import selectors
        self.fields["category"].queryset = FinancialCategory.objects.filter(project=project, owner=self.user, active=True)
        self.fields["account"].queryset = selectors.accounts_for(self.user, project)
        for f in ("category", "account", "interval_days", "end_date", "occurrences", "due_day"):
            self.fields[f].required = False
        self.fields["currency"].initial = project.finance_currency
        restrict_work_project(self, project)

    def clean(self):
        d = super().clean()
        if d.get("frequency") == "custom" and not d.get("interval_days"):
            self.add_error("interval_days", "Informe o intervalo em dias.")
        if d.get("due_day") and not 1 <= d["due_day"] <= 31:
            self.add_error("due_day", "Dia entre 1 e 31.")
        if d.get("end_date") and d.get("start_date") and d["end_date"] < d["start_date"]:
            self.add_error("end_date", "A data final não pode ser anterior à inicial.")
        if d.get("amount") is not None and d["amount"] <= 0:
            self.add_error("amount", "O valor deve ser maior que zero.")
        return d

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.project = self.project
        if commit:
            obj.save()
        return obj


class InstallmentForm(OwnedModelForm):
    total_amount = MoneyField(label="Valor total")

    class Meta:
        model = FinancialInstallment
        fields = ("kind", "title", "work_project", "total_amount", "count", "currency", "first_due", "frequency", "interval_days")
        widgets = {"first_due": DATE()}

    def __init__(self, *a, project, **k):
        self.project = project
        super().__init__(*a, **k)
        self.instance.project = project
        self.fields["interval_days"].required = False
        self.fields["currency"].initial = project.finance_currency
        restrict_work_project(self, project)

    def clean(self):
        d = super().clean()
        if d.get("count") is not None and not 2 <= d["count"] <= 120:
            self.add_error("count", "Entre 2 e 120 parcelas.")
        if d.get("total_amount") is not None and d["total_amount"] <= 0:
            self.add_error("total_amount", "O valor deve ser maior que zero.")
        if d.get("frequency") == "custom" and not d.get("interval_days"):
            self.add_error("interval_days", "Informe o intervalo em dias.")
        return d

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.project = self.project
        if commit:
            obj.save()
        return obj


class AttachmentForm(forms.Form):
    file = forms.FileField(label="Comprovante / nota fiscal")

    def clean_file(self):
        f = self.cleaned_data["file"]
        ext = os.path.splitext(f.name)[1].lstrip(".").lower()
        if ext not in ALLOWED_EXT:
            raise ValidationError(f"Tipo não permitido. Use: {', '.join(sorted(ALLOWED_EXT))}.")
        if f.size > MAX_UPLOAD:
            raise ValidationError("Arquivo acima de 5 MB.")
        return f


class ProjectFinanceForm(forms.ModelForm):
    finance_opening_balance = MoneyField(label="Saldo inicial do projeto", required=False)

    class Meta:
        model = Project
        fields = ("finance_currency", "finance_opening_balance")

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["finance_opening_balance"].initial = str(self.instance.finance_opening_balance).replace(".", ",")
        _style(self)

    def clean_finance_opening_balance(self):
        return self.cleaned_data.get("finance_opening_balance") or svc.ZERO


class PreferenceForm(forms.ModelForm):
    class Meta:
        model = FinancePreference
        fields = ("hide_values", "notify_due", "notify_overdue", "notify_budget", "notify_subscriptions", "notify_days")

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        _style(self)
