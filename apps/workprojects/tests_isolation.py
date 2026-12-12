"""Spec 007, fases 5 e 6: cada item do menu do projeto mostra só os dados do projeto selecionado."""
from django.urls import reverse
from django.utils import timezone

from apps.calendar_app.models import Event
from apps.epics import services as epic_services
from apps.epics.models import Epic, Milestone
from apps.finance.models import FinancialTransaction as Tx
from apps.notes.models import Note
from apps.tasks.models import Task

from .context import switch_url
from .tests_context import ContextBase


class IsolationTests(ContextBase):
    def setUp(self):
        super().setUp()
        self.ws.finance_enabled = self.ws.epics_enabled = True
        self.ws.save()
        today, now = timezone.localdate(), timezone.now() + timezone.timedelta(hours=1)
        self.epics = {}
        for tag, project in (("alfa", self.p1), ("beta", self.p2), ("solto", None)):
            epic = Epic.objects.create(owner=self.a, project=self.ws, work_project=project, name=f"E-{tag}", due_date=today,
                                       status=epic_services.default_status(self.ws))
            self.epics[tag] = epic
            Milestone.objects.create(owner=self.a, project=self.ws, work_project=project, name=f"M-{tag}", due_date=today)
            Note.objects.create(owner=self.a, project=self.ws, work_project=project, title=f"N-{tag}")
            Event.objects.create(owner=self.a, project=self.ws, work_project=project, title=f"V-{tag}", start=now)
            for kind, letter in (("income", "I"), ("expense", "D")):
                Tx.objects.create(owner=self.a, project=self.ws, work_project=project, kind=kind, title=f"{letter}-{tag}",
                                  planned_amount=10, due_date=today, competence_date=today)

    def page(self, route, project, *args):
        response = self.client.get(reverse(route, args=[self.ws.pk, *args]), {"wp": project.pk if project else "todos"})
        self.assertEqual(response.status_code, 200)
        return response

    def assertOnly(self, response, prefix, tag="alfa"):
        # só o conteúdo: o sino de notificações do topo é global de propósito
        body = response.content.decode()
        body = body[body.index("<main"):body.index("</main>")]
        self.assertIn(f"{prefix}-{tag}", body)
        for other in {"alfa", "beta", "solto"} - {tag}:
            self.assertNotIn(f"{prefix}-{other}", body)

    def test_every_menu_page_shows_only_the_selected_project(self):
        for route, prefix in (("epics:list", "E"), ("epics:roadmap", "E"), ("epics:milestones", "M"),
                              ("dashboard:project_notes", "N"), ("finance:incomes", "I"), ("finance:expenses", "D"),
                              ("finance:dashboard", "D"), ("finance:payables", "D"), ("finance:receivables", "I")):
            with self.subTest(route=route):
                self.assertOnly(self.page(route, self.p1), prefix)
                self.assertOnly(self.page(route, self.p2), prefix, "beta")

    def test_without_selection_the_whole_workspace_is_listed(self):
        response = self.page("epics:list", None)
        for tag in ("alfa", "beta", "solto"):
            self.assertContains(response, f"E-{tag}")

    def test_calendar_feed_and_finance_totals_follow_the_project(self):
        feed = self.client.get(reverse("calendar:feed"), {"projeto": self.ws.pk, "wp": self.p1.pk,
                                                          "start": "2000-01-01T00:00:00Z", "end": "2100-01-01T00:00:00Z"})
        titles = " ".join(item["title"] for item in feed.json())
        for prefix in "EMVID":
            self.assertIn(f"{prefix}-alfa", titles)
        for tag in ("beta", "solto"):
            self.assertNotIn(tag, titles)
        indicators = self.page("finance:dashboard", self.p1).context["ind"]
        self.assertEqual((indicators["receivable"], indicators["payable"]), (10, 10))

    def test_new_records_start_in_the_selected_project(self):
        self.client.get(self.p1.get_absolute_url())
        for url in (reverse("epics:create", args=[self.ws.pk]), reverse("epics:milestones", args=[self.ws.pk]),
                    reverse("finance:tx_create", args=[self.ws.pk]),
                    reverse("notes:create") + f"?projeto={self.ws.pk}",
                    reverse("calendar:create") + f"?projeto={self.ws.pk}&work_project={self.p1.pk}"):
            with self.subTest(url=url):
                value = self.client.get(url).context["form"]["work_project"].value()
                self.assertEqual(str(value), str(self.p1.pk))

    def test_epic_keeps_tasks_in_its_project(self):
        task = Task.objects.create(owner=self.a, project=self.ws, title="x", epic=self.epics["alfa"])
        self.assertEqual(task.work_project, self.p1)
        data = {"name": "E-alfa", "work_project": self.p2.pk, "priority": 2, "status": self.epics["alfa"].status_id,
                "color": "#A78BFA", "icon": "stack-2"}
        response = self.client.post(reverse("epics:update", args=[self.ws.pk, self.epics["alfa"].pk]), data)
        self.assertEqual(response.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.work_project, self.p2)

    def test_form_rejects_a_project_from_another_workspace(self):
        for project in (self.elsewhere, self.foreign):
            data = {"name": "Novo", "work_project": project.pk, "priority": 2, "color": "#A78BFA", "icon": "stack-2",
                    "status": epic_services.default_status(self.ws).pk}
            response = self.client.post(reverse("epics:create", args=[self.ws.pk]), data)
            self.assertIn("work_project", response.context["form"].errors)

    def test_switching_project_leaves_records_of_the_previous_one(self):
        url = switch_url(self.ws, self.epics["alfa"].get_absolute_url(), self.p2.pk)
        self.assertEqual(url, f"{reverse('epics:list', args=[self.ws.pk])}?wp={self.p2.pk}")
