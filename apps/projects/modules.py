"""Registro central de módulos do workspace de um projeto.

A sidebar contextual é gerada a partir daqui: nenhum template decide menus por condicionais.
Módulos com ``implemented=False`` ficam registrados (documentando o roadmap por tipo de
projeto), mas **nunca** são exibidos até existirem de fato.
"""
import unicodedata
from dataclasses import dataclass

from django.urls import reverse


@dataclass(frozen=True)
class Module:
    key: str
    label: str
    icon: str
    url_name: str = ""
    implemented: bool = True
    type_keys: tuple = ()  # vazio => universal; senão, trechos do nome (sem acento) do tipo de projeto

    def url(self, project):
        return reverse(self.url_name, args=[project.pk])


UNIVERSAL = [
    Module("overview", "Visão geral", "layout-dashboard", "projects:detail"),
    Module("tasks", "Tarefas", "checkbox", "dashboard:project_tasks"),
    Module("kanban", "Kanban", "layout-kanban", "dashboard:project_kanban"),
    Module("calendar", "Calendário", "calendar", "dashboard:project_calendar"),
    Module("notes", "Anotações", "notes", "dashboard:project_notes"),
    Module("documents", "Documentos", "file-text", implemented=False),
    Module("goals", "Metas", "target", "dashboard:project_goals"),
    Module("activities", "Atividades", "activity", "dashboard:project_activities"),
]


def _spec(keys, *items):
    return [Module(k, label, icon, implemented=False, type_keys=keys) for k, label, icon in items]


SPECIALIZED = (
    _spec(("pessoal",), ("habits", "Hábitos", "repeat"), ("planning", "Planejamento", "list-check"))
    + _spec(("trabalho",), ("demands", "Demandas", "inbox"), ("deliveries", "Entregas", "package"),
            ("meetings", "Reuniões", "users"))
    + _spec(("empreendedorismo",), ("clients", "Clientes", "address-book"), ("opportunities", "Oportunidades", "bulb"),
            ("quotes", "Orçamentos", "file-invoice"), ("finance", "Financeiro", "coin"))
    + _spec(("hobby",), ("materials", "Materiais", "box"), ("experiments", "Experimentos", "flask"),
            ("ideas", "Ideias", "bulb"))
    + _spec(("software",), ("roadmap", "Roadmap", "route"), ("bugs", "Bugs", "bug"),
            ("releases", "Releases", "rocket"), ("repos", "Repositórios", "brand-git"))
    + _spec(("estudos",), ("subjects", "Disciplinas", "school"), ("materials", "Materiais", "books"),
            ("sessions", "Sessões de estudo", "clock"))
    + _spec(("financas",), ("income", "Receitas", "arrow-down-circle"), ("expenses", "Despesas", "arrow-up-circle"),
            ("budget", "Orçamento", "wallet"))
    + _spec(("saude",), ("habits", "Hábitos", "repeat"), ("activities", "Atividades físicas", "run"),
            ("tracking", "Acompanhamento", "heartbeat"))
    + _spec(("pesquisa",), ("hypotheses", "Hipóteses", "bulb"), ("experiments", "Experimentos", "flask"),
            ("references", "Referências", "books"))
    + _spec(("viagens",), ("itinerary", "Itinerário", "map-route"), ("bookings", "Reservas", "ticket"),
            ("budget", "Orçamento", "wallet"))
    + _spec(("conteudo",), ("scripts", "Roteiros", "script"), ("production", "Produção", "video"),
            ("publications", "Publicações", "send"))
    + _spec(("comunidade",), ("members", "Participantes", "users"), ("initiatives", "Iniciativas", "flag"),
            ("events", "Eventos", "calendar-event"))
    + _spec(("familia",), ("commitments", "Compromissos", "calendar-event"), ("planning", "Planejamento", "list-check"),
            ("expenses", "Despesas", "coin"))
)

REGISTRY = UNIVERSAL + SPECIALIZED


def normalize(text):
    return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()


def modules_for(project, registry=None):
    """Módulos implementados e aplicáveis ao tipo do projeto, na ordem do registro."""
    registry = REGISTRY if registry is None else registry
    type_name = normalize(project.type.name)
    out = []
    for m in registry:
        if not m.implemented:
            continue
        if m.type_keys and not any(k in type_name for k in m.type_keys):
            continue
        out.append(m)
    return out
