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
    CampoOrdenacaoProjeto,
    ChaveIdempotencia,
    CicloVidaProjeto,
    CriteriosListagemProjetos,
    DescricaoDoProjeto,
    DirecaoOrdenacao,
    EstimativaHoras,
    MetaSemanalProjeto,
    MetodologiaProjeto,
    NomeDoProjeto,
    ObjetivoDoProjeto,
    PrioridadeProjeto,
    ResultadoListagemProjetos,
    StatusProjeto,
    TipoProjeto,
)

__all__ = [
    "STATUS_PROJETO_ATIVOS",
    "CampoOrdenacaoProjeto",
    "ChaveIdempotencia",
    "ChaveIdempotenciaConflitanteError",
    "CicloVidaProjeto",
    "ConfiguracaoDeProjeto",
    "CriteriosListagemProjetos",
    "DadosProjetoInvalidosError",
    "DescricaoDoProjeto",
    "DirecaoOrdenacao",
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
    "ResultadoListagemProjetos",
    "ResumoEspacoProprietario",
    "StatusProjeto",
    "TipoEspacoNaoSuportadoError",
    "TipoProjeto",
    "calcular_hash_payload_criacao",
]
