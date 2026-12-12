"""Modelos da gestão financeira. Valores sempre em Decimal (2 casas); sem float."""
import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from apps.core.models import OwnedModel, Tag
from apps.workprojects.links import work_project_field

MONEY = {"max_digits": 14, "decimal_places": 2}
CURRENCIES = [("BRL", "Real (R$)"), ("USD", "Dólar (US$)"), ("EUR", "Euro (€)")]
SYMBOLS = {"BRL": "R$", "USD": "US$", "EUR": "€"}
ZERO = Decimal("0.00")


class Kind(models.TextChoices):
    INCOME = "income", "Receita"
    EXPENSE = "expense", "Despesa"
    CONTRIBUTION = "contribution", "Aporte"
    WITHDRAWAL = "withdrawal", "Retirada"
    TRANSFER = "transfer", "Transferência"
    REFUND = "refund", "Estorno"


class Status(models.TextChoices):
    PLANNED = "planned", "Previsto"
    PENDING = "pending", "Pendente"
    PARTIAL = "partial", "Parcialmente liquidado"
    SETTLED = "settled", "Liquidado"
    CANCELED = "canceled", "Cancelado"


class Frequency(models.TextChoices):
    WEEKLY = "weekly", "Semanal"
    MONTHLY = "monthly", "Mensal"
    QUARTERLY = "quarterly", "Trimestral"
    SEMIANNUAL = "semiannual", "Semestral"
    ANNUAL = "annual", "Anual"
    CUSTOM = "custom", "Personalizada (em dias)"


PAYMENT_METHODS = [("", "—"), ("pix", "Pix"), ("transfer", "Transferência"), ("boleto", "Boleto"), ("card", "Cartão"),
                   ("cash", "Dinheiro"), ("debit", "Débito automático"), ("other", "Outro")]


class FinancialCategory(OwnedModel):
    class For(models.TextChoices):
        INCOME = "income", "Receitas"
        EXPENSE = "expense", "Despesas"
        BOTH = "both", "Ambas"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="finance_categories")
    name = models.CharField("nome", max_length=80)
    description = models.CharField("descrição", max_length=200, blank=True)
    kind = models.CharField("tipo", max_length=8, choices=For.choices, default=For.EXPENSE)
    color = models.CharField("cor", max_length=7, default="#94A3B8")
    icon = models.CharField("ícone", max_length=30, default="tag")
    parent = models.ForeignKey("self", verbose_name="categoria pai", null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="children")
    active = models.BooleanField("ativa", default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["project", "name"], name="fin_categoria_unica_por_projeto")]

    def __str__(self):
        return self.name

    def clean(self):
        if self.parent_id:
            if self.parent_id == self.pk:
                raise ValidationError({"parent": "A categoria não pode ser pai de si mesma."})
            if self.parent.project_id != self.project_id:
                raise ValidationError({"parent": "A categoria pai deve ser do mesmo projeto."})
            if self.parent.parent_id:
                raise ValidationError({"parent": "Use apenas um nível de subcategoria."})


class FinancialAccount(OwnedModel):
    class Type(models.TextChoices):
        BANK = "bank", "Conta bancária"
        WALLET = "wallet", "Carteira digital"
        CASH = "cash", "Dinheiro"
        CARD = "card", "Cartão de crédito"
        VIRTUAL = "virtual", "Conta virtual do projeto"
        OTHER = "other", "Outros"

    name = models.CharField("nome", max_length=80)
    kind = models.CharField("tipo", max_length=8, choices=Type.choices, default=Type.BANK)
    currency = models.CharField("moeda", max_length=3, choices=CURRENCIES, default="BRL")
    opening_balance = models.DecimalField("saldo inicial", default=ZERO, **MONEY)
    institution = models.CharField("instituição", max_length=80, blank=True)
    active = models.BooleanField("ativa", default=True)
    projects = models.ManyToManyField("projects.Project", verbose_name="projetos autorizados", blank=True,
                                      related_name="finance_accounts")

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["owner", "name"], name="fin_conta_unica_por_usuario")]

    def __str__(self):
        return self.name


class FinancialRecurrence(OwnedModel):
    """Modelo de movimentação recorrente; as ocorrências são `FinancialTransaction` (idempotentes)."""
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="finance_recurrences")
    work_project = work_project_field("finance_recurrences")
    kind = models.CharField("tipo", max_length=12, choices=[(Kind.INCOME, "Receita"), (Kind.EXPENSE, "Despesa")])
    title = models.CharField("título", max_length=160)
    amount = models.DecimalField("valor", **MONEY)
    currency = models.CharField("moeda", max_length=3, choices=CURRENCIES, default="BRL")
    category = models.ForeignKey(FinancialCategory, verbose_name="categoria", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    account = models.ForeignKey(FinancialAccount, verbose_name="conta", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    counterparty = models.CharField("favorecido/pagador", max_length=120, blank=True)
    frequency = models.CharField("frequência", max_length=10, choices=Frequency.choices, default=Frequency.MONTHLY)
    interval_days = models.PositiveSmallIntegerField("intervalo (dias)", null=True, blank=True)
    start_date = models.DateField("data inicial")
    end_date = models.DateField("data final", null=True, blank=True)
    occurrences = models.PositiveSmallIntegerField("quantidade de ocorrências", null=True, blank=True)
    due_day = models.PositiveSmallIntegerField("dia de vencimento", null=True, blank=True)
    is_subscription = models.BooleanField("é uma assinatura", default=False)
    active = models.BooleanField("ativa", default=True)

    class Meta:
        ordering = ["title"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="fin_recorrencia_valor_positivo")]

    def __str__(self):
        return self.title


class FinancialInstallment(OwnedModel):
    """Plano de parcelamento: o total das parcelas sempre fecha com o valor original."""
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="finance_installments")
    work_project = work_project_field("finance_installments")
    kind = models.CharField("tipo", max_length=12, choices=[(Kind.INCOME, "Receita"), (Kind.EXPENSE, "Despesa")], default=Kind.EXPENSE)
    title = models.CharField("título", max_length=160)
    total_amount = models.DecimalField("valor total", **MONEY)
    count = models.PositiveSmallIntegerField("número de parcelas")
    currency = models.CharField("moeda", max_length=3, choices=CURRENCIES, default="BRL")
    first_due = models.DateField("primeiro vencimento")
    frequency = models.CharField("periodicidade", max_length=10, choices=Frequency.choices, default=Frequency.MONTHLY)
    interval_days = models.PositiveSmallIntegerField("intervalo (dias)", null=True, blank=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(total_amount__gt=0) & Q(count__gte=2), name="fin_parcelamento_valido")]

    def __str__(self):
        return self.title


class FinancialTransaction(OwnedModel):
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    project = models.ForeignKey("projects.Project", verbose_name="projeto", on_delete=models.CASCADE, related_name="finance_transactions")
    work_project = work_project_field("finance_transactions")
    kind = models.CharField("tipo", max_length=12, choices=Kind.choices)
    title = models.CharField("título", max_length=160)
    description = models.TextField("descrição", blank=True)
    planned_amount = models.DecimalField("valor previsto", **MONEY)
    settled_amount = models.DecimalField("valor realizado", default=ZERO, editable=False, **MONEY)
    currency = models.CharField("moeda", max_length=3, choices=CURRENCIES, default="BRL")
    category = models.ForeignKey(FinancialCategory, verbose_name="categoria", null=True, blank=True, on_delete=models.PROTECT, related_name="transactions")
    competence_date = models.DateField("data de competência", default=timezone.localdate)
    due_date = models.DateField("vencimento", null=True, blank=True)
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.PENDING)
    payment_method = models.CharField("forma de pagamento", max_length=10, choices=PAYMENT_METHODS, blank=True)
    account = models.ForeignKey(FinancialAccount, verbose_name="conta / origem", null=True, blank=True, on_delete=models.PROTECT, related_name="transactions")
    to_account = models.ForeignKey(FinancialAccount, verbose_name="conta de destino", null=True, blank=True, on_delete=models.PROTECT, related_name="incoming_transfers")
    counterparty = models.CharField("favorecido / pagador", max_length=120, blank=True)
    epic = models.ForeignKey("epics.Epic", verbose_name="épico", null=True, blank=True, on_delete=models.SET_NULL, related_name="finance_transactions")
    task = models.ForeignKey("tasks.Task", verbose_name="tarefa", null=True, blank=True, on_delete=models.SET_NULL, related_name="finance_transactions")
    milestone = models.ForeignKey("epics.Milestone", verbose_name="marco", null=True, blank=True, on_delete=models.SET_NULL, related_name="finance_transactions")
    tags = models.ManyToManyField(Tag, blank=True, related_name="finance_transactions")
    notes = models.TextField("anotações", blank=True)
    recurrence = models.ForeignKey(FinancialRecurrence, null=True, blank=True, on_delete=models.SET_NULL, related_name="transactions")
    installment = models.ForeignKey(FinancialInstallment, null=True, blank=True, on_delete=models.SET_NULL, related_name="transactions")
    sequence = models.PositiveSmallIntegerField(null=True, blank=True, editable=False)
    refund_of = models.ForeignKey("self", verbose_name="estorno de", null=True, blank=True, on_delete=models.PROTECT, related_name="refunds")
    canceled_at = models.DateTimeField(null=True, blank=True, editable=False)
    external_id = models.CharField(max_length=80, blank=True, editable=False)  # importação (ex.: FITID do OFX)

    class Meta:
        ordering = ["-due_date", "-id"]
        verbose_name = "movimentação"
        verbose_name_plural = "movimentações"
        indexes = [
            models.Index(fields=["project", "status", "due_date"], name="fin_tx_proj_status_due"),
            models.Index(fields=["project", "kind", "competence_date"], name="fin_tx_proj_kind_comp"),
            models.Index(fields=["owner", "due_date"], name="fin_tx_owner_due"),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(planned_amount__gt=0), name="fin_tx_previsto_positivo"),
            models.CheckConstraint(condition=Q(settled_amount__gte=0), name="fin_tx_realizado_nao_negativo"),
            models.CheckConstraint(condition=Q(settled_amount__lte=F("planned_amount")), name="fin_tx_realizado_ate_previsto"),
            models.CheckConstraint(condition=Q(to_account__isnull=True) | ~Q(to_account=F("account")), name="fin_tx_transferencia_contas_distintas"),
            models.UniqueConstraint(fields=["recurrence", "sequence"], condition=Q(recurrence__isnull=False), name="fin_tx_ocorrencia_unica"),
            models.UniqueConstraint(fields=["installment", "sequence"], condition=Q(installment__isnull=False), name="fin_tx_parcela_unica"),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.work_project_id:
            parent = (self.task if self.task_id else None) or (self.epic if self.epic_id else None)
            self.work_project_id = parent.work_project_id if parent else None
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("finance:tx_detail", args=[self.project_id, self.pk])

    # ---- derivados ----
    @property
    def remaining(self):
        return self.planned_amount - self.settled_amount

    @property
    def is_canceled(self):
        return self.status == Status.CANCELED

    @property
    def is_open(self):
        return self.status != Status.CANCELED and self.remaining > 0

    @property
    def is_overdue(self):
        return bool(self.is_open and self.due_date and self.due_date < timezone.localdate())

    @property
    def is_inflow(self):
        return self.direction > 0

    @property
    def direction(self):
        """+1 entrada, -1 saída, 0 transferência (não afeta o saldo do projeto)."""
        if self.kind in (Kind.INCOME, Kind.CONTRIBUTION):
            return 1
        if self.kind in (Kind.EXPENSE, Kind.WITHDRAWAL):
            return -1
        if self.kind == Kind.REFUND:
            return 1 if self.refund_of and self.refund_of.kind == Kind.EXPENSE else -1
        return 0

    @property
    def display_status(self):
        """(rótulo, cor): Recebido/Pago/Atrasado conforme o tipo."""
        if self.is_overdue:
            return "Atrasado", "red"
        if self.status == Status.SETTLED:
            return ("Recebido" if self.direction > 0 else "Pago" if self.direction < 0 else "Liquidado"), "green"
        if self.status == Status.PARTIAL:
            return "Parcial", "azure"
        if self.status == Status.CANCELED:
            return "Cancelado", "dark"
        return self.get_status_display(), ("yellow" if self.status == Status.PLANNED else "orange")

    def clean(self):
        errs = {}
        p = self.project_id
        for fname in ("category", "account", "to_account", "epic", "milestone", "task"):
            obj = getattr(self, fname, None)
            if obj is None:
                continue
            if fname in ("account", "to_account"):
                if self.owner_id and obj.owner_id != self.owner_id:
                    errs[fname] = "Conta de outro usuário."
            elif getattr(obj, "project_id", None) != p:
                errs[fname] = "Deve pertencer ao mesmo projeto."
        if self.kind == Kind.TRANSFER:
            if not self.account_id or not self.to_account_id:
                errs["to_account"] = "Informe a conta de origem e a de destino."
        if self.kind == Kind.REFUND and not self.refund_of_id:
            errs["refund_of"] = "Informe a movimentação estornada."
        if self.refund_of_id and self.refund_of.project_id != p:
            errs["refund_of"] = "Deve pertencer ao mesmo projeto."
        if self.refund_of_id and self.refund_of.kind not in (Kind.INCOME, Kind.EXPENSE):
            errs["refund_of"] = "Só é possível estornar receitas ou despesas."
        if errs:
            raise ValidationError(errs)


class FinancialSettlement(OwnedModel):
    """Pagamento/recebimento individual (parcial ou total). Corrigido por reversão, nunca apagado."""
    transaction = models.ForeignKey(FinancialTransaction, on_delete=models.PROTECT, related_name="settlements")
    amount = models.DecimalField("valor", **MONEY)
    date = models.DateField("data", default=timezone.localdate)
    account = models.ForeignKey(FinancialAccount, verbose_name="conta", null=True, blank=True, on_delete=models.PROTECT, related_name="settlements")
    payment_method = models.CharField("forma de pagamento", max_length=10, choices=PAYMENT_METHODS, blank=True)
    notes = models.CharField("observação", max_length=200, blank=True)
    reversed_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["date", "id"]
        indexes = [models.Index(fields=["date"], name="fin_settle_date")]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="fin_liquidacao_positiva")]


class FinancialBudget(OwnedModel):
    class State(models.TextChoices):
        ACTIVE = "active", "Ativo"
        ARCHIVED = "archived", "Arquivado"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="finance_budgets")
    work_project = work_project_field("finance_budgets")
    name = models.CharField("nome", max_length=120)
    amount = models.DecimalField("valor limite", **MONEY)
    currency = models.CharField("moeda", max_length=3, choices=CURRENCIES, default="BRL")
    start_date = models.DateField("início")
    end_date = models.DateField("término")
    category = models.ForeignKey(FinancialCategory, verbose_name="categoria", null=True, blank=True, on_delete=models.SET_NULL, related_name="budgets")
    epic = models.ForeignKey("epics.Epic", verbose_name="épico", null=True, blank=True, on_delete=models.SET_NULL, related_name="finance_budgets")
    milestone = models.ForeignKey("epics.Milestone", verbose_name="marco / entrega", null=True, blank=True, on_delete=models.SET_NULL, related_name="finance_budgets")
    alert_levels = models.CharField("limites de alerta (%)", max_length=40, default="50,75,90,100",
                                    help_text="Percentuais separados por vírgula, ex.: 50,75,90,100.")
    status = models.CharField("status", max_length=8, choices=State.choices, default=State.ACTIVE)
    block_on_exceed = models.BooleanField("bloquear novas despesas ao exceder", default=False,
                                          help_text="Desligado por padrão: o orçamento só alerta.")

    class Meta:
        ordering = ["-start_date", "name"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="fin_orcamento_valor_positivo"),
                       models.CheckConstraint(condition=Q(end_date__gte=F("start_date")), name="fin_orcamento_periodo_valido")]

    def __str__(self):
        return self.name

    @property
    def levels(self):
        out = []
        for p in (self.alert_levels or "").split(","):
            p = p.strip()
            if p.isdigit() and 0 < int(p) <= 1000:
                out.append(int(p))
        return sorted(set(out))


def attachment_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return f"finance/{instance.owner_id}/{uuid.uuid4().hex}.{ext[:8]}"


class FinancialAttachment(OwnedModel):
    transaction = models.ForeignKey(FinancialTransaction, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to=attachment_path)
    name = models.CharField("nome", max_length=160)
    size = models.PositiveIntegerField(default=0)
    content_type = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["-created_at"]


class FinancialChange(OwnedModel):
    """Histórico de alterações de valores, datas, categorias e status."""
    transaction = models.ForeignKey(FinancialTransaction, on_delete=models.CASCADE, related_name="changes")
    field = models.CharField(max_length=40)
    old = models.CharField(max_length=200, blank=True)
    new = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class FinancePreference(OwnedModel):
    hide_values = models.BooleanField("ocultar valores na Home", default=False)
    notify_due = models.BooleanField("vencimentos próximos", default=True)
    notify_overdue = models.BooleanField("contas atrasadas", default=True)
    notify_budget = models.BooleanField("orçamentos", default=True)
    notify_subscriptions = models.BooleanField("renovação de assinaturas", default=True)
    notify_days = models.PositiveSmallIntegerField("avisar com antecedência (dias)", default=3)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner"], name="fin_preferencia_unica")]
