"""Excecoes de dominio do bounded context Projetos."""

from __future__ import annotations


class ErroDeDominioProjeto(Exception):
    """Base para erros de regra de negocio no contexto Projetos."""

    def __init__(self, codigo: str, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.campo = campo


class DadosProjetoInvalidosError(ErroDeDominioProjeto):
    """Dados informados para Projeto violam restricoes de formato, faixa ou ciclo."""

    def __init__(self, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__("dados_invalidos", mensagem, campo=campo)


class EspacoNaoEncontradoError(ErroDeDominioProjeto):
    """Espaco inexistente ou nao pertencente ao Usuario autenticado."""

    def __init__(self, mensagem: str = "Espaço não encontrado.") -> None:
        super().__init__("espaco_nao_encontrado", mensagem)


class ProjetoNaoEncontradoError(ErroDeDominioProjeto):
    """Projeto inexistente ou nao pertencente ao Espaco informado."""

    def __init__(self, mensagem: str = "Projeto não encontrado.") -> None:
        super().__init__("projeto_nao_encontrado", mensagem)


class TipoEspacoNaoSuportadoError(ErroDeDominioProjeto):
    """Tentativa de usar Projetos em Espaco de tipo sem suporte (so Trabalho e Pessoal)."""

    def __init__(
        self,
        mensagem: str = "Projetos só estão disponíveis em Espaços dos tipos Trabalho e Pessoal.",
    ) -> None:
        super().__init__("tipo_espaco_nao_suportado", mensagem)


class ChaveIdempotenciaConflitanteError(ErroDeDominioProjeto):
    """Chave de idempotencia reutilizada no mesmo Espaco com payload diferente."""

    def __init__(
        self,
        mensagem: str = "Esta chave de idempotência já foi usada com dados diferentes.",
    ) -> None:
        super().__init__("idempotencia_conflitante", mensagem)


class SobrecargaDeCargaHorariaRestritivaError(ErroDeDominioProjeto):
    """Politica restritiva impede alocacao de horas acima da meta semanal do Espaco."""

    def __init__(
        self,
        mensagem: str = "A meta semanal total dos projetos ativos excede o limite configurado do Espaço.",
        *,
        campo: str | None = "meta_semanal_horas",
    ) -> None:
        super().__init__("sobrecarga_de_horas", mensagem, campo=campo)
