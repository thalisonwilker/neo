"""Bounded context Projetos: entidades, value objects, erros e portas."""

from neo.domain.projetos.entities import (
    ConfiguracaoDeProjeto,
    Projeto,
    calcular_hash_payload_criacao,
)
from neo.domain.projetos.errors import (
    ChaveIdempotenciaConflitanteError,
    DadosProjetoInvalidosError,
    ErroDeDominioProjeto,
    EspacoNaoEncontradoError,
    ProjetoNaoEncontradoError,
    TipoEspacoNaoSuportadoError,
)
from neo.domain.projetos.ports import (
    LeitorDeEspacoParaProjetos,
    RepositorioDeProjetos,
    ResumoEspacoProprietario,
)
from neo.domain.projetos.value_objects import (
    STATUS_PROJETO_ATIVOS,
    ChaveIdempotencia,
    CicloVidaProjeto,
    DescricaoDoProjeto,
    EstimativaHoras,
    MetaSemanalProjeto,
    MetodologiaProjeto,
    NomeDoProjeto,
    ObjetivoDoProjeto,
    PrioridadeProjeto,
    StatusProjeto,
    TipoProjeto,
)

__all__ = [
    "STATUS_PROJETO_ATIVOS",
    "ChaveIdempotencia",
    "ChaveIdempotenciaConflitanteError",
    "CicloVidaProjeto",
    "ConfiguracaoDeProjeto",
    "DadosProjetoInvalidosError",
    "DescricaoDoProjeto",
    "ErroDeDominioProjeto",
    "EspacoNaoEncontradoError",
    "EstimativaHoras",
    "LeitorDeEspacoParaProjetos",
    "MetaSemanalProjeto",
    "MetodologiaProjeto",
    "NomeDoProjeto",
    "ObjetivoDoProjeto",
    "PrioridadeProjeto",
    "Projeto",
    "ProjetoNaoEncontradoError",
    "RepositorioDeProjetos",
    "ResumoEspacoProprietario",
    "StatusProjeto",
    "TipoEspacoNaoSuportadoError",
    "TipoProjeto",
    "calcular_hash_payload_criacao",
]
