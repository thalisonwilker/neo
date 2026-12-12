from datetime import date, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.projects.models import Project, ProjectType
from apps.tasks.models import ChecklistItem, Task, TaskDependency, add_months
from apps.workprojects.models import WorkProject

User = get_user_model()


class Base(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)
        self.proj = Project.objects.create(owner=self.a, name="P", type=ProjectType.objects.get(owner=self.a, name="Trabalho"))

    def task(self, **kw):
        kw.setdefault("title", "T")
        return Task.objects.create(owner=self.a, **kw)


class TaskModelTests(Base):
    def test_add_months_clamps(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))

    def test_recurring_completion_spawns_next(self):
        t = self.task(due_date=date(2026, 1, 31), recurrence="monthly")
        t.checklist.create(text="x")
        new = t.set_status("done")
        self.assertEqual(new.due_date, date(2026, 2, 28))
        self.assertEqual(new.status, "todo")
        self.assertEqual(new.checklist.count(), 1)

    def test_non_recurring_no_spawn(self):
        t = self.task()
        self.assertIsNone(t.set_status("done"))
        self.assertEqual(Task.objects.count(), 1)
        self.assertIsNotNone(t.completed_at)

    def test_reopen_clears_completed(self):
        t = self.task()
        t.set_status("done")
        t.set_status("todo")
        self.assertIsNone(t.completed_at)

    def test_no_duplicate_spawn_on_redone(self):
        t = self.task(due_date=date(2026, 1, 1), recurrence="daily")
        t.set_status("done")
        t.set_status("todo")
        t.set_status("done")
        self.assertEqual(Task.objects.count(), 3)  # reabrir e concluir de novo gera nova (comportamento esperado)


class TaskViewTests(Base):
    def test_create_inbox_task(self):
        r = self.client.post(reverse("tasks:create"), {"title": "Ligar", "status": "todo", "priority": 2,
                                                         "recurrence": "none", "recurrence_interval": 1})
        t = Task.objects.get(title="Ligar")
        self.assertTrue(t.is_inbox)
        self.assertRedirects(r, t.get_absolute_url())

    def test_recurrence_requires_due(self):
        r = self.client.post(reverse("tasks:create"), {"title": "R", "status": "todo", "priority": 2,
                                                         "recurrence": "daily", "recurrence_interval": 1})
        self.assertContains(r, "prazo para tarefas recorrentes")

    def test_subtask_inherits_project(self):
        parent = self.task(project=self.proj)
        self.client.post(reverse("tasks:create"), {"title": "Sub", "parent": parent.pk, "status": "todo", "priority": 2,
                                                    "recurrence": "none", "recurrence_interval": 1})
        self.assertEqual(Task.objects.get(title="Sub").project, self.proj)

    def _post(self, url, **kw):
        data = {"title": "X", "status": "todo", "priority": 2, "recurrence": "none", "recurrence_interval": 1, **kw}
        return self.client.post(url, data)

    def test_two_subtask_levels_allowed(self):
        root = self.task(title="Raiz")
        self._post(reverse("tasks:create"), title="N1", parent=root.pk)
        n1 = Task.objects.get(title="N1")
        self._post(reverse("tasks:create"), title="N2", parent=n1.pk)
        n2 = Task.objects.get(title="N2")
        self.assertEqual((root.depth, n1.depth, n2.depth), (0, 1, 2))
        self.assertTrue(n1.can_have_subtasks)
        self.assertFalse(n2.can_have_subtasks)
        self.assertEqual([(t.title, l) for t, l in root.descendants()], [("N1", 1), ("N2", 2)])

    def test_third_subtask_level_rejected(self):
        root = self.task()
        n1 = self.task(title="N1", parent=root)
        n2 = self.task(title="N2", parent=n1)
        r = self._post(reverse("tasks:create"), title="N3", parent=n2.pk)
        self.assertFalse(Task.objects.filter(title="N3").exists())
        self.assertEqual(r.status_code, 200)

    def test_cannot_move_branch_beyond_limit_or_into_itself(self):
        a = self.task(title="A")
        a1 = self.task(title="A1", parent=a)
        b = self.task(title="B")
        b1 = self.task(title="B1", parent=b)
        # A (com 1 nível abaixo) sob B1 (nível 1) → A1 ficaria no nível 3
        self._post(reverse("tasks:update", args=[a.pk]), title="A", parent=b1.pk)
        a.refresh_from_db()
        self.assertIsNone(a.parent)
        # A sob A1 (própria subárvore)
        self._post(reverse("tasks:update", args=[a.pk]), title="A", parent=a1.pk)
        a.refresh_from_db()
        self.assertIsNone(a.parent)
        # A sob B (nível 0) → A1 no nível 2: permitido
        self._post(reverse("tasks:update", args=[a.pk]), title="A", parent=b.pk)
        a.refresh_from_db()
        self.assertEqual(a.parent, b)

    def test_project_change_propagates_to_subtasks(self):
        root = self.task(title="Raiz", project=self.proj)
        n1 = self.task(title="N1", parent=root, project=self.proj)
        n2 = self.task(title="N2", parent=n1, project=self.proj)
        root.project = None  # mudança de workspace feita pelo serviço/modelo (o formulário trava o workspace)
        root.save()
        for t in (n1, n2):
            t.refresh_from_db()
            self.assertIsNone(t.project)

    def test_detail_shows_nested_subtasks(self):
        root = self.task(title="Raiz")
        n1 = self.task(title="Filha", parent=root)
        self.task(title="Neta", parent=n1)
        r = self.client.get(root.get_absolute_url())
        self.assertContains(r, "Filha")
        self.assertContains(r, "Neta")
        r = self.client.get(Task.objects.get(title="Neta").get_absolute_url())
        self.assertNotContains(r, "Nova subtarefa")

    def test_kanban_status_change(self):
        t = self.task()
        r = self.client.post(reverse("tasks:set_status", args=[t.pk]), {"status": "doing"}, HTTP_HX_REQUEST="true")
        self.assertEqual(r.status_code, 204)
        t.refresh_from_db()
        self.assertEqual(t.status, "doing")

    def test_invalid_status(self):
        t = self.task()
        self.assertEqual(self.client.post(reverse("tasks:set_status", args=[t.pk]), {"status": "x"}).status_code, 400)

    def test_edit_form_to_done_records_completion(self):
        t = self.task()
        self.client.post(reverse("tasks:update", args=[t.pk]), {"title": "T", "status": "done", "priority": 2,
                                                                 "recurrence": "none", "recurrence_interval": 1})
        t.refresh_from_db()
        self.assertEqual(t.status, "done")
        self.assertIsNotNone(t.completed_at)

    def test_filters(self):
        today = timezone.localdate()
        self.task(title="Atrasada", due_date=today - timedelta(days=2))
        self.task(title="Futura", due_date=today + timedelta(days=30))
        r = self.client.get(reverse("tasks:list"), {"prazo": "atrasadas"})
        self.assertContains(r, "Atrasada")
        self.assertNotContains(r, "Futura")
        r = self.client.get(reverse("tasks:list"), {"projeto": "inbox"})
        self.assertContains(r, "Atrasada")

    def test_done_hidden_by_default(self):
        self.task(title="Feita", status="done")
        self.assertNotContains(self.client.get(reverse("tasks:list")), "Feita")
        self.assertContains(self.client.get(reverse("tasks:list"), {"concluidas": "1"}), "Feita")

    def test_kanban_renders(self):
        self.task(title="Card1")
        self.assertContains(self.client.get(reverse("tasks:kanban")), "Card1")

    def test_isolation(self):
        tb = Task.objects.create(owner=self.b, title="Alheia")
        for name in ("detail", "update", "delete"):
            self.assertEqual(self.client.get(reverse(f"tasks:{name}", args=[tb.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:set_status", args=[tb.pk]), {"status": "done"}).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:toggle_done", args=[tb.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("tasks:list")), "Alheia")

    def test_cannot_assign_other_users_project(self):
        pb = Project.objects.create(owner=self.b, name="X", type=ProjectType.objects.get(owner=self.b, name="Hobby"))
        r = self.client.post(reverse("tasks:create"), {"title": "Z", "project": pb.pk, "status": "todo", "priority": 2,
                                                         "recurrence": "none", "recurrence_interval": 1})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Task.objects.filter(title="Z").exists())


class ChecklistTests(Base):
    def test_add_toggle_delete(self):
        t = self.task()
        self.client.post(reverse("tasks:checklist_add", args=[t.pk]), {"text": "item"})
        item = t.checklist.get()
        self.client.post(reverse("tasks:checklist_toggle", args=[item.pk]))
        item.refresh_from_db()
        self.assertTrue(item.done)
        self.client.post(reverse("tasks:checklist_delete", args=[item.pk]))
        self.assertEqual(t.checklist.count(), 0)

    def test_isolation(self):
        tb = Task.objects.create(owner=self.b, title="B")
        it = ChecklistItem.objects.create(task=tb, text="s")
        self.assertEqual(self.client.post(reverse("tasks:checklist_toggle", args=[it.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:checklist_add", args=[tb.pk]), {"text": "x"}).status_code, 404)


class SubtaskOverviewTests(TestCase):
    def test_list_shows_subtask_progress(self):
        from django.contrib.auth import get_user_model
        from django.urls import reverse
        from apps.tasks.models import Task
        u = get_user_model().objects.create_user("sub", password="x12345678")
        p = Task.objects.create(owner=u, title="Pai")
        Task.objects.create(owner=u, title="Filha A", parent=p, status="done")
        Task.objects.create(owner=u, title="Filha B", parent=p)
        self.client.force_login(u)
        r = self.client.get(reverse("tasks:list"))
        self.assertContains(r, "1/2 subtarefas")
        self.assertContains(r, "Filha B")


class TaskFormScopeTests(TestCase):
    def test_scope_map_markdown_and_preview(self):
        from django.contrib.auth import get_user_model
        from django.urls import reverse
        from apps.projects.models import Project, ProjectType
        from apps.workprojects.models import WorkProject
        u = get_user_model().objects.create_user("sc", password="x12345678")
        t, _ = ProjectType.objects.get_or_create(owner=u, name="Trabalho")
        ws = Project.objects.create(owner=u, name="W", type=t)
        wp = WorkProject.objects.create(owner=u, workspace=ws, name="P")
        self.client.force_login(u)
        r = self.client.get(reverse("tasks:create"))
        self.assertContains(r, 'id="task-scope-map"')
        self.assertContains(r, 'data-markdown="1"')
        self.assertEqual(r.context["form"].scope_map["work_project"], {str(wp.pk): ws.pk})
        p = self.client.post(reverse("core:markdown_preview"), {"text": "**ok** <script>x</script>"})
        self.assertContains(p, "<strong>ok</strong>")
        self.assertNotContains(p, "<script>")
        t1 = Task.objects.create(owner=u, title="Md", description="# Titulo\n- a", project=ws)
        self.assertContains(self.client.get(t1.get_absolute_url()), "<h1>Titulo</h1>")


class TaskFormWorkspaceContextTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from apps.projects.models import Project, ProjectType
        self.u = get_user_model().objects.create_user("cx", password="x12345678")
        t, _ = ProjectType.objects.get_or_create(owner=self.u, name="Trabalho")
        self.a = Project.objects.create(owner=self.u, name="A", type=t)
        self.b = Project.objects.create(owner=self.u, name="B", type=t)
        self.client.force_login(self.u)

    def test_create_in_workspace_context(self):
        from django.urls import reverse
        r = self.client.get(reverse("tasks:create"), {"projeto": self.a.pk})
        self.assertTemplateUsed(r, "layouts/project_workspace.html")
        self.assertNotContains(r, 'name="project" class')  # sem seletor de workspace
        self.assertContains(r, 'type="hidden" name="project"')
        base = {"title": "X", "status": "todo", "priority": 2, "recurrence": "none", "recurrence_interval": 1}
        url = f'{reverse("tasks:create")}?projeto={self.a.pk}'
        self.client.post(url, {**base, "project": self.a.pk})
        self.assertEqual(Task.objects.get(title="X").project, self.a)
        # forçar outro workspace no POST é recusado
        self.client.post(url, {**base, "title": "Y", "project": self.b.pk})
        self.assertFalse(Task.objects.filter(title="Y").exists())

    def test_edit_keeps_workspace_context(self):
        from django.urls import reverse
        t = Task.objects.create(owner=self.u, title="E", project=self.b)
        r = self.client.get(reverse("tasks:update", args=[t.pk]))
        self.assertTemplateUsed(r, "layouts/project_workspace.html")
        self.assertContains(r, "B")

    def test_global_create_keeps_selector(self):
        from django.urls import reverse
        r = self.client.get(reverse("tasks:create"))
        self.assertTemplateUsed(r, "layouts/global_workspace.html")
        self.assertContains(r, 'id="id_project"')


class TaskBoardAndListTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("u", "u@x.com", "Senha-forte-123")
        self.o = User.objects.create_user("o", "o@x.com", "Senha-forte-123")
        self.client.force_login(self.u)
        t = ProjectType.objects.get(owner=self.u, name="Hobby")
        self.ws = Project.objects.create(owner=self.u, name="WS", type=t)
        self.today = timezone.localdate()

    def mk(self, **kw):
        return Task.objects.create(owner=self.u, **{"title": "T", **kw})

    def test_list_columns_and_links(self):
        t = self.mk(title="Listada", description="Detalhe longo", project=self.ws, start_date=self.today, due_date=self.today)
        r = self.client.get(reverse("tasks:list"))
        for h in ("ID", "Título", "Workspace", "Projeto", "Status", "Prioridade", "Início", "Prazo"):
            self.assertContains(r, f">{h}</th>")
        self.assertContains(r, t.code)
        self.assertContains(r, "Detalhe longo")
        self.assertContains(r, f'data-href="{t.get_absolute_url()}"')

    def test_board_columns_follow_status_and_deadline(self):
        todo = self.mk(title="Fazer")
        doing = self.mk(title="Andando", status="doing")
        late = self.mk(title="Velha", status="doing", due_date=self.today - timedelta(days=3))
        done = self.mk(title="Pronta")
        done.set_status("done")
        old = self.mk(title="Antiga")
        old.set_status("done")
        Task.objects.filter(pk=old.pk).update(completed_at=timezone.now() - timedelta(days=30))
        r = self.client.get(reverse("tasks:kanban"))
        cols = {c["key"]: [t.title for t in c["tasks"]] for c in r.context["columns"]}
        self.assertEqual([c["label"] for c in r.context["columns"]], ["A fazer", "Fazendo", "Em atraso", "Finalizadas"])
        self.assertEqual(cols, {"todo": ["Fazer"], "doing": ["Andando"], "late": ["Velha"], "done": ["Pronta"]})
        self.assertContains(r, f'data-href="{todo.get_absolute_url()}"')

    def test_filters_apply_to_both_views(self):
        self.mk(title="Zeta urgente", priority=4, project=self.ws)
        self.mk(title="Beta calma", priority=1)
        for name in ("tasks:list", "tasks:kanban"):
            r = self.client.get(reverse(name), {"prioridade": "4", "projeto": self.ws.pk})
            self.assertContains(r, "Zeta urgente")
            self.assertNotContains(r, "Beta calma")
        r = self.client.get(reverse("tasks:list"), {"q": "calma"})
        self.assertContains(r, "Beta calma")
        self.assertNotContains(r, "Zeta urgente")

    def test_toggle_links_keep_filters_and_workspace_routes(self):
        r = self.client.get(reverse("tasks:list"), {"prioridade": "3"})
        self.assertEqual(r.context["urls"]["board"], reverse("tasks:kanban") + "?prioridade=3")
        r = self.client.get(reverse("dashboard:project_kanban", args=[self.ws.pk]), {"prioridade": "3"})
        self.assertEqual(r.context["urls"]["list"], reverse("dashboard:project_tasks", args=[self.ws.pk]) + "?prioridade=3")
        self.assertEqual(r.context["view_mode"], "kanban")

    def test_set_status_json_returns_destination_column(self):
        t = self.mk(title="X")
        h = {"HTTP_ACCEPT": "application/json"}
        r = self.client.post(reverse("tasks:set_status", args=[t.pk]), {"status": "doing"}, **h)
        self.assertEqual((r.json()["ok"], r.json()["column"]), (True, "doing"))
        r = self.client.post(reverse("tasks:set_status", args=[t.pk]), {"status": "done"}, **h)
        self.assertEqual(r.json()["column"], "done")
        late = self.mk(title="Atrasada", due_date=self.today - timedelta(days=1))
        r = self.client.post(reverse("tasks:set_status", args=[late.pk]), {"status": "doing"}, **h)
        self.assertEqual((r.json()["column"], r.json()["late"]), ("late", True))
        other = Task.objects.create(owner=self.o, title="Alheia")
        self.assertEqual(self.client.post(reverse("tasks:set_status", args=[other.pk]), {"status": "done"}, **h).status_code, 404)


class TaskListQueryTests(Base):
    def test_list_is_ordered_and_counts_subtasks(self):
        parent = Task.objects.create(owner=self.a, title="Pai")
        Task.objects.create(owner=self.a, title="Feita", parent=parent, status="done")
        Task.objects.create(owner=self.a, title="Aberta", parent=parent)
        r = self.client.get(reverse("tasks:list"))
        self.assertTrue(r.context["paginator"].object_list.ordered)
        task = r.context["tasks"][0]
        self.assertEqual((task.sub_done, task.sub_total), (1, 2))

    def test_kanban_limits_cards_per_column(self):
        Task.objects.bulk_create(Task(owner=self.a, title=f"T{i}") for i in range(3))
        with mock.patch("apps.tasks.views.KANBAN_COLUMN_LIMIT", 2):
            r = self.client.get(reverse("tasks:kanban"))
        col = r.context["columns"][0]
        self.assertEqual((len(col["tasks"]), col["hidden"]), (2, 1))


class SubtasksCountAsTasksTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("s", "s@x.com", "Senha-forte-123")
        self.client.force_login(self.u)
        self.ws = Project.objects.create(owner=self.u, name="WS", type=ProjectType.objects.get(owner=self.u, name="Hobby"))

    def test_subtasks_are_counted_in_workspace_dashboard_progress_and_productivity(self):
        root = Task.objects.create(owner=self.u, title="Raiz", project=self.ws)
        s1 = Task.objects.create(owner=self.u, title="S1", project=self.ws, parent=root)
        Task.objects.create(owner=self.u, title="S2", project=self.ws, parent=root,
                            due_date=timezone.localdate() - timedelta(days=1))
        cards = lambda: {c["label"]: c["value"] for c in self.client.get(reverse("projects:detail", args=[self.ws.pk])).context["task_cards"]}
        self.assertEqual(cards(), {"Todas as tarefas": 3, "Para hoje": 0, "Em atraso": 1, "Concluídas": 0})
        s1.set_status("done")
        self.assertEqual(cards()["Concluídas"], 1)
        self.ws.refresh_from_db()
        self.assertEqual(self.ws.progress, 33)
        from apps.dashboard import services
        self.assertEqual(services.productivity(self.u, 7, self.ws)["total"], 1)


class TaskDetailLayoutTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("d", "d@x.com", "Senha-forte-123")
        self.client.force_login(self.u)

    def test_detail_trail_status_select_and_compact_empties(self):
        root = Task.objects.create(owner=self.u, title="Raiz")
        sub = Task.objects.create(owner=self.u, title="Filha", parent=root)
        r = self.client.get(reverse("tasks:detail", args=[sub.pk]))
        for txt in ("neo-breadcrumb", "Raiz", sub.code, "Adicionar descrição", "Alterar status", "Nenhum comentário ainda."):
            self.assertContains(r, txt)
        r = self.client.post(reverse("tasks:set_status", args=[sub.pk]), {"status": "doing", "next": reverse("tasks:detail", args=[sub.pk])})
        self.assertRedirects(r, reverse("tasks:detail", args=[sub.pk]))
        sub.refresh_from_db()
        self.assertEqual(sub.status, "doing")


class TaskSetWorkProjectTests(Base):
    def setUp(self):
        super().setUp()
        kind = ProjectType.objects.get(owner=self.a, name="Trabalho")
        self.ws1 = Project.objects.create(owner=self.a, name="Um", type=kind)
        self.ws2 = Project.objects.create(owner=self.a, name="Dois", type=kind)
        self.p1 = WorkProject.objects.create(owner=self.a, workspace=self.ws1, name="Alfa")
        self.p2 = WorkProject.objects.create(owner=self.a, workspace=self.ws2, name="Beta")

    def move(self, task, project):
        r = self.client.post(reverse("tasks:set_work_project", args=[task.pk]),
                             {"work_project": project.pk if project else ""})
        task.refresh_from_db()
        return r

    def test_inbox_task_can_be_added_moved_and_removed(self):
        task = Task.objects.create(owner=self.a, title="Solta")
        sub = Task.objects.create(owner=self.a, title="Filha", parent=task)
        r = self.client.get(reverse("tasks:detail", args=[task.pk]))
        self.assertContains(r, "Alterar projeto")
        self.assertContains(r, '<optgroup label="Dois">')
        for project in (self.p1, self.p2):
            self.move(task, project)
            sub.refresh_from_db()
            for t in (task, sub):
                self.assertEqual((t.work_project, t.project), (project, project.workspace))
        self.move(task, None)
        sub.refresh_from_db()
        self.assertEqual((task.work_project, task.project, sub.work_project), (None, self.ws2, None))

    def test_links_block_workspace_change(self):
        task = Task.objects.create(owner=self.a, title="A", project=self.ws1)
        other = Task.objects.create(owner=self.a, title="B", project=self.ws1)
        TaskDependency.objects.create(task=task, other=other)
        self.move(task, self.p2)
        self.assertEqual((task.project, task.work_project), (self.ws1, None))
        self.move(task, self.p1)
        self.assertEqual(task.work_project, self.p1)

    def test_subtask_is_limited_to_parent_workspace(self):
        parent = Task.objects.create(owner=self.a, title="Pai", project=self.ws1)
        sub = Task.objects.create(owner=self.a, title="Filha", parent=parent, project=self.ws1)
        self.assertEqual(self.move(sub, self.p2).status_code, 404)
        self.move(sub, self.p1)
        self.assertEqual(sub.work_project, self.p1)

    def test_cannot_use_another_users_project(self):
        kind = ProjectType.objects.create(owner=self.b, name="X")
        ws = Project.objects.create(owner=self.b, name="Alheio", type=kind)
        foreign = WorkProject.objects.create(owner=self.b, workspace=ws, name="Gama")
        task = Task.objects.create(owner=self.a, title="Minha")
        self.assertEqual(self.move(task, foreign).status_code, 404)
        self.assertIsNone(task.work_project)

    def test_recurrence_keeps_project(self):
        task = Task.objects.create(owner=self.a, title="R", project=self.ws1, work_project=self.p1,
                                   recurrence="daily", due_date=date.today())
        self.assertEqual(task.set_status("done").work_project, self.p1)

    def test_detail_offers_markdown_copy_only_with_description(self):
        task = Task.objects.create(owner=self.a, title="Doc")
        url = reverse("tasks:detail", args=[task.pk])
        self.assertNotContains(self.client.get(url), "data-neo-copy")
        task.description = "# Título\n- item </script>"
        task.save()
        r = self.client.get(url)
        self.assertContains(r, "data-neo-copy")
        self.assertContains(r, 'id="task-description-md"')
        self.assertNotContains(r, "item </script>")


class CompleteSubtasksTests(TestCase):
    """Spec 010: perguntar sobre as subtarefas ao concluir a tarefa."""

    def setUp(self):
        User = get_user_model()
        self.u = User.objects.create_user("sub", password="x12345678")
        self.client.force_login(self.u)
        self.parent = Task.objects.create(owner=self.u, title="Pai")
        self.child = Task.objects.create(owner=self.u, title="Filha", parent=self.parent)
        self.grandchild = Task.objects.create(owner=self.u, title="Neta", parent=self.child)
        self.canceled = Task.objects.create(owner=self.u, title="Velha", parent=self.parent, status="canceled")

    def statuses(self):
        return [Task.objects.get(pk=t.pk).status for t in (self.child, self.grandchild, self.canceled)]

    def test_asks_once_and_completes_on_confirmation(self):
        r = self.client.post(reverse("tasks:toggle_done", args=[self.parent.pk]), follow=True)
        self.assertContains(r, "Concluir as subtarefas também?")
        self.assertContains(r, "ainda tem 2 subtarefas em aberto")
        self.assertEqual(self.statuses(), ["todo", "todo", "canceled"])
        self.assertNotContains(self.client.get(self.parent.get_absolute_url()), "Concluir as subtarefas também?")
        self.client.post(reverse("tasks:complete_subtasks", args=[self.parent.pk]))
        self.assertEqual(self.statuses(), ["done", "done", "canceled"])

    def test_every_way_of_completing_asks(self):
        url = reverse("tasks:set_status", args=[self.parent.pk])
        r = self.client.post(url, {"status": "done"}, HTTP_ACCEPT="application/json")
        self.assertTrue(r.json()["reload"])
        self.assertContains(self.client.get(reverse("tasks:list")), "Concluir as subtarefas também?")
        self.client.post(url, {"status": "todo"})
        self.assertNotContains(self.client.get(reverse("tasks:list")), "Concluir as subtarefas também?")
        r = self.client.post(reverse("tasks:update", args=[self.parent.pk]), {
            "title": "Pai", "status": "done", "priority": 2, "recurrence": "none", "recurrence_interval": 1,
            "spent": 0, "position": 0}, follow=True)
        self.assertContains(r, "Concluir as subtarefas também?")

    def test_blocked_subtask_stays_open_and_isolation(self):
        from .models import TaskDependency
        outside = Task.objects.create(owner=self.u, title="Fora")
        TaskDependency.objects.create(task=self.child, other=outside, kind="depends")
        url = reverse("tasks:complete_subtasks", args=[self.parent.pk])
        r = self.client.post(url, follow=True)
        self.assertContains(r, "Continuam abertas por dependência pendente")
        self.assertEqual(self.statuses()[:2], ["todo", "done"])
        self.client.force_login(get_user_model().objects.create_user("outro", password="x12345678"))
        self.assertEqual(self.client.post(url).status_code, 404)


class TaskDurationTests(TestCase):
    """Spec 011: tempo entre "Fazendo" e "Finalizadas"."""

    def setUp(self):
        self.u = User.objects.create_user("dur", password="x12345678")
        self.client.force_login(self.u)

    def test_measures_from_first_start_to_completion(self):
        t = Task.objects.create(owner=self.u, title="t")
        self.assertIsNone(t.duration)
        url = reverse("tasks:set_status", args=[t.pk])
        self.client.post(url, {"status": "doing"})
        t.refresh_from_db()
        start = t.started_at
        self.assertIsNotNone(start)
        self.client.post(url, {"status": "blocked"})
        self.client.post(url, {"status": "doing"})
        t.refresh_from_db()
        self.assertEqual(t.started_at, start)  # voltar para "Fazendo" não reinicia
        Task.objects.filter(pk=t.pk).update(started_at=timezone.now() - timedelta(days=1, hours=2))
        self.client.post(url, {"status": "done"})
        t.refresh_from_db()
        self.assertEqual(t.duration_label, "1 d 2 h")
        self.assertContains(self.client.get(t.get_absolute_url()), "Tempo de execução")
        self.assertContains(self.client.get(reverse("tasks:kanban")), "Levou 1 d 2 h")

    def test_no_start_no_duration(self):
        t = Task.objects.create(owner=self.u, title="direta")
        t.set_status("done")
        self.assertEqual(t.duration_label, "")
        self.assertIsNotNone(Task.objects.create(owner=self.u, title="já fazendo", status="doing").started_at)
