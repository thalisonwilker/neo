from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Activity
from apps.notes.models import Note
from apps.projects.models import Project, ProjectType
from apps.tasks import services as task_services
from apps.tasks.models import Task, TaskDependency

from . import services as svc
from .models import Epic, EpicCriterion, EpicDependency, EpicStatus, Milestone

User = get_user_model()
C = EpicStatus.Category


class Base(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)
        self.today = timezone.localdate()
        self.proj = Project.objects.create(owner=self.a, name="Site", type=ProjectType.objects.get(owner=self.a, name="Trabalho"))
        self.other = Project.objects.create(owner=self.a, name="Outro", type=ProjectType.objects.get(owner=self.a, name="Pessoal"))
        svc.ensure_statuses(self.proj)
        svc.ensure_statuses(self.other)

    def epic(self, name="Épico", project=None, **kw):
        project = project or self.proj
        kw.setdefault("status", svc.default_status(project))
        return Epic.objects.create(owner=self.a, project=project, name=name, **kw)

    def task(self, title="T", epic=None, **kw):
        project = kw.pop("project", epic.project if epic else self.proj)
        return Task.objects.create(owner=self.a, project=project, epic=epic, title=title, **kw)

    def url(self, name, *args, project=None):
        return reverse(f"epics:{name}", args=[(project or self.proj).pk, *args])


class ModelAndLabelTests(Base):
    def test_numbers_are_sequential_per_project_and_unique(self):
        e1, e2, o1 = self.epic("A"), self.epic("B"), self.epic("C", self.other)
        self.assertEqual((e1.number, e2.number, o1.number), (1, 2, 1))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Epic.objects.create(owner=self.a, project=self.proj, name="dup", number=1, status=e1.status)

    def test_code_uses_label_prefix(self):
        self.assertEqual(self.epic().code, "MA-1")  # Macroentrega
        self.assertEqual(self.epic(project=self.other).code, "OB-1")  # Objetivo (Pessoal)

    def test_default_names_by_type_and_override(self):
        cases = {"Trabalho": "Macroentregas", "Empreendedorismo": "Iniciativas", "Pessoal": "Objetivos",
                 "Estudos": "Etapas de aprendizado", "Viagens e eventos": "Etapas da viagem",
                 "Criação de conteúdo": "Campanhas", "Pesquisa e inovação": "Frentes de pesquisa", "Hobby": "Épicos"}
        for tname, plural in cases.items():
            p = Project(owner=self.a, name="x", type=ProjectType.objects.get(owner=self.a, name=tname))
            self.assertEqual(p.epic_plural, plural, tname)
        self.proj.epic_label, self.proj.epic_label_plural = "Frente", "Frentes"
        self.assertEqual(self.proj.epic_plural, "Frentes")

    def test_dependency_constraints(self):
        a, b = self.epic("A"), self.epic("B")
        with self.assertRaises(IntegrityError), transaction.atomic():
            EpicDependency.objects.create(epic=a, other=a)
        t = self.task("x")
        with self.assertRaises(IntegrityError), transaction.atomic():
            TaskDependency.objects.create(task=t, other=t)

    def test_task_cannot_keep_epic_of_another_project(self):
        e = self.epic()
        t = self.task("x", epic=e)
        t.project = self.other
        t.save()
        t.refresh_from_db()
        self.assertIsNone(t.epic)

    def test_subtask_inherits_epic(self):
        e = self.epic()
        parent = self.task("p", epic=e)
        child = Task.objects.create(owner=self.a, project=self.proj, parent=parent, title="c")
        self.assertEqual(child.epic_id, e.pk)


class ProgressTests(Base):
    def stats(self, e):
        return svc.epic_stats([Epic.objects.select_related("project", "status").get(pk=e.pk)])[e.pk]

    def test_no_tasks_means_no_data_not_zero(self):
        s = self.stats(self.epic())
        self.assertIsNone(s["pct"])
        self.assertTrue(s["no_data"])

    def test_count_method_ignores_subtasks_canceled_and_checklist(self):
        e = self.epic()
        t1, t2 = self.task("a", e), self.task("b", e)
        self.task("c", e, status="canceled")
        Task.objects.create(owner=self.a, project=self.proj, parent=t1, title="sub", status="done")
        t1.checklist.create(text="item", done=True)
        t1.set_status("done")
        s = self.stats(e)
        self.assertEqual((s["total"], s["done"], s["pending"], s["pct"]), (2, 1, 1, 50))

    def test_effort_method_and_insufficient_estimates(self):
        self.proj.progress_method = "effort"
        self.proj.save()
        e = self.epic()
        a = self.task("a", e, estimate=3)
        self.task("b", e, estimate=1)
        a.set_status("done")
        self.assertEqual(self.stats(e)["pct"], 75)
        e2 = self.epic("sem estimativa")
        self.task("x", e2)
        self.assertIsNone(self.stats(e2)["pct"])

    def test_effort_uses_subtask_sum_when_parent_has_no_estimate(self):
        self.proj.progress_method = "effort"
        self.proj.save()
        e = self.epic()
        p = self.task("p", e)
        Task.objects.create(owner=self.a, project=self.proj, parent=p, title="s1", estimate=2, status="done")
        Task.objects.create(owner=self.a, project=self.proj, parent=p, title="s2", estimate=2)
        self.task("q", e, estimate=4, status="done")
        s = self.stats(e)
        self.assertEqual(s["effort_total"], Decimal(8))  # sem contar subtarefas duas vezes
        self.assertEqual(s["effort_done"], Decimal(4))

    def test_project_progress_includes_tasks_without_epic(self):
        self.task("sem épico", status="done")
        self.task("com épico", self.epic())
        self.task("cancelada", status="canceled")
        self.assertEqual(self.proj.progress, 50)

    def test_overdue_blocked_and_next_due(self):
        e = self.epic()
        self.task("atrasada", e, due_date=self.today - timedelta(days=2))
        self.task("manual", e, status="blocked", due_date=self.today + timedelta(days=5))
        s = self.stats(e)
        self.assertEqual((s["overdue"], s["blocked"]), (1, 1))
        self.assertEqual(s["next_due"], self.today - timedelta(days=2))

    def test_list_query_count_does_not_grow_with_epics(self):
        for i in range(2):
            self.task(f"t{i}", self.epic(f"E{i}"))
        url = self.url("list")
        self.client.get(url)
        with CaptureQueriesContext(connection) as few:
            self.client.get(url)
        for i in range(2, 8):
            self.task(f"t{i}", self.epic(f"E{i}"))
        with CaptureQueriesContext(connection) as many:
            self.client.get(url)
        self.assertLessEqual(len(many), len(few) + 2)


class StatusTests(Base):
    def test_default_statuses_and_customization(self):
        self.assertEqual([s.name for s in self.proj.epic_statuses.all()],
                         ["Backlog", "Planejado", "Em andamento", "Bloqueado", "Em validação", "Concluído", "Cancelado"])
        r = self.client.post(self.url("statuses"), {"name": "Em revisão", "category": "validation", "color": "#123456"})
        self.assertRedirects(r, self.url("statuses"))
        self.assertTrue(self.proj.epic_statuses.filter(name="Em revisão").exists())
        self.assertEqual(self.other.epic_statuses.filter(name="Em revisão").count(), 0)

    def test_valid_and_invalid_transitions_logged(self):
        e = self.epic()
        svc.change_status(e, svc.status_for(self.proj, C.DOING), self.a)
        self.assertTrue(Activity.objects.filter(ref_type="epic", ref_id=e.pk, description__contains="Em andamento").exists())
        with self.assertRaises(ValidationError):
            svc.change_status(e, svc.status_for(self.proj, C.BACKLOG), self.a)

    def test_done_requires_all_criteria_and_never_auto(self):
        e = self.epic(status=svc.status_for(self.proj, C.DOING))
        c = EpicCriterion.objects.create(epic=e, text="Aprovado pelo cliente")
        t = self.task("x", e)
        t.set_status("done")  # todas as tarefas concluídas
        e.refresh_from_db()
        self.assertEqual(e.status.category, C.DOING)  # nunca conclui sozinho
        with self.assertRaises(ValidationError):
            svc.change_status(e, svc.status_for(self.proj, C.DONE), self.a)
        c.done = True
        c.save()
        svc.change_status(e, svc.status_for(self.proj, C.DONE), self.a)
        e.refresh_from_db()
        self.assertIsNotNone(e.completed_at)

    def test_cannot_use_status_from_another_project(self):
        e = self.epic()
        foreign = svc.status_for(self.other, C.DOING)
        with self.assertRaises(ValidationError):
            svc.change_status(e, foreign, self.a)

    def test_kanban_post_enforces_rules_and_refreshes(self):
        e = self.epic()
        bad = svc.status_for(self.proj, C.DONE)
        r = self.client.post(self.url("set_status", e.pk), {"status": bad.pk}, HTTP_HX_REQUEST="true")
        self.assertEqual(r.status_code, 204)
        self.assertEqual(r["HX-Refresh"], "true")
        e.refresh_from_db()
        self.assertEqual(e.status.category, C.PLANNED)
        ok = svc.status_for(self.proj, C.DOING)
        self.client.post(self.url("set_status", e.pk), {"status": ok.pk}, HTTP_HX_REQUEST="true")
        e.refresh_from_db()
        self.assertEqual(e.status.category, C.DOING)

    def test_status_in_use_cannot_be_deleted(self):
        e = self.epic()
        self.client.post(self.url("status_delete", e.status_id))
        self.assertTrue(EpicStatus.objects.filter(pk=e.status_id).exists())


class TaskOperationsTests(Base):
    def test_move_between_epics_keeps_subtasks_and_data(self):
        e1, e2 = self.epic("A"), self.epic("B")
        t = self.task("principal", e1, estimate=3, description="detalhe")
        sub = Task.objects.create(owner=self.a, project=self.proj, parent=t, title="sub")
        t.checklist.create(text="item")
        svc.move_task(t, e2, self.a)
        t.refresh_from_db()
        sub.refresh_from_db()
        self.assertEqual((t.epic_id, sub.epic_id), (e2.pk, e2.pk))
        self.assertEqual((t.estimate, t.description, t.checklist.count()), (3, "detalhe", 1))

    def test_cannot_move_to_epic_of_other_project_or_move_subtask(self):
        t = self.task("x", self.epic())
        with self.assertRaises(ValidationError):
            svc.move_task(t, self.epic("fora", self.other), self.a)
        sub = Task.objects.create(owner=self.a, project=self.proj, parent=t, title="s")
        with self.assertRaises(ValidationError):
            svc.move_task(sub, None, self.a)

    def test_reorder(self):
        e = self.epic()
        a, b, c = self.task("a", e, position=0), self.task("b", e, position=1), self.task("c", e, position=2)
        svc.reorder_task(c, "up")
        tree = svc.build_tree(e)
        self.assertEqual([t.title for t in tree], ["a", "c", "b"])
        svc.reorder_task(a, "up")  # já é o primeiro
        self.assertEqual([t.title for t in svc.build_tree(e)], ["a", "c", "b"])

    def test_build_tree_nests_subtasks(self):
        e = self.epic()
        p = self.task("p", e)
        s = Task.objects.create(owner=self.a, project=self.proj, parent=p, title="s")
        Task.objects.create(owner=self.a, project=self.proj, parent=s, title="ss")
        tree = svc.build_tree(e)
        self.assertEqual(len(tree), 1)
        self.assertEqual(tree[0].children[0].children[0].title, "ss")

    def test_convert_task_to_epic_preserves_content(self):
        t = self.task("Grande entrega", description="Detalhes **md**", due_date=self.today + timedelta(days=9), estimate=8)
        sub = Task.objects.create(owner=self.a, project=self.proj, parent=t, title="Parte 1")
        t.checklist.create(text="Critério A", done=True)
        note = Note.objects.create(owner=self.a, title="Nota", task=t, project=self.proj)
        epic = svc.convert_task_to_epic(t, self.a)
        self.assertEqual((epic.name, epic.description, epic.estimate), ("Grande entrega", "Detalhes **md**", 8))
        self.assertFalse(Task.objects.filter(pk=t.pk).exists())
        sub.refresh_from_db()
        self.assertEqual((sub.epic_id, sub.parent_id), (epic.pk, None))
        self.assertEqual([(c.text, c.done) for c in epic.criteria.all()], [("Critério A", True)])
        note.refresh_from_db()
        self.assertEqual(note.epic_id, epic.pk)
        self.assertTrue(Activity.objects.filter(ref_type="epic", ref_id=epic.pk, description__contains="convertida").exists())

    def test_convert_requires_project_and_top_level(self):
        with self.assertRaises(ValidationError):
            svc.convert_task_to_epic(Task.objects.create(owner=self.a, title="solta"), self.a)
        p = self.task("p")
        child = Task.objects.create(owner=self.a, project=self.proj, parent=p, title="c")
        with self.assertRaises(ValidationError):
            svc.convert_task_to_epic(child, self.a)

    def test_duplicate_copies_structure_not_status(self):
        e = self.epic("Original", status=svc.status_for(self.proj, C.DOING))
        e.criteria.create(text="c1")
        p = self.task("p", e)
        Task.objects.create(owner=self.a, project=self.proj, parent=p, title="s")
        copy = svc.duplicate_epic(e, self.a)
        self.assertEqual((copy.name, copy.status.category, copy.criteria.count(), copy.tasks.count()),
                         ("Original (cópia)", C.BACKLOG, 1, 2))
        self.assertEqual(e.tasks.count(), 2)


class DependencyTests(Base):
    def test_task_link_kinds_and_inverse(self):
        e = self.epic()
        a, b = self.task("a", e), self.task("b", e)
        task_services.link(a, b, "blocks")  # a bloqueia b => b depende de a
        self.assertTrue(TaskDependency.objects.filter(task=b, other=a, kind="depends").exists())
        self.assertEqual(task_services.blocked_task_ids([a.pk, b.pk]), {b.pk})
        self.assertEqual([t.pk for t in task_services.pending_dependencies(b)], [a.pk])
        a.set_status("done")
        self.assertEqual(task_services.blocked_task_ids([b.pk]), set())

    def test_task_self_cycle_cross_project_and_duplicate(self):
        a, b, c = self.task("a"), self.task("b"), self.task("c")
        with self.assertRaises(ValidationError):
            task_services.link(a, a, "depends")
        task_services.link(a, b, "depends")
        task_services.link(b, c, "depends")
        with self.assertRaises(ValidationError):
            task_services.link(c, a, "depends")  # ciclo a→b→c→a
        with self.assertRaises(ValidationError):
            task_services.link(a, c, "blocks")  # a bloqueia c => c depende de a, mas a depende de c via b
        with self.assertRaises(ValidationError):
            task_services.link(a, b, "depends")  # duplicado
        foreign = self.task("z", project=self.other)
        with self.assertRaises(ValidationError):
            task_services.link(a, foreign, "depends")
        task_services.link(c, a, "related")  # relacionado não gera ciclo

    def test_manual_vs_dependency_block_are_distinct(self):
        e = self.epic()
        a, b = self.task("a", e), self.task("b", e, status="blocked")
        c = self.task("c", e)
        task_services.link(c, a, "depends")
        tree = {t.title: t for t in svc.build_tree(e)}
        self.assertFalse(tree["b"].dep_blocked)
        self.assertEqual(tree["b"].status, "blocked")
        self.assertTrue(tree["c"].dep_blocked)

    def test_completing_with_pending_dependency_warns_then_forces(self):
        a, b = self.task("a"), self.task("b")
        task_services.link(b, a, "depends")
        r = self.client.post(reverse("tasks:toggle_done", args=[b.pk]))
        b.refresh_from_db()
        self.assertEqual(b.status, "todo")
        self.assertTrue(any("depende" in str(m) for m in r.wsgi_request._messages))
        self.client.post(reverse("tasks:toggle_done", args=[b.pk]), {"force": "1"})
        b.refresh_from_db()
        self.assertEqual(b.status, "done")

    def test_dashboard_toggle_respects_dependencies(self):
        a, b = self.task("a"), self.task("b", due_date=self.today)
        task_services.link(b, a, "depends")
        r = self.client.post(reverse("dashboard:toggle_task", args=[b.pk]))
        b.refresh_from_db()
        self.assertEqual(b.status, "todo")
        self.assertIn("neo:toast", r["HX-Trigger"])

    def test_task_dependency_endpoints_isolated(self):
        a, b = self.task("a"), self.task("b")
        self.client.post(reverse("tasks:dep_add", args=[a.pk]), {"other": b.pk, "relation": "depends"})
        self.assertEqual(TaskDependency.objects.count(), 1)
        self.client.post(reverse("tasks:dep_add", args=[a.pk]), {"other": a.pk, "relation": "depends"})
        self.assertEqual(TaskDependency.objects.count(), 1)
        alien = Task.objects.create(owner=self.b, title="alien", project=self.proj)
        self.client.post(reverse("tasks:dep_add", args=[a.pk]), {"other": alien.pk, "relation": "depends"})
        self.assertEqual(TaskDependency.objects.count(), 1)
        self.assertEqual(self.client.get(reverse("tasks:detail", args=[a.pk])).status_code, 200)

    def test_epic_dependencies(self):
        e1, e2, e3 = self.epic("1"), self.epic("2"), self.epic("3")
        svc.link_epics(e2, e1, "depends")
        svc.link_epics(e3, e2, "depends")
        with self.assertRaises(ValidationError):
            svc.link_epics(e1, e3, "depends")
        with self.assertRaises(ValidationError):
            svc.link_epics(e1, e1, "related")
        with self.assertRaises(ValidationError):
            svc.link_epics(e1, self.epic("x", self.other), "depends")
        flags = svc.epic_flags(list(Epic.objects.select_related("status").filter(project=self.proj)))
        self.assertTrue(flags[e2.pk]["by_dependency"])
        self.assertFalse(flags[e1.pk]["by_dependency"])
        # concluir o épico com dependência aberta é recusado
        e2.status = svc.status_for(self.proj, C.DOING)
        e2.save()
        with self.assertRaises(ValidationError):
            svc.change_status(e2, svc.status_for(self.proj, C.DONE), self.a)


class ViewTests(Base):
    def test_create_with_criteria_and_tags_via_form(self):
        r = self.client.post(self.url("create"), {
            "name": "Lançamento", "description": "# md", "priority": 3, "status": svc.default_status(self.proj).pk,
            "color": "#A78BFA", "icon": "rocket", "criteria_text": "Passou no QA\nCliente aprovou", "tags_text": "x, y"})
        e = Epic.objects.get(name="Lançamento")
        self.assertRedirects(r, e.get_absolute_url())
        self.assertEqual((e.owner, e.criteria.count(), e.tags.count(), e.color), (self.a, 2, 2, "#A78BFA"))

    def test_form_rejects_bad_dates_and_foreign_status(self):
        base = {"name": "X", "priority": 2, "color": "#A78BFA", "icon": "stack-2"}
        r = self.client.post(self.url("create"), {**base, "status": svc.default_status(self.proj).pk,
                                                  "start_date": "2026-05-10", "due_date": "2026-05-01"})
        self.assertContains(r, "anterior ao início")
        r = self.client.post(self.url("create"), {**base, "status": svc.default_status(self.other).pk})
        self.assertEqual(Epic.objects.count(), 0)

    def test_edit_status_change_goes_through_rules(self):
        e = self.epic()
        e.criteria.create(text="pendente")
        payload = {"name": e.name, "priority": 2, "color": e.color, "icon": e.icon,
                   "status": svc.status_for(self.proj, C.DONE).pk}
        r = self.client.post(self.url("update", e.pk), payload)
        e.refresh_from_db()
        self.assertEqual(e.status.category, C.PLANNED)
        self.assertEqual(r.status_code, 200)  # voltou ao formulário com erro

    def test_pages_render_in_all_modes(self):
        e = self.epic("Grande", due_date=self.today + timedelta(days=20), start_date=self.today)
        self.task("tarefa", e)
        Milestone.objects.create(owner=self.a, project=self.proj, name="Go-live", due_date=self.today + timedelta(days=15))
        for q in ("?vista=lista", "?vista=kanban", "?prazo=atrasados", "?arquivados=1"):
            self.assertEqual(self.client.get(self.url("list") + q).status_code, 200, q)
        for z in ("week", "month", "quarter"):
            r = self.client.get(self.url("roadmap") + f"?zoom={z}")
            self.assertContains(r, "Go-live")
            self.assertContains(r, "Grande")
        for tab in dict(__import__("apps.epics.views", fromlist=["TABS"]).TABS):
            self.assertEqual(self.client.get(self.url("detail", e.pk) + f"?aba={tab}").status_code, 200, tab)

    def test_menu_has_module_with_custom_label_and_hides_when_disabled(self):
        r = self.client.get(self.url("list"))
        labels = [m["label"] for m in r.context["ws_modules"]]
        self.assertIn("Macroentregas", labels)
        self.assertIn("Roadmap", labels)
        self.assertTemplateUsed(r, "components/navigation/sidebar_project.html")
        self.proj.epic_label_plural = "Frentes"
        self.proj.save()
        self.assertIn("Frentes", [m["label"] for m in self.client.get(self.url("list")).context["ws_modules"]])
        self.proj.epics_enabled = False
        self.proj.save()
        r = self.client.get(reverse("projects:detail", args=[self.proj.pk]))
        self.assertNotIn("Frentes", [m["label"] for m in r.context["ws_modules"]])

    def test_disabling_module_preserves_data_and_blocks_access(self):
        e = self.epic("Preservado")
        t = self.task("t", e)
        self.proj.epics_enabled = False
        self.proj.save()
        for name, args in (("list", ()), ("roadmap", ()), ("detail", (e.pk,)), ("create", ())):
            self.assertEqual(self.client.get(self.url(name, *args)).status_code, 404, name)
        self.assertTrue(Epic.objects.filter(pk=e.pk).exists())
        self.assertEqual(Task.objects.get(pk=t.pk).epic_id, e.pk)
        self.assertEqual(self.proj.progress, 0)  # tarefas seguem contando no projeto

    def test_isolation_between_users_and_projects(self):
        pb = Project.objects.create(owner=self.b, name="B", type=ProjectType.objects.get(owner=self.b, name="Trabalho"))
        eb = Epic.objects.create(owner=self.b, project=pb, name="Alheio", status=svc.default_status(pb))
        for name, args in (("list", ()), ("roadmap", ()), ("create", ()), ("statuses", ()), ("milestones", ())):
            self.assertEqual(self.client.get(self.url(name, *args, project=pb)).status_code, 404, name)
        self.assertEqual(self.client.get(self.url("detail", eb.pk, project=pb)).status_code, 404)
        # épico de outro projeto (mesmo usuário) não abre pela URL errada
        mine = self.epic("meu")
        self.assertEqual(self.client.get(self.url("detail", mine.pk, project=self.other)).status_code, 404)
        for name in ("archive", "duplicate", "set_status"):
            self.assertEqual(self.client.post(self.url(name, eb.pk, project=pb)).status_code, 404, name)
        self.client.logout()
        self.assertEqual(self.client.get(self.url("list")).status_code, 302)

    def test_task_htmx_add_toggle_move_order_and_limits(self):
        e, e2 = self.epic("A"), self.epic("B")
        r = self.client.post(self.url("task_add", e.pk), {"title": "Nova", "estimate": "2,5"}, HTTP_HX_REQUEST="true")
        self.assertContains(r, "Nova")
        self.assertContains(r, 'id="epic-indicators"')
        t = Task.objects.get(title="Nova")
        self.assertEqual((t.epic_id, t.estimate, t.owner), (e.pk, Decimal("2.5"), self.a))
        r = self.client.post(self.url("task_toggle", e.pk, t.pk), HTTP_HX_REQUEST="true")
        t.refresh_from_db()
        self.assertEqual(t.status, "done")
        self.client.post(self.url("task_move", e.pk, t.pk), {"epic": e2.pk}, HTTP_HX_REQUEST="true")
        t.refresh_from_db()
        self.assertEqual(t.epic_id, e2.pk)
        # subtarefas: até o limite
        a = self.task("raiz", e)
        for i in range(2):
            self.client.post(self.url("task_add", e.pk), {"title": f"nivel{i}", "parent": a.pk if i == 0 else Task.objects.get(title="nivel0").pk})
        r = self.client.post(self.url("task_add", e.pk), {"title": "demais", "parent": Task.objects.get(title="nivel1").pk})
        self.assertContains(r, "Limite excedido")
        self.assertFalse(Task.objects.filter(title="demais").exists())
        # mover para épico de outro projeto é recusado
        foreign = self.epic("fora", self.other)
        r = self.client.post(self.url("task_move", e.pk, a.pk), {"epic": foreign.pk})
        a.refresh_from_db()
        self.assertEqual(a.epic_id, e.pk)
        self.assertContains(r, "mesmo projeto")

    def test_task_toggle_warns_about_dependencies_in_epic_page(self):
        e = self.epic()
        a, b = self.task("a", e), self.task("b", e)
        task_services.link(b, a, "depends")
        r = self.client.post(self.url("task_toggle", e.pk, b.pk), HTTP_HX_REQUEST="true")
        self.assertContains(r, "Concluir mesmo assim")
        b.refresh_from_db()
        self.assertEqual(b.status, "todo")
        self.client.post(self.url("task_toggle", e.pk, b.pk), {"force": "1"}, HTTP_HX_REQUEST="true")
        b.refresh_from_db()
        self.assertEqual(b.status, "done")

    def test_task_form_rejects_epic_from_another_project(self):
        fe = self.epic("fora", self.other)
        r = self.client.post(reverse("tasks:create"), {"title": "X", "project": self.proj.pk, "epic": fe.pk, "status": "todo",
                                                       "priority": 2, "recurrence": "none", "recurrence_interval": 1})
        self.assertContains(r, "mesmo projeto")
        self.assertFalse(Task.objects.filter(title="X").exists())

    def test_archive_duplicate_convert_endpoints(self):
        e = self.epic("Zeta")
        self.client.post(self.url("archive", e.pk))
        e.refresh_from_db()
        self.assertTrue(e.archived)
        self.assertNotContains(self.client.get(self.url("list")), "Zeta")
        self.assertContains(self.client.get(self.url("list") + "?arquivados=1"), "Zeta")
        self.client.post(self.url("duplicate", e.pk))
        self.assertEqual(Epic.objects.filter(project=self.proj).count(), 2)
        t = self.task("virar épico")
        r = self.client.post(self.url("convert", t.pk))
        self.assertTrue(Epic.objects.filter(name="virar épico").exists())
        self.assertEqual(self.client.post(self.url("convert", t.pk)).status_code, 404)

    def test_criteria_endpoints(self):
        e = self.epic()
        self.client.post(self.url("criterion_add", e.pk), {"text": "Doc pronta"})
        c = e.criteria.get()
        self.client.post(self.url("criterion_toggle", e.pk, c.pk))
        c.refresh_from_db()
        self.assertTrue(c.done)
        self.client.post(self.url("criterion_delete", e.pk, c.pk))
        self.assertEqual(e.criteria.count(), 0)

    def test_milestones_crud_and_validation(self):
        e = self.epic()
        r = self.client.post(self.url("milestones"), {"name": "Beta", "due_date": self.today.isoformat(), "epic": e.pk, "status": "pending"})
        m = Milestone.objects.get(name="Beta")
        self.assertEqual((m.project, m.epic, m.owner), (self.proj, e, self.a))
        self.client.post(self.url("milestone_toggle", m.pk))
        m.refresh_from_db()
        self.assertEqual(m.status, "done")
        foreign = self.epic("fora", self.other)
        self.client.post(self.url("milestones"), {"name": "Ruim", "due_date": self.today.isoformat(), "epic": foreign.pk, "status": "pending"})
        self.assertFalse(Milestone.objects.filter(name="Ruim").exists())
        self.client.post(self.url("milestone_delete", m.pk))
        self.assertEqual(Milestone.objects.count(), 0)

    def test_note_can_link_to_epic(self):
        e = self.epic()
        self.client.post(reverse("notes:create"), {"title": "Nota do épico", "body": "x", "epic": e.pk, "tags_text": ""})
        self.assertEqual(Note.objects.get(title="Nota do épico").epic_id, e.pk)
        self.assertContains(self.client.get(self.url("detail", e.pk) + "?aba=anotacoes"), "Nota do épico")


class IntegrationTests(Base):
    def test_calendar_feed_distinguishes_epics_and_milestones(self):
        e = self.epic("Entrega", due_date=self.today)
        Milestone.objects.create(owner=self.a, project=self.proj, name="Marco X", due_date=self.today)
        self.task("tarefa", due_date=self.today)
        feed = self.client.get(reverse("calendar:feed")).json()
        titles = {x["title"]: x["color"] for x in feed}
        self.assertTrue(any(t.startswith("▣ ") and "Entrega" in t for t in titles))
        self.assertIn("◆ Marco X", titles)
        self.assertEqual(len({titles[t] for t in titles if t.startswith(("▣", "◆"))}), 2)
        scoped = self.client.get(reverse("calendar:feed"), {"projeto": self.other.pk}).json()
        self.assertFalse(any(x["title"].startswith(("▣", "◆")) for x in scoped))
        self.proj.epics_enabled = False
        self.proj.save()
        self.assertFalse(any(x["title"].startswith(("▣", "◆")) for x in self.client.get(reverse("calendar:feed")).json()))

    def test_global_widget_only_when_epics_exist_and_real_numbers(self):
        self.assertNotContains(self.client.get(reverse("dashboard:home")), "Épicos e macroentregas")
        doing = svc.status_for(self.proj, C.DOING)
        self.epic("Andando", status=doing, due_date=self.today - timedelta(days=3))
        self.epic("Travado", status=svc.status_for(self.proj, C.BLOCKED))
        Milestone.objects.create(owner=self.a, project=self.proj, name="Go-live", due_date=self.today + timedelta(days=4))
        r = self.client.get(reverse("dashboard:home"))
        w = r.context["epics_widget"]
        self.assertEqual((len(w["in_progress"]), len(w["overdue"]), len(w["blocked"])), (2, 1, 1))
        self.assertContains(r, "Épicos e macroentregas")
        self.assertContains(r, "Go-live")

    def test_widget_isolated_per_user(self):
        pb = Project.objects.create(owner=self.b, name="B", type=ProjectType.objects.get(owner=self.b, name="Trabalho"))
        Epic.objects.create(owner=self.b, project=pb, name="Alheio", status=svc.status_for(pb, C.DOING))
        self.assertIsNone(self.client.get(reverse("dashboard:home")).context["epics_widget"])

    def test_project_dashboard_section(self):
        e = self.epic("Em curso", status=svc.status_for(self.proj, C.DOING))
        self.task("t", e)
        r = self.client.get(reverse("projects:detail", args=[self.proj.pk]))
        self.assertContains(r, self.url("widget"))
        r = self.client.get(self.url("widget"), HTTP_HX_REQUEST="true")
        self.assertContains(r, "Em curso")
        self.assertContains(r, "Macroentregas em andamento")
        self.proj.epics_enabled = False
        self.proj.save()
        self.assertNotContains(self.client.get(reverse("projects:detail", args=[self.proj.pk])), self.url("widget"))

    def test_task_detail_shows_epic_and_convert_button(self):
        e = self.epic()
        t = self.task("com épico", e)
        r = self.client.get(reverse("tasks:detail", args=[t.pk]))
        self.assertContains(r, e.code)
        self.assertContains(r, "Converter")

    def test_regression_tasks_without_epics_still_work(self):
        t = self.task("simples")
        self.assertEqual(self.client.get(reverse("tasks:list")).status_code, 200)
        self.client.post(reverse("tasks:toggle_done", args=[t.pk]))
        t.refresh_from_db()
        self.assertEqual(t.status, "done")
        self.assertEqual(self.client.get(reverse("tasks:kanban")).status_code, 200)
