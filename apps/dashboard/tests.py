from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.calendar_app.models import Event
from apps.core.models import log_activity
from apps.goals.models import Goal
from apps.notes.models import Note
from apps.projects.models import Project, ProjectType
from apps.tasks.models import Task

User = get_user_model()


class DashboardTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)

    def test_home_shows_own_data_only(self):
        Task.objects.create(owner=self.a, title="Minha de hoje", due_date=timezone.localdate())
        Task.objects.create(owner=self.b, title="Alheia de hoje", due_date=timezone.localdate())
        Note.objects.create(owner=self.a, title="Minha nota")
        Note.objects.create(owner=self.b, title="Nota alheia")
        r = self.client.get(reverse("dashboard:home"))
        self.assertContains(r, "Minha de hoje")
        self.assertContains(r, "Minha nota")
        self.assertNotContains(r, "Nota alheia")
        self.assertNotContains(r, "Alheia de hoje")

    def test_filters_do_not_break(self):
        self.assertEqual(self.client.get(reverse("dashboard:home"), {"periodo": "7", "tipo": "99999"}).status_code, 200)

    def test_search(self):
        Task.objects.create(owner=self.a, title="Comprar café")
        Task.objects.create(owner=self.b, title="Comprar chá")
        r = self.client.get(reverse("core:search"), {"q": "Comprar"})
        self.assertContains(r, "café")
        self.assertNotContains(r, "chá")


class RedesignTests(TestCase):
    """Dashboard global, HTMX, workspace contextual e registro de módulos."""

    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123", first_name="Ana")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)
        self.type = ProjectType.objects.get(owner=self.a, name="Trabalho")
        self.proj = Project.objects.create(owner=self.a, name="Site Ariramba", type=self.type)
        self.today = timezone.localdate()

    def task(self, **kw):
        kw.setdefault("title", "T")
        return Task.objects.create(owner=self.a, **kw)

    # ---- dashboard global ----
    def test_home_layout_and_greeting(self):
        r = self.client.get(reverse("dashboard:home"))
        self.assertContains(r, "Olá, Ana!")
        self.assertContains(r, "Reuniões")
        self.assertNotContains(r, "Criar novo")
        self.assertTemplateUsed(r, "layouts/global_workspace.html")
        self.assertTemplateNotUsed(r, "components/navigation/sidebar_project.html")

    def test_four_metrics_with_links(self):
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual([m["key"] for m in r.context["metrics"]], ["projects", "today", "overdue", "done"])
        self.assertEqual(r.context["metrics"][0]["value"], 1)
        self.assertContains(r, "?prazo=hoje")
        self.assertContains(r, "?prazo=atrasadas")

    def test_comparison_only_with_base(self):
        r = self.client.get(reverse("dashboard:home"))
        self.assertTrue(all(m["compare"] is None or m["key"] == "projects" for m in r.context["metrics"]))
        self.task(title="ontem", due_date=self.today - timedelta(days=1))
        self.task(title="h1", due_date=self.today)
        self.task(title="h2", due_date=self.today)
        today_metric = self.client.get(reverse("dashboard:home")).context["metrics"][1]
        self.assertEqual(today_metric["value"], 2)
        self.assertEqual(today_metric["compare"]["value"], 1)

    def test_areas_in_sidebar_show_active_counts(self):
        r = self.client.get(reverse("dashboard:home"))
        area = next(a for a in r.context["nav_areas"] if a.pk == self.type.pk)
        self.assertEqual(area.active_count, 1)

    def test_sidebar_lists_only_used_or_custom_areas(self):
        ProjectType.objects.create(owner=self.a, name="Minha área")
        names = [a.name for a in self.client.get(reverse("dashboard:home")).context["nav_areas"]]
        self.assertEqual(sorted(names), ["Minha área", "Trabalho"])

    def test_focus_toggle_htmx_updates_indicators_and_isolated(self):
        t = self.task(title="Definir layout", due_date=self.today, priority=3, project=self.proj)
        other = Task.objects.create(owner=self.b, title="Alheia")
        r = self.client.post(reverse("dashboard:toggle_task", args=[t.pk]), HTTP_HX_REQUEST="true")
        self.assertEqual(r.status_code, 200)
        t.refresh_from_db()
        self.assertEqual(t.status, "done")
        self.assertContains(r, 'id="focus-card"')
        self.assertContains(r, 'hx-swap-oob="true"')  # indicadores e projetos
        self.assertContains(r, "checked")
        self.assertEqual(r["HX-Trigger"], "neo:tasks-changed")
        self.assertEqual(self.client.post(reverse("dashboard:toggle_task", args=[other.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("dashboard:toggle_task", args=[t.pk])).status_code, 405)

    def test_focus_shows_done_today_struck(self):
        t = self.task(title="Feita", due_date=self.today)
        t.set_status("done")
        r = self.client.get(reverse("dashboard:home"))
        self.assertContains(r, "is-done")

    def test_projects_progress_real_without_n_plus_one(self):
        for i in range(4):
            p = Project.objects.create(owner=self.a, name=f"P{i}", type=self.type)
            Task.objects.create(owner=self.a, title="x", project=p, status="done")
            Task.objects.create(owner=self.a, title="y", project=p)
        self.client.get(reverse("dashboard:home"))  # aquece
        with CaptureQueriesContext(connection) as few:
            r = self.client.get(reverse("dashboard:home"))
        for i in range(4, 8):
            p = Project.objects.create(owner=self.a, name=f"P{i}", type=self.type)
            Task.objects.create(owner=self.a, title="x", project=p, status="done")
        with CaptureQueriesContext(connection) as more:
            self.client.get(reverse("dashboard:home"))
        self.assertLessEqual(len(more), len(few) + 1)
        self.assertEqual(r.context["projects_progress"][0].pct, 50)

    def test_week_partial_events_and_isolation(self):
        start = timezone.make_aware(timezone.datetime.combine(self.today, timezone.datetime.min.time())) + timedelta(hours=16)
        Event.objects.create(owner=self.a, title="Planejamento", start=start, end=start + timedelta(hours=1), project=self.proj)
        Event.objects.create(owner=self.b, title="Reunião alheia", start=start)
        r = self.client.get(reverse("dashboard:week"), HTTP_HX_REQUEST="true")
        self.assertContains(r, "Planejamento")
        self.assertContains(r, "Site Ariramba")
        self.assertNotContains(r, "Reunião alheia")
        nxt = self.client.get(reverse("dashboard:week"), {"start": (self.today + timedelta(days=7)).isoformat()})
        self.assertNotContains(nxt, "Planejamento")
        self.assertContains(nxt, "Nenhum compromisso")
        self.assertEqual(self.client.get(reverse("dashboard:week"), {"start": "lixo"}).status_code, 200)
        pb = Project.objects.create(owner=self.b, name="B", type=ProjectType.objects.get(owner=self.b, name="Trabalho"))
        self.assertEqual(self.client.get(reverse("dashboard:week"), {"projeto": pb.pk}).status_code, 404)

    def test_productivity_json(self):
        t = self.task(title="Feita")
        t.set_status("done")
        self.task(title="Alheia")
        Task.objects.create(owner=self.b, title="b", status="done", completed_at=timezone.now())
        d = self.client.get(reverse("dashboard:productivity")).json()
        self.assertEqual(len(d["values"]), 7)
        self.assertEqual(d["values"][-1], 1)
        self.assertEqual(len(self.client.get(reverse("dashboard:productivity"), {"dias": "30"}).json()["values"]), 30)
        self.assertEqual(len(self.client.get(reverse("dashboard:productivity"), {"dias": "999"}).json()["values"]), 7)

    def test_notes_pinned_and_activities(self):
        Note.objects.create(owner=self.a, title="Fixa", favorite=True)
        self.client.post(reverse("notes:create"), {"title": "Nova nota", "body": "x", "tags_text": ""})
        r = self.client.get(reverse("dashboard:home"))
        self.assertContains(r, "Fixada")
        self.assertContains(r, "Anotação “Nova nota” criada.")

    def test_theme_and_assets(self):
        r = self.client.get(reverse("dashboard:home"))
        self.assertContains(r, 'data-bs-theme="dark"')
        self.assertContains(r, "neo/css/tokens.css")
        css = open("static/neo/css/themes.css").read() + open("static/neo/css/tokens.css").read()
        for token in ("#0F172A", "#111827", "#162131", "#293548", "#3B82F6", "#F1F5F9", "#94A3B8"):
            self.assertIn(token, css)

    # ---- workspace do projeto ----
    def test_project_workspace_replaces_global_sidebar(self):
        r = self.client.get(reverse("projects:detail", args=[self.proj.pk]))
        self.assertTemplateUsed(r, "layouts/project_workspace.html")
        self.assertTemplateUsed(r, "components/navigation/sidebar_project.html")
        self.assertTemplateNotUsed(r, "components/navigation/sidebar_global.html")
        self.assertNotContains(r, "Minhas áreas")
        self.assertContains(r, 'title="Início"')
        self.assertContains(r, 'title="Configurações"')
        labels = [m["label"] for m in r.context["ws_modules"]]
        self.assertEqual(labels, ["Visão geral", "Roadmap", "Macroentregas", "Tarefas", "Reuniões", "Projetos", "Kanban", "Calendário", "Anotações", "Metas", "Atividades"])

    def test_project_pages_use_contextual_layout_and_scope(self):
        other = Project.objects.create(owner=self.a, name="Outro", type=self.type)
        self.task(title="Do projeto", project=self.proj)
        self.task(title="De outro", project=other)
        for name in ("project_tasks", "project_kanban", "project_calendar", "project_notes", "project_goals", "project_activities"):
            r = self.client.get(reverse(f"dashboard:{name}", args=[self.proj.pk]))
            self.assertEqual(r.status_code, 200, name)
            self.assertTemplateUsed(r, "components/navigation/sidebar_project.html")
        r = self.client.get(reverse("dashboard:project_tasks", args=[self.proj.pk]))
        self.assertContains(r, "Do projeto")
        self.assertNotContains(r, "De outro")
        r = self.client.get(reverse("dashboard:project_kanban", args=[self.proj.pk]))
        self.assertContains(r, "Do projeto")
        self.assertNotContains(r, "De outro")

    def test_project_pages_isolated_between_users(self):
        pb = Project.objects.create(owner=self.b, name="B", type=ProjectType.objects.get(owner=self.b, name="Trabalho"))
        for name in ("project_tasks", "project_kanban", "project_calendar", "project_notes", "project_goals", "project_activities"):
            self.assertEqual(self.client.get(reverse(f"dashboard:{name}", args=[pb.pk])).status_code, 404, name)
        self.assertEqual(self.client.get(reverse("projects:detail", args=[pb.pk])).status_code, 404)

    def test_project_goals_and_calendar_feed_filter(self):
        g1 = Goal.objects.create(owner=self.a, title="Meta do projeto")
        g1.projects.add(self.proj)
        Goal.objects.create(owner=self.a, title="Meta solta")
        r = self.client.get(reverse("dashboard:project_goals", args=[self.proj.pk]))
        self.assertContains(r, "Meta do projeto")
        self.assertNotContains(r, "Meta solta")
        self.task(title="No projeto", project=self.proj, due_date=self.today)
        self.task(title="Fora", due_date=self.today)
        feed = self.client.get(reverse("calendar:feed"), {"projeto": self.proj.pk}).json()
        titles = [e["title"] for e in feed]
        self.assertIn("No projeto", titles)
        self.assertNotIn("Fora", titles)

    def test_project_dashboard_content(self):
        self.task(title="Aberta", project=self.proj, priority=4)
        done = self.task(title="Fechada", project=self.proj)
        done.set_status("done")
        r = self.client.get(reverse("projects:detail", args=[self.proj.pk]))
        self.assertEqual(r.context["pct"], 50)
        cards = {c["label"]: c["value"] for c in r.context["task_cards"]}
        self.assertEqual(cards, {"Todas as tarefas": 2, "Para hoje": 0, "Em atraso": 0, "Concluídas": 1})
        self.assertEqual([c["label"] for c in r.context["project_cards"]], ["Ativos", "Inativos", "Encerrados", "Arquivados"])
        for section in ("Tarefas", "Projetos", "Entregas", "Produtividade", "Financeiro"):
            self.assertContains(r, f">{section}</h2>")
        self.assertContains(r, "Commits")
        self.assertContains(r, "Início:")

    def test_inbox_counter_and_notifications(self):
        self.task(title="Solta")
        self.task(title="Vencida", due_date=self.today - timedelta(days=2))
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.context["nav_inbox_count"], 2)
        self.assertEqual(r.context["nav_overdue_count"], 1)
        self.assertContains(r, "Vencida")
        self.assertContains(r, "neo-badge-dot")

    def test_login_page_still_renders_without_workspace(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("accounts:login")).status_code, 200)

    def test_goal_reached_logs_activity(self):
        g = Goal.objects.create(owner=self.a, title="Correr")
        self.client.post(reverse("goals:update", args=[g.pk]), {"title": "Correr", "status": "done", "current_value": 0})
        from apps.core.models import Activity
        self.assertTrue(Activity.objects.filter(owner=self.a, description__contains="atingida").exists())

    def test_event_created_logs_activity(self):
        self.client.post(reverse("calendar:create"), {"title": "Reunião", "start": "2026-12-12T10:00", "end": "2026-12-12T11:00"})
        from apps.core.models import Activity
        self.assertTrue(Activity.objects.filter(owner=self.a, description__contains="cadastrado").exists())


class HomeConsolidationTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("hc", password="x12345678")
        self.client.force_login(self.u)

    def test_global_menu_is_flat(self):
        r = self.client.get(reverse("dashboard:home"))
        for label in ("Dashboard", "Calendário", "Tarefas", "Reuniões", "Anotações", "Relatórios", "Configurações"):
            self.assertContains(r, f'<span class="neo-label">{label}</span>')
        self.assertNotContains(r, "data-ws-group")
        self.assertContains(r, 'id="goals-card"')

    def test_work_project_renders_grouped_menu(self):
        t, _ = ProjectType.objects.get_or_create(owner=self.u, name="Trabalho")
        p = Project.objects.create(owner=self.u, name="Cliente X", type=t, finance_enabled=True, epics_enabled=True)
        r = self.client.get(reverse("projects:detail", args=[p.pk]))
        labels = [i["label"] for i in r.context["ws_menu"]]
        self.assertEqual(labels, ["Visão geral", "Projetos", "Tarefas", "Calendário", "Reuniões", "Financeiro", "Anotações"])
        lst = self.client.get(reverse("workprojects:list", args=[p.pk]))
        self.assertContains(lst, 'aria-label="Visões de projetos"')
        self.assertContains(self.client.get(reverse("meetings:list", args=[p.pk])), "neo-nav-group")
        p.finance_enabled = p.epics_enabled = False
        p.save()
        r = self.client.get(reverse("workprojects:list", args=[p.pk]))
        self.assertNotIn("Financeiro", [i["label"] for i in r.context["ws_menu"]])
        self.assertNotIn("ws_views", r.context)
        t2, _ = ProjectType.objects.get_or_create(owner=self.u, name="Hobby")
        p2 = Project.objects.create(owner=self.u, name="Violão", type=t2)
        self.assertContains(self.client.get(reverse("projects:detail", args=[p2.pk])), "neo-nav-group")
