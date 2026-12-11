from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.projects.models import Project, ProjectType
from apps.tasks.models import Task

User = get_user_model()


class Base(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)
        self.type = ProjectType.objects.get(owner=self.a, name="Trabalho")


class ProjectTypeTests(Base):
    def test_create_duplicate_rejected(self):
        r = self.client.post(reverse("projects:type_create"), {"name": "trabalho", "color": "#000000", "icon": "x"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "já possui")

    def test_archive_toggle_and_hidden(self):
        self.client.post(reverse("projects:type_archive", args=[self.type.pk]))
        self.type.refresh_from_db()
        self.assertTrue(self.type.archived)
        r = self.client.get(reverse("projects:type_list"))
        self.assertNotContains(r, "Trabalho</")

    def test_cannot_edit_other_users_type(self):
        other = ProjectType.objects.get(owner=self.b, name="Hobby")
        self.assertEqual(self.client.get(reverse("projects:type_update", args=[other.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("projects:type_archive", args=[other.pk])).status_code, 404)


class ProjectTests(Base):
    def data(self, **kw):
        d = {"name": "Site", "description": "", "type": self.type.pk, "status": "active", "priority": 2,
             "start_date": "2026-01-10", "due_date": "2026-02-10", "tags_text": "web, design"}
        d.update(kw)
        return d

    def test_create_with_tags_and_history(self):
        r = self.client.post(reverse("projects:create"), self.data())
        p = Project.objects.get(name="Site")
        self.assertRedirects(r, reverse("projects:detail", args=[p.pk]))
        self.assertEqual(p.tags.count(), 2)
        self.assertEqual(p.activities.count(), 1)

    def test_due_before_start_invalid(self):
        r = self.client.post(reverse("projects:create"), self.data(due_date="2026-01-01"))
        self.assertContains(r, "anterior")

    def test_ongoing_clears_due(self):
        self.client.post(reverse("projects:create"), self.data(ongoing="on"))
        self.assertIsNone(Project.objects.get(name="Site").due_date)

    def test_progress_from_tasks(self):
        p = Project.objects.create(owner=self.a, name="P", type=self.type)
        Task.objects.create(owner=self.a, title="1", project=p, status="done")
        Task.objects.create(owner=self.a, title="2", project=p)
        self.assertEqual(p.progress, 50)

    def test_isolation(self):
        tb = ProjectType.objects.get(owner=self.b, name="Hobby")
        pb = Project.objects.create(owner=self.b, name="Zzprivado", type=tb)
        self.assertEqual(self.client.get(reverse("projects:detail", args=[pb.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("projects:delete", args=[pb.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("projects:list")), "Zzprivado")

    def test_cannot_use_other_users_type(self):
        tb = ProjectType.objects.get(owner=self.b, name="Hobby")
        r = self.client.post(reverse("projects:create"), self.data(type=tb.pk))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Project.objects.filter(name="Site").exists())

    def test_filters(self):
        Project.objects.create(owner=self.a, name="Alpha", type=self.type, priority=4)
        Project.objects.create(owner=self.a, name="Beta", type=self.type, priority=1)
        r = self.client.get(reverse("projects:list"), {"prioridade": 4})
        self.assertContains(r, "Alpha")
        self.assertNotContains(r, "Beta")
