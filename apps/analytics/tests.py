from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.analytics.services import compute
from apps.projects.models import Project, ProjectType
from apps.tasks.models import Task

User = get_user_model()


class AnalyticsTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.today = timezone.localdate()

    def test_metrics(self):
        t1 = Task.objects.create(owner=self.a, title="1", due_date=self.today)
        t1.set_status("done")  # no prazo
        Task.objects.create(owner=self.a, title="2", due_date=self.today - timedelta(days=1))  # atrasada
        t3 = Task.objects.create(owner=self.a, title="3", due_date=self.today - timedelta(days=2))
        t3.set_status("done")  # fora do prazo
        m = compute(self.a, "30")
        self.assertEqual(m["completed"], 2)
        self.assertEqual(m["overdue"], 1)
        self.assertEqual(m["on_time_rate"], 50)
        self.assertEqual(m["completion_rate"], 67)
        self.assertEqual(m["daily"][-1]["value"], 2)
        self.assertEqual(sum(w["value"] for w in m["weekly"]), 2)

    def test_isolation_and_type_filter(self):
        Task.objects.create(owner=self.b, title="b", status="done")
        self.assertEqual(compute(self.a)["completed"], 0)
        typ = ProjectType.objects.get(owner=self.a, name="Trabalho")
        p = Project.objects.create(owner=self.a, name="p", type=typ)
        Task.objects.create(owner=self.a, title="x", project=p).set_status("done")
        Task.objects.create(owner=self.a, title="y").set_status("done")
        self.assertEqual(compute(self.a, "30", typ.pk)["completed"], 1)
        self.assertEqual(compute(self.a, "30")["completed"], 2)

    def test_page(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse("analytics:index"), {"periodo": "7", "tipo": "abc"}).status_code, 200)
