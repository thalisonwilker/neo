"""Value objects e enumeracoes do bounded context Projetos."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from neo.domain.projetos.entities import Projeto

from neo.domain.projetos.errors import DadosProjetoInvalidosError

_MAX_NOME_PROJETO = 100
_MAX_DESCRICAO_PROJETO = 2000
_MAX_OBJETIVO_PROJETO = 1000
_MAX_META_SEMANAL_PROJETO = Decimal(168)
_MAX_CHAVE_IDEMPOTENCIA = 128
_DUAS_CASAS = Decimal("0.01")


class TipoProjeto(StrEnum):
    """Tipos de Projeto suportados no Espaco Trabalho."""

    DESENVOLVIMENTO_SOFTWARE = "desenvolvimento_software"
    COMERCIAL = "comercial"
    OPERACIONAL = "operacional"
    PESQUISA = "pesquisa"
    MARKETING = "marketing"
    PERSONALIZADO = "personalizado"

    @classmethod
    def parse(cls, valor: str) -> TipoProjeto:
        """Valida e converte texto em TipoProjeto."""
        if not isinstance(valor, str):
            raise DadosProjetoInvalidosError("Tipo de projeto inválido.", campo="tipo")
        try:
            return cls(valor.strip())
        except ValueError as exc:
            raise DadosProjetoInvalidosError("Tipo de projeto inválido.", campo="tipo") from exc


class CicloVidaProjeto(StrEnum):
    """Modelo de ciclo de vida do Projeto."""

    PRAZO_DEFINIDO = "prazo_definido"
    EVOLUCAO_CONTINUA = "evolucao_continua"

    @classmethod
    def parse(cls, valor: str) -> CicloVidaProjeto:
        """Valida e converte texto em CicloVidaProjeto."""
        if not isinstance(valor, str):
            raise DadosProjetoInvalidosError("Ciclo de vida inválido.", campo="ciclo_vida")
        try:
            return cls(valor.strip())
        except ValueError as exc:
            raise DadosProjetoInvalidosError(
                "Ciclo de vida inválido. Escolha entre: prazo_definido ou evolucao_continua.",
                campo="ciclo_vida",
            ) from exc

    @classmethod
    def sugerido_para(cls, tipo: TipoProjeto) -> CicloVidaProjeto:
        """Sugere evolucao continua para Desenvolvimento de Software e prazo definido nos demais."""
        if tipo is TipoProjeto.DESENVOLVIMENTO_SOFTWARE:
            return cls.EVOLUCAO_CONTINUA
        return cls.PRAZO_DEFINIDO


class StatusProjeto(StrEnum):
    """Estados operacionais de um Projeto."""

    PLANEJAMENTO = "planejamento"
    EM_ANDAMENTO = "em_andamento"
    PAUSADO = "pausado"
    CONCLUIDO = "concluido"
    CANCELADO = "cancelado"
    ARQUIVADO = "arquivado"

    @classmethod
    def parse(cls, valor: str) -> StatusProjeto:
        """Valida e converte texto em StatusProjeto."""
        if not isinstance(valor, str):
            raise DadosProjetoInvalidosError("Status de projeto inválido.", campo="status")
        try:
            return cls(valor.strip())
        except ValueError as exc:
            raise DadosProjetoInvalidosError("Status de projeto inválido.", campo="status") from exc


STATUS_PROJETO_ATIVOS = frozenset(
    {
        StatusProjeto.PLANEJAMENTO,
        StatusProjeto.EM_ANDAMENTO,
        StatusProjeto.PAUSADO,
    }
)


class PrioridadeProjeto(StrEnum):
    """Nivel de prioridade do Projeto."""

    BAIXA = "baixa"
    NORMAL = "normal"
    ALTA = "alta"
    URGENTE = "urgente"

    @classmethod
    def parse(cls, valor: str) -> PrioridadeProjeto:
        """Valida e converte texto em PrioridadeProjeto."""
        if not isinstance(valor, str):
            raise DadosProjetoInvalidosError("Prioridade inválida.", campo="prioridade")
        try:
            return cls(valor.strip())
        except ValueError as exc:
            raise DadosProjetoInvalidosError(
                "Prioridade inválida. Escolha entre: baixa, normal, alta ou urgente.",
                campo="prioridade",
            ) from exc


class MetodologiaProjeto(StrEnum):
    """Metodologia de trabalho do Projeto."""

    KANBAN = "kanban"
    SCRUM = "scrum"
    LISTA_TAREFAS = "lista_tarefas"
    PERSONALIZADA = "personalizada"

    @classmethod
    def parse(cls, valor: str) -> MetodologiaProjeto:
        """Valida e converte texto em MetodologiaProjeto."""
        if not isinstance(valor, str):
            raise DadosProjetoInvalidosError("Metodologia inválida.", campo="metodologia")
        try:
            return cls(valor.strip())
        except ValueError as exc:
            raise DadosProjetoInvalidosError(
                "Metodologia inválida. Escolha entre: kanban, scrum, lista_tarefas ou personalizada.",
                campo="metodologia",
            ) from exc


@dataclass(frozen=True)
class NomeDoProjeto:
    """Nome obrigatorio do Projeto (1 a 100 caracteres apos trim)."""

    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str):
            raise DadosProjetoInvalidosError(
                "Nome do projeto deve ter entre 1 e 100 caracteres.",
                campo="nome",
            )
        limpo = self.valor.strip()
        if not limpo or len(limpo) > _MAX_NOME_PROJETO:
            raise DadosProjetoInvalidosError(
                "Nome do projeto deve ter entre 1 e 100 caracteres.",
                campo="nome",
            )
        object.__setattr__(self, "valor", limpo)


@dataclass(frozen=True)
class DescricaoDoProjeto:
    """Descricao opcional do Projeto (ate 2000 caracteres apos trim)."""

    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str):
            raise DadosProjetoInvalidosError(
                "Descrição do projeto deve ter no máximo 2000 caracteres.",
                campo="descricao",
            )
        limpo = self.valor.strip()
        if not limpo or len(limpo) > _MAX_DESCRICAO_PROJETO:
            raise DadosProjetoInvalidosError(
                "Descrição do projeto deve ter entre 1 e 2000 caracteres.",
                campo="descricao",
            )
        object.__setattr__(self, "valor", limpo)

    @classmethod
    def parse_opcional(cls, valor: str | None) -> DescricaoDoProjeto | None:
        """Normaliza texto vazio para None e valida ate 2000 caracteres."""
        if valor is None:
            return None
        if not isinstance(valor, str):
            raise DadosProjetoInvalidosError("Descrição do projeto inválida.", campo="descricao")
        limpo = valor.strip()
        if not limpo:
            return None
        return cls(limpo)


@dataclass(frozen=True)
class ObjetivoDoProjeto:
    """Objetivo opcional do Projeto (ate 1000 caracteres apos trim)."""

    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str):
            raise DadosProjetoInvalidosError(
                "Objetivo do projeto deve ter no máximo 1000 caracteres.",
                campo="objetivo",
            )
        limpo = self.valor.strip()
        if not limpo or len(limpo) > _MAX_OBJETIVO_PROJETO:
            raise DadosProjetoInvalidosError(
                "Objetivo do projeto deve ter entre 1 e 1000 caracteres.",
                campo="objetivo",
            )
        object.__setattr__(self, "valor", limpo)

    @classmethod
    def parse_opcional(cls, valor: str | None) -> ObjetivoDoProjeto | None:
        """Normaliza texto vazio para None e valida ate 1000 caracteres."""
        if valor is None:
            return None
        if not isinstance(valor, str):
            raise DadosProjetoInvalidosError("Objetivo do projeto inválido.", campo="objetivo")
        limpo = valor.strip()
        if not limpo:
            return None
        return cls(limpo)


def _normalizar_decimal(bruto: Decimal | float | str, campo: str) -> Decimal:
    if isinstance(bruto, bool):
        raise DadosProjetoInvalidosError("Valor de horas inválido.", campo=campo)
    try:
        dec = bruto if isinstance(bruto, Decimal) else Decimal(str(bruto).strip())
    except (InvalidOperation, ValueError) as exc:
        raise DadosProjetoInvalidosError("Valor de horas inválido.", campo=campo) from exc
    if not dec.is_finite():
        raise DadosProjetoInvalidosError("Valor de horas inválido.", campo=campo)
    return dec.quantize(_DUAS_CASAS)


@dataclass(frozen=True)
class EstimativaHoras:
    """Estimativa total de horas do Projeto (>= 0, ate 2 casas decimais)."""

    valor: Decimal

    def __post_init__(self) -> None:
        normalizado = _normalizar_decimal(self.valor, "estimativa_horas")
        if normalizado < Decimal(0):
            raise DadosProjetoInvalidosError(
                "Estimativa de horas não pode ser negativa.",
                campo="estimativa_horas",
            )
        object.__setattr__(self, "valor", normalizado)


@dataclass(frozen=True)
class MetaSemanalProjeto:
    """Meta semanal de horas do Projeto (0 a 168h, independente do Espaco)."""

    valor: Decimal

    def __post_init__(self) -> None:
        normalizado = _normalizar_decimal(self.valor, "meta_semanal_horas")
        if normalizado < Decimal(0) or normalizado > _MAX_META_SEMANAL_PROJETO:
            raise DadosProjetoInvalidosError(
                "Meta semanal do projeto deve estar entre 0 e 168 horas.",
                campo="meta_semanal_horas",
            )
        object.__setattr__(self, "valor", normalizado)


@dataclass(frozen=True)
class ChaveIdempotencia:
    """Chave opaca enviada em Idempotency-Key (1 a 128 caracteres)."""

    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str):
            raise DadosProjetoInvalidosError(
                "Chave de idempotência inválida.",
                campo="Idempotency-Key",
            )
        limpo = self.valor.strip()
        if not limpo or len(limpo) > _MAX_CHAVE_IDEMPOTENCIA:
            raise DadosProjetoInvalidosError(
                "Chave de idempotência deve ter entre 1 e 128 caracteres.",
                campo="Idempotency-Key",
            )
        object.__setattr__(self, "valor", limpo)


class CampoOrdenacaoProjeto(StrEnum):
    """Campos permitidos para ordenacao na listagem de Projetos."""

    ATUALIZADO_EM = "atualizado_em"
    CRIADO_EM = "criado_em"
    NOME = "nome"

    @classmethod
    def parse(cls, valor: str | None) -> CampoOrdenacaoProjeto:
        if valor is None or not str(valor).strip():
            return cls.ATUALIZADO_EM
        try:
            return cls(str(valor).strip())
        except ValueError as exc:
            raise DadosProjetoInvalidosError(
                "Campo de ordenação inválido. Escolha entre: atualizado_em, criado_em ou nome.",
                campo="ordenar_por",
            ) from exc


class DirecaoOrdenacao(StrEnum):
    """Direcao da ordenacao: ascendente ou descendente."""

    ASC = "asc"
    DESC = "desc"

    @classmethod
    def parse(cls, valor: str | None) -> DirecaoOrdenacao:
        if valor is None or not str(valor).strip():
            return cls.DESC
        try:
            return cls(str(valor).strip().lower())
        except ValueError as exc:
            raise DadosProjetoInvalidosError(
                "Direção de ordenação inválida. Escolha entre: asc ou desc.",
                campo="ordem",
            ) from exc


@dataclass(frozen=True)
class CriteriosListagemProjetos:
    """Parametros validados para consulta paginada de Projetos."""

    busca: str | None = None
    status: StatusProjeto | None = None
    tipo: TipoProjeto | None = None
    ordenar_por: CampoOrdenacaoProjeto = CampoOrdenacaoProjeto.ATUALIZADO_EM
    ordem: DirecaoOrdenacao = DirecaoOrdenacao.DESC
    pagina: int = 1
    tamanho_pagina: int = 20

    def __post_init__(self) -> None:
        if isinstance(self.pagina, bool) or not isinstance(self.pagina, int) or self.pagina < 1:
            raise DadosProjetoInvalidosError(
                "Página deve ser um número inteiro maior ou igual a 1.",
                campo="pagina",
            )
        if (
            isinstance(self.tamanho_pagina, bool)
            or not isinstance(self.tamanho_pagina, int)
            or self.tamanho_pagina < 1
            or self.tamanho_pagina > 100
        ):
            raise DadosProjetoInvalidosError(
                "Tamanho da página deve ser um número inteiro entre 1 e 100.",
                campo="tamanho_pagina",
            )
        busca_limpa = self.busca.strip() if isinstance(self.busca, str) else None
        if busca_limpa == "":
            busca_limpa = None
        object.__setattr__(self, "busca", busca_limpa)


@dataclass(frozen=True)
class ResultadoListagemProjetos:
    """Envelope com a lista de Projetos paginada e os tres contadores essenciais."""

    itens: tuple[Projeto, ...]
    total_geral: int
    total_filtrado: int
    total_ativos: int
    pagina: int
    tamanho_pagina: int

    @property
    def total_paginas(self) -> int:
        if self.total_filtrado <= 0:
            return 1
        return (self.total_filtrado + self.tamanho_pagina - 1) // self.tamanho_pagina


class PoliticaCargaHoraria(StrEnum):
    """Politicas de governanca para alocacao de horas no Espaco Trabalho."""

    LIVRE = "livre"
    ALERTA = "alerta"
    RESTRITIVA = "restritiva"

    @classmethod
    def parse(cls, valor: str) -> PoliticaCargaHoraria:
        """Valida e converte texto em PoliticaCargaHoraria."""
        if not isinstance(valor, str):
            raise DadosProjetoInvalidosError(
                "Política de carga horária inválida.", campo="politica_carga_horaria"
            )
        try:
            return cls(valor.strip().lower())
        except ValueError as exc:
            raise DadosProjetoInvalidosError(
                "Política de carga horária inválida. Escolha entre: livre, alerta ou restritiva.",
                campo="politica_carga_horaria",
            ) from exc


@dataclass(frozen=True)
class PadroesNovosProjetos:
    """Valores pre-selecionados para novas criacoes de Projeto (0046)."""

    tipo: TipoProjeto = TipoProjeto.DESENVOLVIMENTO_SOFTWARE
    ciclo_vida: CicloVidaProjeto = CicloVidaProjeto.EVOLUCAO_CONTINUA
    metodologia: MetodologiaProjeto = MetodologiaProjeto.KANBAN
    prioridade: PrioridadeProjeto = PrioridadeProjeto.NORMAL


@dataclass(frozen=True)
class RecursosModularesPadrao:
    """Preferencia de ativacao inicial dos 9 modulos para novos Projetos (0046)."""

    tarefas: bool = True
    epicos: bool = True
    roadmap: bool = True
    controle_horas: bool = True
    documentacao: bool = True
    controle_financeiro: bool = False
    git_deploys: bool = False
    agentes_skills: bool = False
    workflows_automacoes: bool = False


@dataclass(frozen=True)
class PoliticaAlertasPrazo:
    """Preferencia de alertas de prazo para Projetos com prazo definido (0046)."""

    ativo: bool = True
    dias_antecedencia: int = 7
    alerta_prazo_proximo: bool = True
    alerta_prazo_vencido: bool = True

    def __post_init__(self) -> None:
        if (
            isinstance(self.dias_antecedencia, bool)
            or not isinstance(self.dias_antecedencia, int)
            or self.dias_antecedencia < 1
            or self.dias_antecedencia > 365
        ):
            raise DadosProjetoInvalidosError(
                "Dias de antecedência de alerta deve ser um número inteiro entre 1 e 365.",
                campo="alertas_dias_antecedencia",
            )


@dataclass(frozen=True)
class PoliticaVisibilidadeListagem:
    """Status selecionados por padrao na listagem de Todos os Projetos (0046)."""

    status_padrao: tuple[StatusProjeto, ...] = (
        StatusProjeto.PLANEJAMENTO,
        StatusProjeto.EM_ANDAMENTO,
        StatusProjeto.PAUSADO,
    )

    def __post_init__(self) -> None:
        if not self.status_padrao:
            raise DadosProjetoInvalidosError(
                "Pelo menos um status de projeto deve permanecer selecionado na visibilidade.",
                campo="visibilidade_status",
            )


@dataclass(frozen=True)
class PoliticaArquivamento:
    """Parametros de arquivamento para Projetos concluidos, cancelados ou inativos (0046)."""

    ativo: bool = False
    dias_apos_conclusao: int | None = 30
    dias_apos_cancelamento: int | None = 30
    dias_inatividade: int | None = 90

    def __post_init__(self) -> None:
        for campo, valor in (
            ("arquivamento_dias_conclusao", self.dias_apos_conclusao),
            ("arquivamento_dias_cancelamento", self.dias_apos_cancelamento),
            ("arquivamento_dias_inatividade", self.dias_inatividade),
        ):
            if valor is not None and (
                isinstance(valor, bool) or not isinstance(valor, int) or valor < 1
            ):
                raise DadosProjetoInvalidosError(
                    f"O campo '{campo}' deve ser um número inteiro maior ou igual a 1.",
                    campo=campo,
                )


@dataclass(frozen=True)
class BalancoCargaHorariaEspaco:
    """Calculo dinâmico de utilizacao da carga horaria semanal no Espaco Trabalho (0046)."""

    meta_semanal_espaco: Decimal
    horas_alocadas_projetos: Decimal
    horas_disponiveis: Decimal
    percentual_comprometimento: Decimal
    em_sobrecarga: bool
    projetos_continuos_sem_meta: int
    politica: PoliticaCargaHoraria


# Tipos de Espaco que suportam Projetos (0049); Estudos e Hobbies usam Tarefas avulsas.
TIPOS_ESPACO_COM_PROJETOS: frozenset[str] = frozenset({"trabalho", "pessoal"})
TIPOS_ESPACO_TAREFA_AVULSA: frozenset[str] = frozenset({"estudos", "hobbies"})


def espaco_suporta_projetos(tipo: str) -> bool:
    """Indica se o tipo de Espaco suporta Projetos (e Tarefas vinculadas a Projetos)."""
    return tipo in TIPOS_ESPACO_COM_PROJETOS
