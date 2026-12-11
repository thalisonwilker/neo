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
