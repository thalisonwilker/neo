from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.projects.models import ProjectType

User = get_user_model()


class AccountsTests(TestCase):
    def test_register_creates_user_and_default_types(self):
        r = self.client.post(reverse("accounts:register"), {
            "username": "ana", "first_name": "Ana", "email": "ana@x.com",
            "password1": "Senha-forte-123", "password2": "Senha-forte-123"})
        self.assertRedirects(r, reverse("dashboard:home"))
        u = User.objects.get(username="ana")
        self.assertEqual(ProjectType.objects.filter(owner=u).count(), 14)

    def test_private_routes_redirect_to_login(self):
        for name in ("dashboard:home", "projects:list", "tasks:list", "notes:list"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302)
            self.assertIn("/contas/entrar/", r["Location"])

    def test_login_page_public(self):
        self.assertEqual(self.client.get(reverse("accounts:login")).status_code, 200)

    def test_profile_update(self):
        u = User.objects.create_user("bia", "b@x.com", "Senha-forte-123")
        self.client.force_login(u)
        self.client.post(reverse("accounts:profile"), {"first_name": "Bia", "last_name": "S", "email": "b@x.com"})
        u.refresh_from_db()
        self.assertEqual(u.first_name, "Bia")
