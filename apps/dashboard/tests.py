from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.models import log_activity
from apps.goals.models import Goal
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
        Goal.objects.create(owner=self.a, title="Minha meta")
        r = self.client.get(reverse("dashboard:home"))
        self.assertContains(r, "Minha de hoje")
        self.assertContains(r, "Minha meta")
        self.assertNotContains(r, "Alheia de hoje")

    def test_filters_do_not_break(self):
        self.assertEqual(self.client.get(reverse("dashboard:home"), {"periodo": "7", "tipo": "99999"}).status_code, 200)

    def test_search(self):
        Task.objects.create(owner=self.a, title="Comprar café")
        Task.objects.create(owner=self.b, title="Comprar chá")
        r = self.client.get(reverse("core:search"), {"q": "Comprar"})
        self.assertContains(r, "café")
        self.assertNotContains(r, "chá")
