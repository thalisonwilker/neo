"""Spec 006: contexto de projeto no cabeçalho do workspace."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.epics import services as epic_services
from apps.epics.models import Epic
from apps.meetings.models import Meeting
from apps.projects.models import Project, ProjectType
from apps.tasks.models import Task

from .context import switch_url
from .models import WorkProject


class ContextBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        U = get_user_model()
        cls.a = U.objects.create_user("ctx-a", password="x12345678")
        cls.b = U.objects.create_user("ctx-b", password="x12345678")

        def workspace(user, name):
            kind, _ = ProjectType.objects.get_or_create(owner=user, name="Trabalho")
            return Project.objects.create(owner=user, name=name, type=kind)

        cls.ws, cls.other_ws, cls.foreign_ws = workspace(cls.a, "Um"), workspace(cls.a, "Dois"), workspace(cls.b, "Alheio")

        def wp(ws, name, **kw):
            return WorkProject.objects.create(owner=ws.owner, workspace=ws, name=name, **kw)

        cls.p1, cls.p2 = wp(cls.ws, "Alfa"), wp(cls.ws, "Beta", status="planned")
        cls.archived = wp(cls.ws, "Arquivado", archived=True)
        cls.elsewhere = wp(cls.other_ws, "Gama")
        cls.foreign = wp(cls.foreign_ws, "Delta")
        today = timezone.localdate()
        for title, project in (("T-alfa", cls.p1), ("T-beta", cls.p2), ("T-solta", None)):
            Task.objects.create(owner=cls.a, title=title, project=cls.ws, work_project=project, due_date=today)
        Task.objects.create(owner=cls.a, title="T-outro-ws", project=cls.other_ws, work_project=cls.elsewhere)
        for title, project in (("R-alfa", cls.p1), ("R-beta", cls.p2)):
            Meeting.objects.create(owner=cls.a, workspace=cls.ws, work_project=project, title=title,
                                   starts_at=timezone.now() + timezone.timedelta(days=1))

    def setUp(self):
        self.client.force_login(self.a)

    def url(self, name, ws=None, *args):
        return reverse(name, args=[(ws or self.ws).pk, *args])

    def tasks(self, query="", name="dashboard:project_tasks"):
        r = self.client.get(self.url(name) + query)
        self.assertEqual(r.status_code, 200)
        return r, sorted(t.title for t in r.context["tasks"])


class SelectionTests(ContextBase):
    def test_filters_tasks_kanban_and_all_includes_unassigned(self):
        for name in ("dashboard:project_tasks", "dashboard:project_kanban"):
            self.assertEqual(self.tasks(f"?wp={self.p1.pk}", name)[1], ["T-alfa"])
            self.assertEqual(self.tasks("?wp=todos", name)[1], ["T-alfa", "T-beta", "T-solta"])

    def test_selection_is_remembered_per_workspace_and_url_wins(self):
        self.tasks(f"?wp={self.p1.pk}")
        self.assertEqual(self.tasks()[1], ["T-alfa"])
        self.assertEqual(self.tasks(f"?wp={self.p2.pk}")[1], ["T-beta"])
        r = self.client.get(self.url("dashboard:project_tasks", self.other_ws))
        self.assertIsNone(r.context["wp_current"])
        self.assertEqual(self.tasks()[1], ["T-beta"])
        self.tasks("?wp=todos")
        self.assertEqual(len(self.tasks()[1]), 3)

    def test_invalid_projects_fall_back_to_all(self):
        for value in (self.archived.pk, self.elsewhere.pk, self.foreign.pk, 999999, "abc"):
            r, titles = self.tasks(f"?wp={value}")
            self.assertIsNone(r.context["wp_current"], value)
            self.assertEqual(len(titles), 3, value)

    def test_archived_or_deleted_selection_is_dropped(self):
        for action in (lambda p: WorkProject.objects.filter(pk=p.pk).update(archived=True), lambda p: p.delete()):
            project = WorkProject.objects.create(owner=self.a, workspace=self.ws, name="Temporário")
            self.tasks(f"?wp={project.pk}")
            action(project)
            self.assertIsNone(self.tasks()[0].context["wp_current"])
            WorkProject.objects.filter(name="Temporário").delete()

    def test_selector_lists_only_open_projects_of_workspace(self):
        r, _ = self.tasks()
        self.assertEqual([o["project"].name for o in r.context["wp_options"]], ["Alfa", "Beta"])
        self.assertContains(r, "Todos os projetos")
        self.assertContains(r, "data-neo-filter-input")

    def test_foreign_workspace_is_404(self):
        for name in ("dashboard:project_tasks", "workprojects:quick", "meetings:list"):
            self.assertEqual(self.client.get(self.url(name, self.foreign_ws)).status_code, 404, name)

    def test_no_selector_outside_workspace(self):
        r = self.client.get(reverse("tasks:list"))
        self.assertNotContains(r, "data-neo-project")

    def test_header_has_selector_with_new_project_and_no_create_menu(self):
        r, _ = self.tasks()
        self.assertContains(r, "data-neo-project", count=1)
        self.assertContains(r, self.url("workprojects:quick"))
        self.assertNotContains(r, "Criar novo")

    def test_redundant_filter_removed_and_context_preserved(self):
        r, _ = self.tasks(f"?wp={self.p1.pk}&q=T")
        self.assertNotContains(r, 'aria-label="Projeto"')
        self.assertContains(r, f'<input type="hidden" name="wp" value="{self.p1.pk}">', html=True)
        self.assertContains(r, "Projeto: Alfa")
        self.assertEqual(r.context["urls"]["clear"], self.url("dashboard:project_tasks") + f"?wp={self.p1.pk}")
        self.assertIn(f"wp={self.p1.pk}", r.context["urls"]["board"])
        self.assertContains(r, f'{self.url("meetings:list")}?wp={self.p1.pk}')

    def test_switch_url(self):
        ws, p = self.ws, self.p2.pk
        self.assertEqual(switch_url(ws, self.url("dashboard:project_tasks") + "?status=done&page=2&wp=9", p),
                         self.url("dashboard:project_tasks") + f"?status=done&wp={p}")
        self.assertEqual(switch_url(ws, self.url("workprojects:detail", None, self.p1.pk), p),
                         self.url("workprojects:detail", None, p) + f"?wp={p}")
        meeting = Meeting.objects.get(title="R-alfa")
        self.assertEqual(switch_url(ws, self.url("meetings:detail", None, meeting.pk), "todos"),
                         self.url("meetings:list") + "?wp=todos")

    def test_project_detail_sets_context(self):
        self.client.get(self.url("workprojects:detail", None, self.p2.pk))
        self.assertEqual(self.tasks()[1], ["T-beta"])


class PendingCountTests(ContextBase):
    def test_project_menu_shows_pending_tasks_of_the_project(self):
        for status in ("todo", "done", "canceled"):
            Task.objects.create(owner=self.a, title=f"C-{status}", project=self.ws, work_project=self.p1, status=status)
        self.client.force_login(self.a)
        r = self.client.get(self.p1.get_absolute_url())
        items = {i["label"]: i for g in r.context["project_menu"] for i in g["items"]}
        self.assertEqual(items["Tarefas"]["count"], 2)  # T-alfa e C-todo
        self.assertContains(r, '<span class="neo-count">2</span>')


class ModuleTests(ContextBase):
    def test_meetings_filtered(self):
        r = self.client.get(self.url("meetings:list") + f"?wp={self.p1.pk}")
        self.assertEqual([m.title for m in r.context["upcoming"]], ["R-alfa"])

    def test_dashboard_stats_filtered_and_scope_note(self):
        r = self.client.get(self.url("projects:detail") + f"?wp={self.p1.pk}")
        self.assertEqual(r.context["stats"]["total"], 1)
        self.assertContains(r, "neo-scope-note")

    def test_workspace_wide_module_shows_note_only_with_project(self):
        url = self.url("dashboard:project_activities")
        self.assertContains(self.client.get(url + f"?wp={self.p1.pk}"), "não têm vínculo com projetos")
        self.assertNotContains(self.client.get(url + "?wp=todos"), "não têm vínculo com projetos")

    def test_calendar_feed_filters_tasks_and_meetings(self):
        r = self.client.get(reverse("calendar:feed") + f"?projeto={self.ws.pk}&wp={self.p1.pk}")
        titles = " ".join(e["title"] for e in r.json())
        self.assertIn("T-alfa", titles)
        self.assertIn("R-alfa", titles)
        self.assertNotIn("T-beta", titles)
        self.assertNotIn("R-beta", titles)


class CreationTests(ContextBase):
    def test_task_and_meeting_forms_prefill_project(self):
        self.tasks(f"?wp={self.p1.pk}")
        r = self.client.get(reverse("tasks:create") + f"?projeto={self.ws.pk}")
        self.assertEqual(r.context["form"]["work_project"].value(), self.p1.pk)
        r = self.client.get(self.url("meetings:create"))
        self.assertEqual(r.context["form"]["work_project"].value(), self.p1.pk)

    def test_subtask_follows_parent_project(self):
        self.tasks(f"?wp={self.p1.pk}")
        parent = Task.objects.get(title="T-beta")
        r = self.client.get(reverse("tasks:create") + f"?pai={parent.pk}")
        self.assertEqual(r.context["form"]["work_project"].value(), self.p2.pk)

    def test_epic_quick_task_gets_project(self):
        epic = Epic.objects.create(owner=self.a, project=self.ws, name="E", status=epic_services.default_status(self.ws))
        self.tasks(f"?wp={self.p1.pk}")
        self.client.post(reverse("epics:task_add", args=[self.ws.pk, epic.pk]), {"title": "Rápida"})
        self.assertEqual(Task.objects.get(title="Rápida").work_project, self.p1)

    def post_quick(self, **data):
        return self.client.post(self.url("workprojects:quick"), {"kind": "web", "status": "active", "priority": 2, **data},
                                HTTP_HX_REQUEST="true")

    def test_quick_create_selects_new_project_and_keeps_page(self):
        page = self.url("dashboard:project_kanban")
        r = self.post_quick(name="Novo", next=page)
        self.assertEqual(r.status_code, 204)
        project = WorkProject.objects.get(name="Novo")
        self.assertEqual((project.workspace, project.owner), (self.ws, self.a))
        self.assertEqual(r["HX-Redirect"], f"{page}?wp={project.pk}")

    def test_quick_create_validates_and_rejects_external_next(self):
        r = self.post_quick(name="Alfa", next="/")
        self.assertContains(r, "Já existe um projeto com esse nome")
        r = self.post_quick(name="Seguro", next="https://exemplo.invalid/")
        self.assertTrue(r["HX-Redirect"].startswith(self.ws.get_absolute_url()))

    def test_quick_form_partial(self):
        r = self.client.get(self.url("workprojects:quick") + "?next=/", HTTP_HX_REQUEST="true")
        self.assertContains(r, "Abrir formulário completo")
        self.assertNotContains(r, 'name="due_date"')
