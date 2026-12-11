from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.goals.models import Goal
from apps.projects.models import Project, ProjectType
from apps.tasks.models import Task

User = get_user_model()


class GoalTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)

    def test_progress_by_value(self):
        g = Goal.objects.create(owner=self.a, title="g", target_value=Decimal("10"), current_value=Decimal("4"))
        self.assertEqual(g.progress, 40)

    def test_progress_by_links(self):
        g = Goal.objects.create(owner=self.a, title="g")
        t1 = Task.objects.create(owner=self.a, title="1", status="done")
        t2 = Task.objects.create(owner=self.a, title="2")
        g.tasks.set([t1, t2])
        self.assertEqual(g.progress, 50)

    def test_form_limits_links_to_owner(self):
        tb = Task.objects.create(owner=self.b, title="alheia")
        r = self.client.post(reverse("goals:create"), {"title": "g", "status": "active", "current_value": 0, "tasks": [tb.pk]})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Goal.objects.exists())

    def test_create_and_isolation(self):
        self.client.post(reverse("goals:create"), {"title": "g", "status": "active", "current_value": 0})
        self.assertTrue(Goal.objects.filter(owner=self.a).exists())
        gb = Goal.objects.create(owner=self.b, title="b")
        self.assertEqual(self.client.get(gb.get_absolute_url()).status_code, 404)
