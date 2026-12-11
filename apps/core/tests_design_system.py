"""Conformidade com o Neo Design System: tokens, layouts, componentes, UI Gallery, erros e acessibilidade."""
import re
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

ROOT = Path(__file__).resolve().parents[2]
CSS = ROOT / "static" / "neo" / "css"
HEX = re.compile(r"#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b(?![0-9A-Za-z-])")
RGB = re.compile(r"rgba?\(\s*\d+\s*,\s*\d+\s*,\s*\d+")


class TokenLintTests(TestCase):
    def test_no_literal_colors_outside_token_files(self):
        for name in ("layouts.css", "components.css", "typography.css", "utilities.css"):
            text = (CSS / name).read_text()
            self.assertEqual(HEX.findall(text), [], f"{name}: use tokens, não hex literal")
            self.assertEqual(RGB.findall(text), [], f"{name}: use tokens, não rgb literal")

    def test_no_literal_hex_in_templates(self):
        for p in (ROOT / "templates").rglob("*.html"):
            if "design_system" in p.parts:
                continue
            self.assertEqual(HEX.findall(re.sub(r"&#\d+;|href=\"#[^\"]*\"|\{%.*?%\}", "", p.read_text())), [], f"{p}: cor literal")

    def test_tokens_defined_for_both_themes(self):
        themes = (CSS / "themes.css").read_text()
        for tok in ("--neo-bg", "--neo-sidebar", "--neo-card", "--neo-border", "--neo-text", "--neo-muted", "--neo-focus"):
            self.assertEqual(themes.count(tok + ":"), 2, tok)
        tokens = (CSS / "tokens.css").read_text()
        for tok in ("--neo-primary", "--neo-success", "--neo-warning", "--neo-danger", "--neo-purple", "--neo-space-12", "--neo-font"):
            self.assertIn(tok + ":", tokens)

    def test_single_stylesheet_set(self):
        self.assertFalse((ROOT / "static" / "css" / "neo.css").exists())
        for n in ("tokens", "themes", "typography", "layouts", "components", "utilities"):
            self.assertTrue((CSS / f"{n}.css").exists())

    def test_governance_docs_exist(self):
        for rel in ("AGENTS.md", "docs/design-system/README.md", "docs/design-system/audit.md", ".specify/memory/constitution.md"):
            self.assertTrue((ROOT / rel).exists(), rel)
        self.assertIn("Design System", (ROOT / ".specify/memory/constitution.md").read_text())


class LayoutAndGalleryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        U = get_user_model()
        cls.user = U.objects.create_user("ds", password="x12345678")
        cls.staff = U.objects.create_user("dsadmin", password="x12345678", is_staff=True)

    @override_settings(DEBUG=False)
    def test_gallery_restricted_to_staff(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse("core:design_system"))
        self.assertEqual(r.status_code, 403)
        self.assertContains(r, "Acesso negado", status_code=403)
        self.client.force_login(self.staff)
        r = self.client.get(reverse("core:design_system"))
        self.assertEqual(r.status_code, 200)
        for section in ("cores", "tipografia", "espacamento", "botoes", "alertas", "formularios", "tabelas", "estados", "overlays"):
            self.assertContains(r, f'id="{section}"')

    def test_gallery_requires_login(self):
        self.assertEqual(self.client.get(reverse("core:design_system")).status_code, 302)

    def test_shared_shell_accessibility(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse("dashboard:home"))
        self.assertContains(r, 'class="neo-skip-link"')
        self.assertContains(r, 'id="main-content"')
        self.assertContains(r, 'id="neo-toasts"')
        self.assertContains(r, "neo/css/tokens.css")
        self.assertTemplateUsed(r, "layouts/app_shell.html")

    def test_pages_use_standard_header(self):
        self.client.force_login(self.user)
        for name in ("tasks:list", "projects:list", "notes:list", "goals:list", "calendar:index", "analytics:index", "projects:type_list"):
            r = self.client.get(reverse(name))
            self.assertContains(r, 'class="neo-page-header"', msg_prefix=name)
            self.assertNotContains(r, 'class="page-header', msg_prefix=name)

    def test_auth_layout(self):
        for name in ("accounts:login", "accounts:register"):
            r = self.client.get(reverse(name))
            self.assertTemplateUsed(r, "layouts/authentication.html")
            self.assertContains(r, 'for="id_username"' if name.endswith("login") else "<label")

    def test_error_pages(self):
        self.client.force_login(self.user)
        r = self.client.get("/rota-inexistente/")
        self.assertEqual(r.status_code, 404)

    def test_profile_uses_admin_layout(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse("accounts:profile"))
        self.assertTemplateUsed(r, "layouts/administration.html")

    def test_components_render(self):
        from django.template.loader import render_to_string
        out = render_to_string("components/feedback/alert.html", {"kind": "danger", "text": "x", "dismissible": True})
        self.assertIn('role="alert"', out)
        self.assertIn("neo-alert-danger", out)
        out = render_to_string("components/navigation/tabs.html", {"items": [("a", "A", "?a"), ("b", "B", "?b")], "current": "b"})
        self.assertIn('aria-current="page"', out)
        out = render_to_string("components/overlays/dialog.html", {"id": "x", "mode": "drawer"})
        self.assertIn("neo-dialog-drawer", out)
