from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.meetings.models import Meeting
from apps.projects.models import Project, ProjectType

User = get_user_model()


class MeetingBoardTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("m1", password="x12345678")
        self.o = User.objects.create_user("m2", password="x12345678")
        t, _ = ProjectType.objects.get_or_create(owner=self.u, name="Trabalho")
        self.ws = Project.objects.create(owner=self.u, name="Cliente", type=t)
        t2, _ = ProjectType.objects.get_or_create(owner=self.o, name="Trabalho")
        self.other = Project.objects.create(owner=self.o, name="Alheio", type=t2)
        self.client.force_login(self.u)
        self.now = timezone.now()

    def mk(self, title, days, **kw):
        return Meeting.objects.create(owner=self.u, workspace=self.ws, title=title, starts_at=self.now + timedelta(days=days), **kw)

    def url(self):
        return reverse("meetings:list", args=[self.ws.pk])

    def test_two_columns_ordered(self):
        self.mk("Futura B", 5)
        self.mk("Futura A", 1)
        self.mk("Passada A", -1)
        self.mk("Passada B", -5)
        self.mk("Cancelada", 2, status="canceled")
        r = self.client.get(self.url())
        self.assertEqual([m.title for m in r.context["upcoming"]], ["Futura A", "Futura B"])
        self.assertEqual([m.title for m in r.context["past"]], ["Passada A", "Passada B"])
        self.assertContains(r, "Próximas reuniões")
        self.assertContains(r, "Reuniões anteriores")

    def test_expandable_with_agenda_and_notes(self):
        self.mk("Com pauta", 1, agenda="Discutir orçamento", minutes="Anotações da ata", decisions="Aprovado")
        r = self.client.get(self.url())
        for txt in ("<details", "Discutir orçamento", "Anotações da ata", "Aprovado", "Reagendar", "Arquivar"):
            self.assertContains(r, txt)

    def test_filters_text_and_dates(self):
        self.mk("Planejamento", 2, agenda="roadmap")
        self.mk("Retro", 10)
        d = timezone.localtime(self.now + timedelta(days=2)).date().isoformat()
        self.assertNotContains(self.client.get(self.url(), {"q": "roadmap"}), "Retro</span>")
        r = self.client.get(self.url(), {"de": d, "ate": d})
        self.assertEqual([m.title for m in r.context["upcoming"]], ["Planejamento"])
        r = self.client.get(self.url(), {"q": "inexistente"})
        self.assertContains(r, "Nada encontrado")

    def test_archive_hides_and_restores(self):
        m = self.mk("Arq", 1)
        self.client.post(reverse("meetings:archive", args=[self.ws.pk, m.pk]), {"next": self.url()})
        m.refresh_from_db()
        self.assertTrue(m.archived)
        self.assertEqual(len(self.client.get(self.url()).context["upcoming"]), 0)
        self.assertEqual(len(self.client.get(self.url(), {"arquivadas": "1"}).context["upcoming"]), 1)
        self.client.post(reverse("meetings:archive", args=[self.ws.pk, m.pk]))
        m.refresh_from_db()
        self.assertFalse(m.archived)

    def test_reschedule_keeps_duration_and_reopens_past(self):
        m = self.mk("Mover", -2, ends_at=self.now + timedelta(days=-2, hours=1), status="done")
        new = (self.now + timedelta(days=3)).replace(microsecond=0)
        local = timezone.localtime(new).strftime("%Y-%m-%dT%H:%M")
        r = self.client.post(reverse("meetings:reschedule", args=[self.ws.pk, m.pk]), {"starts_at": local, "next": "//evil.com"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith("/"))
        self.assertFalse(r["Location"].startswith("//"))
        m.refresh_from_db()
        self.assertEqual(m.ends_at - m.starts_at, timedelta(hours=1))
        self.assertEqual(m.status, "scheduled")
        self.assertGreater(m.starts_at, self.now)
        bad = self.client.post(reverse("meetings:reschedule", args=[self.ws.pk, m.pk]), {"starts_at": ""})
        self.assertEqual(bad.status_code, 302)

    def test_isolation_and_global_board(self):
        theirs = Meeting.objects.create(owner=self.o, workspace=self.other, title="Alheia", starts_at=self.now + timedelta(days=1))
        self.assertEqual(self.client.post(reverse("meetings:archive", args=[self.other.pk, theirs.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("meetings:reschedule", args=[self.ws.pk, theirs.pk]), {"starts_at": "2030-01-01T10:00"}).status_code, 404)
        self.mk("Minha", 1)
        r = self.client.get(reverse("meetings_global:list"))
        self.assertContains(r, "Minha")
        self.assertNotContains(r, "Alheia")
        self.assertContains(r, "Cliente")
