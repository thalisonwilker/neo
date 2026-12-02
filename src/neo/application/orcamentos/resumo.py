"""Casos de uso de resumo do orcamento e de teto por Projeto."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.orcamentos.acesso import resolver_acesso
from neo.domain.identidade import IdentidadeExterna
from neo.domain.orcamentos import (
    LeitorDeProjetosParaOrcamentos,
    Mes,
    RepositorioDeOrcamentos,
    ultimos_meses,
    validar_valor_centavos,
)
from neo.domain.projetos import LeitorDeEspacoParaProjetos, ProjetoNaoEncontradoError

FUSO_OFICIAL = ZoneInfo("America/Sao_Paulo")


@dataclass(frozen=True)
class Totais:
    """Receitas, despesas e saldo em centavos."""

    receitas_centavos: int
    despesas_centavos: int

    @property
    def saldo_centavos(self) -> int:
        """Receitas menos despesas."""
        return self.receitas_centavos - self.despesas_centavos


@dataclass(frozen=True)
class LinhaProjeto:
    """Situacao orcamentaria de um Projeto (ou do grupo sem Projeto)."""

    projeto_id: UUID | None
    nome: str
    status: str | None
    mes: Totais
    acumulado: Totais
    planejado_centavos: int | None

    @property
    def percentual_consumido(self) -> float | None:
        """Despesas acumuladas sobre o teto, em percentual; None se nao houver teto."""
        if not self.planejado_centavos:
            return None
        return round(self.acumulado.despesas_centavos * 100 / self.planejado_centavos, 1)


@dataclass(frozen=True)
class PontoEvolucao:
    """Totais de um mes da evolucao."""

    mes: Mes
    totais: Totais


@dataclass(frozen=True)
class ResumoOrcamento:
    """Resumo consolidado do Espaco."""

    mes: Mes
    no_mes: Totais
    acumulado: Totais
    por_projeto: list[LinhaProjeto]
    evolucao: list[PontoEvolucao]


def mes_atual() -> Mes:
    """Mes corrente no fuso oficial."""
    return Mes.de_data(datetime.now(FUSO_OFICIAL).date())


class ObterResumoOrcamento:
    """Calcula totais do mes, acumulados, por Projeto e evolucao a partir de agregados."""

    def __init__(
        self,
        repositorio: RepositorioDeOrcamentos,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        leitor_projetos: LeitorDeProjetosParaOrcamentos,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._repo = repositorio
        self._leitor_espaco = leitor_espaco
        self._leitor_projetos = leitor_projetos
        self._obter_ou_criar = obter_ou_criar

    async def executar(
        self, identidade: IdentidadeExterna, espaco_id: UUID, mes: str | None = None
    ) -> ResumoOrcamento:
        await resolver_acesso(self._obter_ou_criar, self._leitor_espaco, identidade, espaco_id)
        referencia = Mes.parse(mes) if mes else mes_atual()
        meses = ultimos_meses(referencia)

        agregados = await self._repo.agregar(espaco_id)
        projetos = await self._leitor_projetos.listar_projetos(espaco_id)
        tetos = await self._repo.obter_tetos(espaco_id)

        def somar(projeto: UUID | None | str = "todos", *, so_mes: Mes | None = None) -> Totais:
            receitas = despesas = 0
            for a in agregados:
                if projeto != "todos" and a.projeto_id != projeto:
                    continue
                if so_mes is not None and a.mes != so_mes:
                    continue
                if a.tipo == "receita":
                    receitas += a.total_centavos
                else:
                    despesas += a.total_centavos
            return Totais(receitas, despesas)

        linhas = [
            LinhaProjeto(
                projeto_id=p.id,
                nome=p.nome,
                status=p.status,
                mes=somar(p.id, so_mes=referencia),
                acumulado=somar(p.id),
                planejado_centavos=tetos.get(p.id),
            )
            for p in projetos
        ]
        sem_projeto = somar(None)
        if sem_projeto.receitas_centavos or sem_projeto.despesas_centavos:
            linhas.append(
                LinhaProjeto(
                    projeto_id=None,
                    nome="Sem projeto",
                    status=None,
                    mes=somar(None, so_mes=referencia),
                    acumulado=sem_projeto,
                    planejado_centavos=None,
                )
            )
        return ResumoOrcamento(
            mes=referencia,
            no_mes=somar(so_mes=referencia),
            acumulado=somar(),
            por_projeto=linhas,
            evolucao=[PontoEvolucao(m, somar(so_mes=m)) for m in meses],
        )


class DefinirTetoProjeto:
    """Define ou remove o teto planejado de um Projeto."""

    def __init__(
        self,
        repositorio: RepositorioDeOrcamentos,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        leitor_projetos: LeitorDeProjetosParaOrcamentos,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._repo = repositorio
        self._leitor_espaco = leitor_espaco
        self._leitor_projetos = leitor_projetos
        self._obter_ou_criar = obter_ou_criar

    async def executar(
        self,
        identidade: IdentidadeExterna,
        espaco_id: UUID,
        projeto_id: UUID,
        valor_planejado_centavos: int | None,
    ) -> int | None:
        await resolver_acesso(self._obter_ou_criar, self._leitor_espaco, identidade, espaco_id)
        if await self._leitor_projetos.obter_projeto(espaco_id, projeto_id) is None:
            raise ProjetoNaoEncontradoError()
        valor = (
            validar_valor_centavos(valor_planejado_centavos, campo="valor_planejado_centavos")
            if valor_planejado_centavos is not None
            else None
        )
        await self._repo.definir_teto(projeto_id, valor)
        return valor
