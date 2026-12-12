"""Spec 007, FR-021 a FR-026: Roadmap em formato Gantt (linha do tempo, níveis, isolamento e conformidade)."""
import re
from datetime import date, timedelta
from pathlib import Path

from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from apps.core import timeline
from apps.tasks.models import Task
from apps.workprojects.models import WorkProject
from apps.workprojects.tests_context import ContextBase

from . import services as svc
from .models import Epic, Milestone

ROOT = Path(__file__).resolve().parents[2]
TODAY = date(2026, 11, 15)


def build(*items, zoom="month"):
    return timeline.build(list(items), zoom, today=TODAY)


class TimelineTests(SimpleTestCase):
    def test_bar_is_proportional_to_the_dates_and_due_date_is_inclusive(self):
        road = build(timeline.item("project", "A", start=date(2026, 11, 1), end=date(2026, 11, 30), pct=62))
        row, span = road["rows"][0], (road["end"] - road["start"]).days
        self.assertEqual((road["start"], road["cols"]), (date(2026, 11, 1), 6))
        self.assertEqual((row["shape"], row["left"]), ("bar", 0))
        self.assertAlmostEqual(row["width"], 30 * 100 / span)
        self.assertAlmostEqual(road["today_left"], 14 * 100 / span)
        self.assertEqual([h["label"] for h in road["header"]][:3], ["nov/26", "dez/26", "jan/27"])
        self.assertEqual(row["summary"], "62% concluído")

    def test_range_covers_every_date_and_is_limited(self):
        road = build(timeline.item("epic", "Longo", start=date(2026, 6, 10), end=date(2027, 9, 5)))
        self.assertEqual((road["start"], road["end"]), (date(2026, 6, 1), date(2027, 10, 1)))
        huge = build(timeline.item("epic", "Antigo", start=date(2015, 1, 1), end=date(2015, 2, 1)),
                     timeline.item("epic", "Distante", start=date(2040, 1, 1), end=date(2040, 2, 1)))
        self.assertEqual(huge["cols"], timeline.ZOOMS["month"][2])
        self.assertTrue(huge["start"] <= TODAY < huge["end"])
        self.assertEqual([r["shape"] for r in huge["rows"]], ["outside", "outside"])

    def test_no_deadline_is_invented(self):
        road = build(
            timeline.item("project", "Contínuo", start=date(2026, 10, 1), end=date(2026, 10, 5), ongoing=True, pct=10),
            timeline.item("project", "Contínuo sem início", ongoing=True, pct=0),
            timeline.item("epic", "Só início", start=date(2026, 11, 20)),
            timeline.item("epic", "Só prazo", end=date(2026, 12, 20)),
            timeline.item("epic", "Nada"),
        )
        rows = {r["name"]: r for r in road["rows"]}
        self.assertEqual(rows["Contínuo"]["shape"], "open")
        self.assertIsNone(rows["Contínuo"]["end"])
        self.assertAlmostEqual(rows["Contínuo"]["left"] + rows["Contínuo"]["width"], 100)
        self.assertEqual(rows["Contínuo sem início"]["shape"], "none")
        self.assertEqual((rows["Só início"]["shape"], rows["Só início"]["dates_text"]), ("point", "Início 20/11/2026 · sem prazo"))
        self.assertEqual((rows["Só prazo"]["shape"], rows["Só prazo"]["dates_text"]), ("point", "Prazo 20/12/2026 · sem início"))
        self.assertEqual((rows["Nada"]["shape"], rows["Nada"]["summary"]), ("none", "sem tarefas"))
        self.assertEqual(road["rows"][-1]["name"], "Nada")  # sem data por último

    def test_invalid_zoom_falls_back_to_months(self):
        self.assertEqual(build(zoom="x")["zoom"], "month")


class RoadmapViewTests(ContextBase):
    def setUp(self):
        super().setUp()
        self.ws.epics_enabled = True
        self.ws.save()
        self.today = timezone.localdate()
        WorkProject.objects.filter(pk=self.p1.pk).update(start_date=self.today - timedelta(days=30),
                                                         due_date=self.today + timedelta(days=30))
        WorkProject.objects.filter(pk=self.p2.pk).update(start_date=self.today - timedelta(days=90), ongoing=True)
        Task.objects.filter(title="T-alfa").update(status="done")
        Task.objects.create(owner=self.a, title="T-alfa-2", project=self.ws, work_project=self.p1)
        status = svc.default_status(self.ws)
        self.epic = Epic.objects.create(owner=self.a, project=self.ws, work_project=self.p1, name="Epico-alfa",
                                        status=status, start_date=self.today - timedelta(days=20),
                                        due_date=self.today - timedelta(days=2))
        Epic.objects.create(owner=self.a, project=self.ws, work_project=self.p2, name="Epico-beta", status=status)
        Epic.objects.create(owner=self.a, project=self.ws, name="Epico-solto", status=status)
        Milestone.objects.create(owner=self.a, project=self.ws, work_project=self.p1, name="Marco-alfa", due_date=self.today)
        Milestone.objects.create(owner=self.a, project=self.ws, work_project=self.p2, name="Marco-beta", due_date=self.today)
        Task.objects.create(owner=self.a, title="do épico", project=self.ws, work_project=self.p1, epic=self.epic)

    def road(self, wp="todos", **params):
        response = self.client.get(self.url("epics:roadmap"), {"wp": wp, **params})
        self.assertEqual(response.status_code, 200)
        return response, {r["name"]: r for r in response.context["road"]["rows"]}

    def test_workspace_lists_only_its_own_projects_with_their_progress(self):
        response, rows = self.road()
        self.assertEqual(set(rows), {"Alfa", "Beta"})  # sem arquivados, de outro workspace ou de outro dono
        self.assertEqual(rows["Alfa"]["pct"], WorkProject.objects.get(pk=self.p1.pk).progress)
        self.assertEqual((rows["Alfa"]["shape"], rows["Beta"]["shape"]), ("bar", "open"))
        self.assertFalse(rows["Beta"]["late"])
        self.assertEqual((response.context["loose_epics"], response.context["loose_milestones"]), (1, 0))
        self.assertNotContains(response, 'name="prioridade"')
        self.assertContains(response, "Novo projeto")

    def test_project_lists_only_its_epics_and_milestones(self):
        response, rows = self.road(self.p1.pk)
        self.assertEqual(set(rows), {"Epico-alfa", "Marco-alfa"})
        self.assertEqual(rows["Epico-alfa"]["pct"], svc.annotate([self.epic])[0].stats["pct"])
        self.assertTrue(rows["Epico-alfa"]["late"])
        self.assertContains(response, "Atrasado")
        self.assertContains(response, 'name="prioridade"')

    def test_context_is_remembered_and_foreign_ids_are_ignored(self):
        self.road(self.p1.pk)
        response = self.client.get(self.url("epics:roadmap"))
        self.assertEqual(response.context["road_level"], "epics")
        for wp in (self.foreign.pk, self.elsewhere.pk, self.archived.pk, "abc"):
            _, rows = self.road(wp)
            self.assertEqual(set(rows), {"Alfa", "Beta"}, wp)
        self.assertEqual(self.client.get(self.url("epics:roadmap", self.foreign_ws)).status_code, 404)

    def test_empty_states(self):
        WorkProject.objects.filter(workspace=self.ws).update(archived=True)
        self.assertContains(self.road()[0], "Nenhum projeto neste workspace ainda.")
        WorkProject.objects.filter(pk=self.p1.pk).update(archived=False)
        Epic.objects.all().delete()
        Milestone.objects.all().delete()
        self.assertContains(self.road(self.p1.pk)[0], "Nenhum épico ou marco para exibir neste projeto.")

    def test_accessibility_and_layout(self):
        response, _ = self.road(zoom="week")
        self.assertTemplateUsed(response, "components/charts/roadmap_gantt.html")
        self.assertContains(response, 'role="region" aria-label="Roadmap dos projetos" tabindex="0"')
        self.assertContains(response, ">Hoje</span>")
        self.assertContains(response, "Evolução contínua desde")
        self.assertContains(response, 'aria-current="true"')

    def test_gallery_shows_the_component(self):
        self.a.is_staff = True
        self.a.save()
        self.assertContains(self.client.get(reverse("core:design_system")), "data-neo-gantt")


class RoadmapStyleTests(SimpleTestCase):
    def test_gantt_uses_only_neo_tokens(self):
        css = (ROOT / "static/neo/css/components.css").read_text()
        rules = css[css.index("/* ===== Roadmap (Gantt)"):css.index("/* ===== Financeiro")]
        self.assertEqual(set(re.findall(r"var\(--(?!neo-|gantt-|cols|c\))[\w-]+", rules)), set())
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,6}\b|rgba?\(|box-shadow|text-shadow|gradient|font-family", rules))

    def test_template_has_no_static_style_or_user_colors(self):
        text = (ROOT / "templates/components/charts/roadmap_gantt.html").read_text()
        for style in re.findall(r'style="([^"]*)"', text):
            self.assertIn("{{", style)
        self.assertNotIn("color", text)
