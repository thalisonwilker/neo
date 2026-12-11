from django.test import SimpleTestCase

from apps.projects.modules import REGISTRY, UNIVERSAL, Module, modules_for, normalize


class _T:
    def __init__(self, name):
        self.type = type("Tp", (), {"name": name})()


class ModuleRegistryTests(SimpleTestCase):
    def test_only_implemented_modules_are_listed(self):
        keys = [m.key for m in modules_for(_T("Trabalho"))]
        self.assertEqual(keys, ["overview", "tasks", "meetings", "work_projects", "kanban", "calendar", "notes", "goals", "activities"])
        self.assertNotIn("documents", keys)  # registrado, mas ainda não implementado
        self.assertTrue(all(m.implemented for m in modules_for(_T("Software"))))

    def test_specialized_follow_project_type_once_implemented(self):
        reg = list(UNIVERSAL) + [
            Module("deliveries", "Entregas", "package", "dashboard:project_tasks", True, ("trabalho",)),
            Module("bugs", "Bugs", "bug", "dashboard:project_tasks", True, ("software",)),
            Module("plan", "Planejamento", "list", "dashboard:project_tasks", False, ("trabalho",)),
        ]
        work = [m.key for m in modules_for(_T("Trabalho"), reg)]
        self.assertIn("deliveries", work)
        self.assertNotIn("bugs", work)
        self.assertNotIn("plan", work)  # desligado
        self.assertIn("bugs", [m.key for m in modules_for(_T("Software"), reg)])

    def test_type_matching_ignores_accents_and_case(self):
        self.assertEqual(normalize("Saúde e bem-estar"), "saude e bem-estar")
        reg = [Module("h", "Hábitos", "repeat", "dashboard:project_tasks", True, ("saude",))]
        self.assertEqual(len(modules_for(_T("Saúde e bem-estar"), reg)), 1)
        self.assertEqual(len(modules_for(_T("Criação de conteúdo"), [Module("s", "Roteiros", "script", "x", True, ("conteudo",))])), 1)

    def test_every_spec_type_has_specialized_modules_registered(self):
        keys = {k for m in REGISTRY for k in m.type_keys}
        for k in ("pessoal", "trabalho", "empreendedorismo", "hobby", "software", "estudos", "financas", "saude",
                  "pesquisa", "viagens", "conteudo", "comunidade", "familia"):
            self.assertIn(k, keys)
