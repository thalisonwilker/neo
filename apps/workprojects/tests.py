from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.meetings.models import Meeting
from apps.projects.models import Project, ProjectType
from apps.tasks.models import Task

from .models import WorkProject

User = get_user_model()


class WorkspaceModulesTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("w1", password="x12345678")
        self.o = User.objects.create_user("w2", password="x12345678")
        t, _ = ProjectType.objects.get_or_create(owner=self.u, name="Trabalho")
        self.ws = Project.objects.create(owner=self.u, name="Cliente", type=t)
        t2, _ = ProjectType.objects.get_or_create(owner=self.o, name="Trabalho")
        self.other = Project.objects.create(owner=self.o, name="Alheio", type=t2)
        self.client.force_login(self.u)

    def test_legacy_url_redirects(self):
        r = self.client.get(f"/projetos/{self.ws.pk}/?x=1")
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r["Location"], f"/workspaces/{self.ws.pk}/?x=1")
        self.assertEqual(self.client.get(r["Location"]).status_code, 200)

    def test_workproject_crud_and_progress(self):
        r = self.client.post(reverse("workprojects:create", args=[self.ws.pk]), {"name": "Site", "kind": "web", "status": "active", "priority": 2})
        wp = WorkProject.objects.get(name="Site")
        self.assertRedirects(r, wp.get_absolute_url())
        Task.objects.create(owner=self.u, title="a", project=self.ws, work_project=wp, status="done")
        Task.objects.create(owner=self.u, title="b", project=self.ws, work_project=wp)
        self.assertEqual(wp.progress, 50)
        self.assertContains(self.client.get(wp.get_absolute_url()), "Site")
        dup = self.client.post(reverse("workprojects:create", args=[self.ws.pk]), {"name": "site", "kind": "web", "status": "active", "priority": 2})
        self.assertContains(dup, "Já existe um projeto")
        self.client.post(reverse("workprojects:delete", args=[self.ws.pk, wp.pk]))
        self.assertFalse(WorkProject.objects.filter(pk=wp.pk).exists())
        self.assertEqual(Task.objects.filter(title="a").count(), 1)

    def test_isolation(self):
        wp = WorkProject.objects.create(owner=self.o, workspace=self.other, name="X")
        self.assertEqual(self.client.get(reverse("workprojects:list", args=[self.other.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("workprojects:detail", args=[self.ws.pk, wp.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("meetings:list", args=[self.other.pk])).status_code, 404)

    def test_task_link_must_match_workspace(self):
        from apps.tasks.forms import TaskForm
        wp = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="P")
        t2, _ = ProjectType.objects.get_or_create(owner=self.u, name="Hobby")
        ws2 = Project.objects.create(owner=self.u, name="Outro", type=t2)
        form = TaskForm({"title": "t", "project": ws2.pk, "work_project": wp.pk, "status": "todo", "priority": 2,
                         "recurrence": "none", "recurrence_interval": 1}, user=self.u)
        self.assertFalse(form.is_valid())
        self.assertIn("work_project", form.errors)

    def test_meeting_crud_calendar_and_global(self):
        start = timezone.now() + timezone.timedelta(days=1)
        r = self.client.post(reverse("meetings:create", args=[self.ws.pk]), {
            "title": "Alinhamento", "starts_at": start.strftime("%Y-%m-%dT%H:%M"), "status": "scheduled",
            "participants": "Ana\nBia", "agenda": "", "minutes": "", "decisions": "", "location": ""})
        m = Meeting.objects.get(title="Alinhamento")
        self.assertRedirects(r, m.get_absolute_url())
        self.assertEqual(m.participant_list, ["Ana", "Bia"])
        self.assertContains(self.client.get(reverse("meetings_global:list")), "Alinhamento")
        feed = self.client.get(reverse("calendar:feed"), {"projeto": self.ws.pk}).json()
        self.assertTrue(any(e["id"] == f"r{m.pk}" for e in feed))
        bad = self.client.post(reverse("meetings:create", args=[self.ws.pk]), {
            "title": "X", "starts_at": "2026-12-12T10:00", "ends_at": "2026-12-12T09:00", "status": "scheduled"})
        self.assertContains(bad, "O fim não pode ser anterior")
        self.client.post(reverse("meetings:delete", args=[self.ws.pk, m.pk]))
        self.assertFalse(Meeting.objects.filter(pk=m.pk).exists())

    def test_workspace_dashboard_counts_projects_and_finance(self):
        WorkProject.objects.create(owner=self.u, workspace=self.ws, name="A1", status="active")
        WorkProject.objects.create(owner=self.u, workspace=self.ws, name="P1", status="paused")
        WorkProject.objects.create(owner=self.u, workspace=self.ws, name="D1", status="done")
        WorkProject.objects.create(owner=self.u, workspace=self.ws, name="X1", status="active", archived=True)
        r = self.client.get(reverse("projects:detail", args=[self.ws.pk]))
        self.assertEqual({c["label"]: c["value"] for c in r.context["project_cards"]},
                         {"Ativos": 1, "Inativos": 1, "Encerrados": 1, "Arquivados": 1})
        self.assertContains(r, "A gestão financeira está desligada")
        self.ws.finance_enabled = True
        self.ws.save()
        r = self.client.get(reverse("projects:detail", args=[self.ws.pk]))
        self.assertContains(r, "Balanço (saldo)")
        self.assertIsNotNone(r.context["fin"])

    def test_archive_workproject(self):
        wp = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="Arq")
        self.client.post(reverse("workprojects:archive", args=[self.ws.pk, wp.pk]))
        wp.refresh_from_db()
        self.assertTrue(wp.archived)
        url = reverse("workprojects:list", args=[self.ws.pk])
        self.assertNotIn(wp, self.client.get(url).context["items"])
        self.assertIn(wp, self.client.get(url, {"arquivados": "1"}).context["items"])

    def test_form_fields_errors_and_cancel_link(self):
        r = self.client.get(reverse("workprojects:create", args=[self.ws.pk]))
        for name in ("name", "description", "status", "priority", "start_date", "due_date"):
            self.assertContains(r, f'name="{name}"')
        self.assertContains(r, "Criar projeto")
        wp = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="Edit")
        r = self.client.post(reverse("workprojects:update", args=[self.ws.pk, wp.pk]), {
            "name": "Edit", "kind": "web", "status": "active", "priority": 2, "start_date": "2026-12-10", "due_date": "2026-12-01"})
        self.assertContains(r, "O prazo não pode ser anterior ao início")
        self.assertContains(r, f'href="{wp.get_absolute_url()}"')

    def test_detail_counts_status_change_and_meeting_prefill(self):
        wp = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="Det",
                                        due_date=timezone.localdate() - timezone.timedelta(days=2))
        for status in ("done", "todo", "canceled"):
            Task.objects.create(owner=self.u, title=status, project=self.ws, work_project=wp, status=status)
        r = self.client.get(wp.get_absolute_url())
        self.assertEqual((r.context["task_done"], r.context["task_total"], r.context["pct"]), (1, 2, 50))
        self.assertEqual(r.context["due_hint"], "Atrasado há 2 dias")
        url = reverse("workprojects:set_status", args=[self.ws.pk, wp.pk])
        self.assertEqual(self.client.post(url, {"status": "x"}).status_code, 400)
        self.assertRedirects(self.client.post(url, {"status": "paused"}), wp.get_absolute_url())
        wp.refresh_from_db()
        self.assertEqual(wp.status, "paused")
        form = self.client.get(reverse("meetings:create", args=[self.ws.pk]), {"work_project": wp.pk}).context["form"]
        self.assertEqual(str(form["work_project"].value()), str(wp.pk))

    def test_list_tabs_search_sort_and_task_counts(self):
        url = reverse("workprojects:list", args=[self.ws.pk])
        self.assertContains(self.client.get(url), "Crie o primeiro projeto")
        a = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="Alfa", priority=1)
        b = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="Beta", priority=4, description="portal")
        d = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="Delta", status="done")
        for status in ("done", "todo", "canceled"):
            Task.objects.create(owner=self.u, title=status, project=self.ws, work_project=a, status=status)
        r = self.client.get(url, {"ordem": "prioridade"})
        self.assertEqual(r.context["items"], [b, a])
        self.assertEqual([(p.task_done, p.task_total, p.pct) for p in r.context["items"]], [(0, 0, 0), (1, 2, 50)])
        self.assertEqual([t[1] for t in r.context["tabs"]],
                         ["Em aberto (2)", "Inativos (0)", "Encerrados (1)", "Arquivados (0)"])
        self.assertEqual(self.client.get(url, {"q": "portal"}).context["items"], [b])
        self.assertEqual(self.client.get(url, {"status": "done"}).context["items"], [d])
        self.assertContains(self.client.get(url, {"q": "zzz"}), "Nenhum projeto encontrado")


class WorkProjectFormTests(TestCase):
    """Spec 007, US1: cadastro e configurações."""

    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create_user("f1", password="x12345678")
        cls.o = User.objects.create_user("f2", password="x12345678")
        t, _ = ProjectType.objects.get_or_create(owner=cls.u, name="Trabalho")
        cls.ws = Project.objects.create(owner=cls.u, name="Cliente", type=t)

    def setUp(self):
        self.client.force_login(self.u)

    def create(self, **data):
        return self.client.post(reverse("workprojects:create", args=[self.ws.pk]), data)

    def edit(self, wp, **data):
        return self.client.post(reverse("workprojects:update", args=[self.ws.pk, wp.pk]),
                                {"name": wp.name, "kind": wp.kind, **data})

    def make(self, name="P", **kw):
        return WorkProject.objects.create(owner=self.u, workspace=self.ws, name=name, **kw)

    def test_only_name_and_kind_are_required(self):
        r = self.create(summary="")
        self.assertEqual(set(r.context["form"].errors), {"name", "kind"})
        self.create(name="Meu App", kind="mobile")
        wp = WorkProject.objects.get(name="Meu App")
        self.assertEqual((wp.slug, wp.status, wp.priority, wp.icon, wp.owner), ("meu-app", "active", 2, "folder", self.u))

    def test_slug_is_unique_and_stable(self):
        a, b = self.make("Meu App"), self.make("Meu-App")
        self.assertEqual((a.slug, b.slug), ("meu-app", "meu-app-2"))
        self.edit(a, name="Outro nome")
        a.refresh_from_db()
        self.assertEqual((a.name, a.slug), ("Outro nome", "meu-app"))

    def test_full_identification_and_planning(self):
        wp = self.make()
        self.edit(wp, summary="Resumo", description="**forte** <script>x</script>", tags_text="api, web", color="#112233",
                  icon="server", favorite="on", status="blocked", priority=4, objective="Vender", risks="Prazo")
        wp.refresh_from_db()
        self.assertEqual((wp.status, wp.priority, wp.favorite, wp.objective), ("blocked", 4, True, "Vender"))
        self.assertEqual(sorted(t.name for t in wp.tags.all()), ["api", "web"])
        r = self.client.get(wp.get_absolute_url())
        self.assertContains(r, "<strong>forte</strong>")
        self.assertNotContains(r, "<script>x</script>")
        r = self.client.get(reverse("workprojects:objectives", args=[self.ws.pk, wp.pk]))
        self.assertContains(r, "Vender")
        self.assertContains(r, "Riscos conhecidos")

    def test_invalid_color_is_rejected(self):
        wp = self.make()
        r = self.edit(wp, color="red;x:y")
        self.assertIn("color", r.context["form"].errors)

    def test_ongoing_has_no_deadline_and_is_never_late(self):
        wp = self.make(due_date=timezone.localdate() - timezone.timedelta(days=3))
        self.assertTrue(wp.is_late)
        self.edit(wp, ongoing="on", due_date="2020-01-01")
        wp.refresh_from_db()
        self.assertIsNone(wp.due_date)
        self.assertFalse(wp.is_late)

    def test_archived_status_keeps_previous_one(self):
        wp = self.make(status="paused")
        self.edit(wp, status="archived")
        wp.refresh_from_db()
        self.assertEqual((wp.archived, wp.status, wp.status_label), (True, "paused", "Arquivado"))
        self.client.post(reverse("workprojects:archive", args=[self.ws.pk, wp.pk]))
        wp.refresh_from_db()
        self.assertEqual((wp.archived, wp.status), (False, "paused"))

    def test_new_statuses_count_as_open(self):
        idea, blocked = self.make("I", status="idea"), self.make("B", status="blocked")
        url = reverse("workprojects:list", args=[self.ws.pk])
        for query in ({}, {"grupo": "inativos"}):
            self.assertEqual(set(self.client.get(url, query).context["items"]), {idea, blocked})

    def test_favorite_toggle_and_isolation(self):
        wp = self.make()
        url = reverse("workprojects:favorite", args=[self.ws.pk, wp.pk])
        self.client.post(url)
        wp.refresh_from_db()
        self.assertTrue(wp.favorite)
        self.client.force_login(self.o)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(self.client.get(reverse("workprojects:objectives", args=[self.ws.pk, wp.pk])).status_code, 404)

    def test_quick_create_requires_kind(self):
        url = reverse("workprojects:quick", args=[self.ws.pk])
        r = self.client.post(url, {"name": "Rápido"}, HTTP_HX_REQUEST="true")
        self.assertContains(r, 'name="kind"')
        self.assertFalse(WorkProject.objects.filter(name="Rápido").exists())
        self.client.post(url, {"name": "Rápido", "kind": "site"}, HTTP_HX_REQUEST="true")
        self.assertEqual(WorkProject.objects.get(name="Rápido").kind, "site")


class ProjectNavigationTests(TestCase):
    """Spec 007, US2: sidebar e dashboard do projeto."""

    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create_user("n1", password="x12345678")
        t, _ = ProjectType.objects.get_or_create(owner=cls.u, name="Trabalho")
        cls.ws = Project.objects.create(owner=cls.u, name="Cliente", type=t)
        cls.wp = WorkProject.objects.create(owner=cls.u, workspace=cls.ws, name="Portal")

    def setUp(self):
        self.client.force_login(self.u)

    def test_sidebar_follows_selected_project(self):
        home = reverse("projects:detail", args=[self.ws.pk])
        self.assertNotIn("project_menu", self.client.get(home).context)
        r = self.client.get(self.wp.get_absolute_url())
        self.assertTemplateUsed(r, "components/navigation/sidebar_workproject.html")
        for label in ("Objetivos", "Branches", "Gerenciador de tarefas", "Configurações do projeto", "Voltar ao workspace"):
            self.assertContains(r, label)
        self.assertIn("project_menu", self.client.get(home).context)  # a seleção é lembrada
        self.assertNotIn("project_menu", self.client.get(home + "?wp=todos").context)

    def test_project_menu_groups_and_soon_items(self):
        self.ws.epics_enabled = self.ws.finance_enabled = True
        self.ws.save()
        r = self.client.get(self.wp.get_absolute_url())
        menu = {g["label"]: [i["label"] for i in g["items"]] for g in r.context["project_menu"]}
        self.assertEqual(menu["Execução"], ["Visão geral", "Calendário", "Tarefas", "Reuniões", "Anotações"])
        self.assertEqual(menu["Git"], ["Visão geral", "Commits", "Branches", "PRs"])
        self.assertEqual(menu["Financeiro"], ["Resumo", "Receitas", "Despesas"])
        self.assertTrue(all(i["url"] is None for g in r.context["project_menu"]
                            if g["label"] in ("Git", "IA", "Integrações") for i in g["items"]))
        for route, label in (("epics:roadmap", "Roadmap"), ("finance:incomes", "Receitas")):
            r = self.client.get(reverse(route, args=[self.ws.pk]))
            self.assertEqual([i["label"] for g in r.context["project_menu"] for i in g["items"] if i["active"]], [label])

    def test_menu_respects_workspace_flags_and_archived_project(self):
        self.ws.epics_enabled = self.ws.finance_enabled = False
        self.ws.save()
        WorkProject.objects.filter(pk=self.wp.pk).update(archived=True)
        r = self.client.get(self.wp.get_absolute_url())
        labels = [i["label"] for g in r.context["project_menu"] for i in g["items"]]
        self.assertNotIn("Roadmap", labels)
        self.assertNotIn("Financeiro", labels)
        self.assertIn("Visão geral", labels)

    def test_empty_cards_are_hidden(self):
        r = self.client.get(self.wp.get_absolute_url())
        for title in ("Descrição</h2>", "Reuniões</h2>", "Próximas entregas"):
            self.assertNotContains(r, title)
        Task.objects.create(owner=self.u, title="Entregar", project=self.ws, work_project=self.wp,
                            due_date=timezone.localdate())
        self.assertContains(self.client.get(self.wp.get_absolute_url()), "Próximas entregas")

    def test_switching_project_keeps_objectives_page(self):
        from .context import switch_url
        other = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="App")
        url = switch_url(self.ws, reverse("workprojects:objectives", args=[self.ws.pk, self.wp.pk]), other.pk)
        self.assertEqual(url.split("?")[0], reverse("workprojects:objectives", args=[self.ws.pk, other.pk]))


class ProjectSectionsTests(TestCase):
    """Spec 007, FR-027: cadastro em passos com repositórios, domínios, infraestrutura e orçamento."""

    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create_user("s1", password="x12345678")
        t, _ = ProjectType.objects.get_or_create(owner=cls.u, name="Trabalho")
        cls.ws = Project.objects.create(owner=cls.u, name="Cliente", type=t)

    def setUp(self):
        self.client.force_login(self.u)

    def rows(self, prefix, *rows, initial=0):
        data = {f"{prefix}-TOTAL_FORMS": len(rows), f"{prefix}-INITIAL_FORMS": initial}
        for i, row in enumerate(rows):
            data.update({f"{prefix}-{i}-{k}": v for k, v in row.items()})
        return data

    def create_url(self):
        return reverse("workprojects:create", args=[self.ws.pk])

    def edit_url(self, wp):
        return reverse("workprojects:update", args=[self.ws.pk, wp.pk])

    def test_create_with_every_section(self):
        r = self.client.post(self.create_url(), {
            "name": "Portal", "kind": "web", "task_provider": "trello", "task_ref": "abc", "stack": "Django, PostgreSQL",
            "budget_initial": "100", "budget_max": "500",
            **self.rows("repositories", {"url": "https://github.com/acme/portal", "provider": "github"}, {}),
            **self.rows("domains", {"domain": "acme.com", "renewal_date": "2027-01-10"}),
            **self.rows("resources", {"kind": "Servidor", "status": "active"}, {"status": "active"})})
        wp = WorkProject.objects.get(name="Portal")
        self.assertRedirects(r, wp.get_absolute_url())
        self.assertEqual([(x.name, x.owner) for x in wp.repositories.all()], [("github.com/acme/portal", self.u)])
        self.assertEqual(wp.domains.get().name, "acme.com")
        self.assertEqual(wp.resources.count(), 1)  # linha em branco é ignorada
        self.assertEqual((wp.task_provider, wp.stack_list, wp.budget_max), ("trello", ["Django", "PostgreSQL"], 500))
        page = self.client.get(wp.get_absolute_url())
        for text in ("github.com/acme/portal", "acme.com", "PostgreSQL", "Trello", "Orçamento"):
            self.assertContains(page, text)

    def test_form_has_all_sections(self):
        r = self.client.get(self.create_url())
        for title in ("Identificação", "Planejamento", "Gestão de tarefas", "Repositórios Git", "Domínios e URLs",
                      "Infraestrutura", "Financeiro", "Documentação"):
            self.assertContains(r, f"{title}</h3>")

    def test_secrets_and_budget_are_refused_and_nothing_is_saved(self):
        for extra in (self.rows("repositories", {"url": "https://user:senha@github.com/a/b"}),
                      self.rows("resources", {"description": "ghp_" + "a" * 30, "status": "active"}),
                      {"budget_initial": "10", "budget_max": "5"}):
            r = self.client.post(self.create_url(), {"name": "X", "kind": "web", **extra})
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, "Revise os campos destacados")
        self.assertFalse(WorkProject.objects.filter(name="X").exists())

    def test_primary_switches_and_partial_post_keeps_items(self):
        wp = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="P")
        a = wp.repositories.create(owner=self.u, name="a", is_primary=True)
        b = wp.repositories.create(owner=self.u, name="b")
        base = {"name": "P", "kind": "web"}
        self.client.post(self.edit_url(wp), base)
        self.assertEqual(wp.repositories.count(), 2)

        def post(*rows):
            return self.client.post(self.edit_url(wp), {**base, **self.rows("repositories", *rows, initial=2)})

        row_a, row_b = {"id": a.pk, "name": "a"}, {"id": b.pk, "name": "b"}
        post({**row_a, "is_primary": "on"}, {**row_b, "is_primary": "on"})
        self.assertEqual(list(wp.repositories.filter(is_primary=True)), [b])
        post(row_a, {**row_b, "is_primary": "on", "DELETE": "on"})
        self.assertEqual([x.name for x in wp.repositories.all()], ["a"])

    def test_cannot_change_item_of_another_project(self):
        wp = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="P")
        other = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="Q")
        item = other.domains.create(owner=self.u, name="alheio")
        self.client.post(self.edit_url(wp), {"name": "P", "kind": "web",
                                             **self.rows("domains", {"id": item.pk, "name": "hack"}, initial=1)})
        item.refresh_from_db()
        self.assertEqual((item.name, item.project), ("alheio", other))

    def test_budget_tracking_alerts_without_blocking(self):
        from apps.finance import services as svc
        from apps.finance.models import FinancialTransaction as Tx, Kind
        self.ws.finance_enabled = True
        self.ws.save()
        wp = WorkProject.objects.create(owner=self.u, workspace=self.ws, name="Orc", budget_max=100)

        def pay(kind, amount):
            tx = Tx(owner=self.u, project=self.ws, work_project=wp, kind=kind, title="m", planned_amount=amount)
            svc.save_transaction(tx, self.u)
            svc.settle(tx, self.u, amount)

        pay(Kind.INCOME, 50)
        pay(Kind.CONTRIBUTION, 30)
        pay(Kind.EXPENSE, 40)
        f = svc.project_finance(self.u, wp)
        self.assertEqual((f["income"], f["expense"], f["invested"], f["available"], f["pct"], f["reached"]),
                         (50, 40, 30, 60, 40, False))
        pay(Kind.EXPENSE, 60)
        page = self.client.get(wp.get_absolute_url())
        self.assertContains(page, "atingiram o orçamento máximo")
        pay(Kind.EXPENSE, 1)  # não bloqueia
        for url in (wp.get_absolute_url(), reverse("finance:dashboard", args=[self.ws.pk]) + f"?wp={wp.pk}"):
            self.assertContains(self.client.get(url), "ultrapassaram o orçamento máximo")
        self.ws.finance_enabled = False
        self.ws.save()
        self.assertContains(self.client.get(wp.get_absolute_url()), "módulo financeiro está desligado")

    def test_lifecycle_and_task_config(self):
        r = self.client.get(self.create_url())
        self.assertContains(r, "Ciclo de vida")
        self.assertContains(r, "Prazo definido")
        self.client.post(self.create_url(), {"name": "C", "kind": "web", "ongoing": "True", "due_date": "2027-01-01",
                                             "task_provider": "", "task_url": "https://trello.com/b/x"})
        wp = WorkProject.objects.get(name="C")
        self.assertEqual((wp.ongoing, wp.due_date, wp.task_url), (True, None, ""))
        self.client.post(self.edit_url(wp), {"name": "C", "kind": "web", "ongoing": "False", "task_provider": "ocara"})
        wp.refresh_from_db()
        self.assertEqual((wp.ongoing, wp.task_provider), (False, "ocara"))
