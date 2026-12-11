from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.notes.models import Note

User = get_user_model()


class NoteTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)

    def test_create_with_tags_and_search(self):
        self.client.post(reverse("notes:create"), {"title": "Ideia solta", "body": "# Olá", "tags_text": "x, y"})
        n = Note.objects.get()
        self.assertEqual(n.tags.count(), 2)
        self.assertContains(self.client.get(reverse("notes:list"), {"q": "Olá"}), "Ideia solta")
        self.assertNotContains(self.client.get(reverse("notes:list"), {"q": "zzz"}), "Ideia solta")
        self.assertContains(self.client.get(reverse("notes:list"), {"tag": "x"}), "Ideia solta")

    def test_markdown_sanitized(self):
        n = Note.objects.create(owner=self.a, title="m", body="**negrito** <script>alert(1)</script>")
        r = self.client.get(n.get_absolute_url())
        self.assertContains(r, "<strong>negrito</strong>", html=False)
        self.assertNotContains(r, "<script>alert(1)")

    def test_favorite_toggle(self):
        n = Note.objects.create(owner=self.a, title="f")
        self.client.post(reverse("notes:favorite", args=[n.pk]))
        n.refresh_from_db()
        self.assertTrue(n.favorite)

    def test_quick_note(self):
        self.client.post(reverse("notes:quick"), {"body": "lembrar leite"})
        self.assertEqual(Note.objects.get().title, "lembrar leite")

    def test_isolation(self):
        n = Note.objects.create(owner=self.b, title="Segredo")
        self.assertEqual(self.client.get(n.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.post(reverse("notes:favorite", args=[n.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("notes:list")), "Segredo")
