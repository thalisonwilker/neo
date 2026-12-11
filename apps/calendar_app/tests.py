from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.calendar_app.models import Event
from apps.projects.models import Project, ProjectType
from apps.tasks.models import Task

User = get_user_model()


class CalendarTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)

    def test_create_event_and_validation(self):
        url = reverse("calendar:create")
        r = self.client.post(url, {"title": "X", "start": "2026-05-02T10:00", "end": "2026-05-02T09:00"})
        self.assertContains(r, "anterior")
        self.client.post(url, {"title": "X", "start": "2026-05-02T10:00", "end": "2026-05-02T11:00"})
        self.assertEqual(Event.objects.filter(owner=self.a).count(), 1)

    def test_feed_merges_sources_and_isolates(self):
        now = timezone.now()
        Event.objects.create(owner=self.a, title="Reunião", start=now)
        Event.objects.create(owner=self.b, title="Alheio", start=now)
        Task.objects.create(owner=self.a, title="Tarefa", due_date=timezone.localdate())
        Project.objects.create(owner=self.a, name="Proj", due_date=timezone.localdate(),
                               type=ProjectType.objects.get(owner=self.a, name="Hobby"))
        r = self.client.get(reverse("calendar:feed"), {"start": (now - timedelta(days=5)).isoformat(),
                                                        "end": (now + timedelta(days=5)).isoformat()})
        titles = [e["title"] for e in r.json()]
        self.assertIn("Reunião", titles)
        self.assertIn("Tarefa", titles)
        self.assertIn("Prazo: Proj", titles)
        self.assertNotIn("Alheio", titles)

    def test_isolation(self):
        e = Event.objects.create(owner=self.b, title="B", start=timezone.now())
        self.assertEqual(self.client.get(reverse("calendar:update", args=[e.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("calendar:delete", args=[e.pk])).status_code, 404)


class EventModalTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)
        t = ProjectType.objects.get(owner=self.a, name="Hobby")
        self.ws = Project.objects.create(owner=self.a, name="W1", type=t)
        self.ws2 = Project.objects.create(owner=self.a, name="W2", type=t)
        from apps.notes.models import Note
        self.Note = Note
        self.n1 = Note.objects.create(owner=self.a, title="Nota W1", project=self.ws)
        self.n2 = Note.objects.create(owner=self.a, title="Nota W2", project=self.ws2)

    def h(self, **kw):
        return {"HTTP_HX_REQUEST": "true", **kw}

    def test_modal_renders_fields_and_fixes_workspace(self):
        r = self.client.get(reverse("calendar:create"), {"projeto": self.ws.pk}, **self.h())
        self.assertTemplateUsed(r, "calendar/_event_modal.html")
        for label in ("Título", "Descrição", "Início", "Fim", "Anotações"):
            self.assertContains(r, label)
        self.assertContains(r, 'type="hidden" name="project"')
        self.assertContains(r, "Nota W1")
        self.assertNotContains(r, "Nota W2")

    def test_create_edit_delete_via_htmx(self):
        url = f'{reverse("calendar:create")}?projeto={self.ws.pk}'
        data = {"title": "Reunião", "description": "d", "start": "2026-05-02T10:00", "end": "2026-05-02T11:00",
                "project": self.ws2.pk, "notes": [self.n1.pk]}
        bad = self.client.post(url, {**data, "notes": [self.n2.pk]}, **self.h())  # anotação de outro workspace
        self.assertEqual(bad.status_code, 200)
        forged = self.client.post(url, data, **self.h())  # workspace forjado no POST é recusado
        self.assertEqual(forged.status_code, 200)
        self.assertFalse(Event.objects.exists())
        data["project"] = self.ws.pk
        r = self.client.post(url, data, **self.h())
        self.assertEqual(r.status_code, 204)
        self.assertIn("neo:calendar-changed", r.headers["HX-Trigger"])
        e = Event.objects.get(title="Reunião")
        self.assertEqual(e.project, self.ws)  # workspace forçado pelo servidor
        self.assertEqual(list(e.notes.all()), [self.n1])  # só anotações do workspace
        r = self.client.post(reverse("calendar:update", args=[e.pk]) + f"?projeto={self.ws.pk}",
                             {**data, "title": "Novo título", "notes": [self.n1.pk]}, **self.h())
        self.assertEqual(r.status_code, 204)
        e.refresh_from_db()
        self.assertEqual(e.title, "Novo título")
        r = self.client.post(reverse("calendar:delete", args=[e.pk]), **self.h())
        self.assertEqual(r.status_code, 204)
        self.assertFalse(Event.objects.filter(pk=e.pk).exists())

    def test_invalid_htmx_returns_form_with_errors(self):
        r = self.client.post(reverse("calendar:create"), {"title": "X", "start": "2026-05-02T10:00", "end": "2026-05-02T09:00"}, **self.h())
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "anterior")

    def test_calendar_page_has_views_and_list(self):
        r = self.client.get(reverse("calendar:index"))
        for txt in ("Dia", "Semana", "Mês", "Eventos do período", "cal-modal"):
            self.assertContains(r, txt)
