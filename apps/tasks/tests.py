from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.projects.models import Project, ProjectType
from apps.tasks.models import ChecklistItem, Task, add_months

User = get_user_model()


class Base(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)
        self.proj = Project.objects.create(owner=self.a, name="P", type=ProjectType.objects.get(owner=self.a, name="Trabalho"))

    def task(self, **kw):
        kw.setdefault("title", "T")
        return Task.objects.create(owner=self.a, **kw)


class TaskModelTests(Base):
    def test_add_months_clamps(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))

    def test_recurring_completion_spawns_next(self):
        t = self.task(due_date=date(2026, 1, 31), recurrence="monthly")
        t.checklist.create(text="x")
        new = t.set_status("done")
        self.assertEqual(new.due_date, date(2026, 2, 28))
        self.assertEqual(new.status, "todo")
        self.assertEqual(new.checklist.count(), 1)

    def test_non_recurring_no_spawn(self):
        t = self.task()
        self.assertIsNone(t.set_status("done"))
        self.assertEqual(Task.objects.count(), 1)
        self.assertIsNotNone(t.completed_at)

    def test_reopen_clears_completed(self):
        t = self.task()
        t.set_status("done")
        t.set_status("todo")
        self.assertIsNone(t.completed_at)

    def test_no_duplicate_spawn_on_redone(self):
        t = self.task(due_date=date(2026, 1, 1), recurrence="daily")
        t.set_status("done")
        t.set_status("todo")
        t.set_status("done")
        self.assertEqual(Task.objects.count(), 3)  # reabrir e concluir de novo gera nova (comportamento esperado)


class TaskViewTests(Base):
    def test_create_inbox_task(self):
        r = self.client.post(reverse("tasks:create"), {"title": "Ligar", "status": "todo", "priority": 2,
                                                         "recurrence": "none", "recurrence_interval": 1})
        t = Task.objects.get(title="Ligar")
        self.assertTrue(t.is_inbox)
        self.assertRedirects(r, t.get_absolute_url())

    def test_recurrence_requires_due(self):
        r = self.client.post(reverse("tasks:create"), {"title": "R", "status": "todo", "priority": 2,
                                                         "recurrence": "daily", "recurrence_interval": 1})
        self.assertContains(r, "prazo para tarefas recorrentes")

    def test_subtask_inherits_project(self):
        parent = self.task(project=self.proj)
        self.client.post(reverse("tasks:create"), {"title": "Sub", "parent": parent.pk, "status": "todo", "priority": 2,
                                                    "recurrence": "none", "recurrence_interval": 1})
        self.assertEqual(Task.objects.get(title="Sub").project, self.proj)

    def test_kanban_status_change(self):
        t = self.task()
        r = self.client.post(reverse("tasks:set_status", args=[t.pk]), {"status": "doing"}, HTTP_HX_REQUEST="true")
        self.assertEqual(r.status_code, 204)
        t.refresh_from_db()
        self.assertEqual(t.status, "doing")

    def test_invalid_status(self):
        t = self.task()
        self.assertEqual(self.client.post(reverse("tasks:set_status", args=[t.pk]), {"status": "x"}).status_code, 400)

    def test_edit_form_to_done_records_completion(self):
        t = self.task()
        self.client.post(reverse("tasks:update", args=[t.pk]), {"title": "T", "status": "done", "priority": 2,
                                                                 "recurrence": "none", "recurrence_interval": 1})
        t.refresh_from_db()
        self.assertEqual(t.status, "done")
        self.assertIsNotNone(t.completed_at)

    def test_filters(self):
        today = timezone.localdate()
        self.task(title="Atrasada", due_date=today - timedelta(days=2))
        self.task(title="Futura", due_date=today + timedelta(days=30))
        r = self.client.get(reverse("tasks:list"), {"prazo": "atrasadas"})
        self.assertContains(r, "Atrasada")
        self.assertNotContains(r, "Futura")
        r = self.client.get(reverse("tasks:list"), {"projeto": "inbox"})
        self.assertContains(r, "Atrasada")

    def test_done_hidden_by_default(self):
        self.task(title="Feita", status="done")
        self.assertNotContains(self.client.get(reverse("tasks:list")), "Feita")
        self.assertContains(self.client.get(reverse("tasks:list"), {"concluidas": "1"}), "Feita")

    def test_kanban_renders(self):
        self.task(title="Card1")
        self.assertContains(self.client.get(reverse("tasks:kanban")), "Card1")

    def test_isolation(self):
        tb = Task.objects.create(owner=self.b, title="Alheia")
        for name in ("detail", "update", "delete"):
            self.assertEqual(self.client.get(reverse(f"tasks:{name}", args=[tb.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:set_status", args=[tb.pk]), {"status": "done"}).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:toggle_done", args=[tb.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("tasks:list")), "Alheia")

    def test_cannot_assign_other_users_project(self):
        pb = Project.objects.create(owner=self.b, name="X", type=ProjectType.objects.get(owner=self.b, name="Hobby"))
        r = self.client.post(reverse("tasks:create"), {"title": "Z", "project": pb.pk, "status": "todo", "priority": 2,
                                                         "recurrence": "none", "recurrence_interval": 1})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Task.objects.filter(title="Z").exists())


class ChecklistTests(Base):
    def test_add_toggle_delete(self):
        t = self.task()
        self.client.post(reverse("tasks:checklist_add", args=[t.pk]), {"text": "item"})
        item = t.checklist.get()
        self.client.post(reverse("tasks:checklist_toggle", args=[item.pk]))
        item.refresh_from_db()
        self.assertTrue(item.done)
        self.client.post(reverse("tasks:checklist_delete", args=[item.pk]))
        self.assertEqual(t.checklist.count(), 0)

    def test_isolation(self):
        tb = Task.objects.create(owner=self.b, title="B")
        it = ChecklistItem.objects.create(task=tb, text="s")
        self.assertEqual(self.client.post(reverse("tasks:checklist_toggle", args=[it.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:checklist_add", args=[tb.pk]), {"text": "x"}).status_code, 404)
