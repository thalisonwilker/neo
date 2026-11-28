"""Testes de unidade dos casos de uso do bounded context Projetos (0044)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.projetos import CriarProjeto, EntradaCriarProjeto, ObterProjeto
from neo.domain.identidade import (
    Email,
    IdentidadeExterna,
    NomeDeExibicao,
    NomeDoEspaco,
    PrimeiroAcessoPendenteError,
    TipoEspaco,
    Usuario,
)
from neo.domain.projetos import (
    ChaveIdempotencia,
    ChaveIdempotenciaConflitanteError,
    CicloVidaProjeto,
    EspacoNaoEncontradoError,
    Projeto,
    ProjetoNaoEncontradoError,
    ResumoEspacoProprietario,
    StatusProjeto,
    TipoEspacoNaoSuportadoError,
)


class _LeitorEmailFake:
    async def obter_email_principal(self, identidade: IdentidadeExterna) -> Email:
        return Email(f"{identidade.clerk_user_id}@neo.app")


class _ListaPermissaoAbertaFake:
    async def esta_autorizado(self, email: Email) -> bool:
        return True

    async def adicionar(self, email: Email):  # type: ignore[no-untyped-def]
        raise NotImplementedError

    async def listar(self):  # type: ignore[no-untyped-def]
        return []

    async def remover(self, email: Email) -> bool:
        return False


class _RepoUsuariosMemoria:
    def __init__(self) -> None:
        self.por_identidade: dict[str, Usuario] = {}

    async def buscar_por_identidade(self, identidade: IdentidadeExterna) -> Usuario | None:
        return self.por_identidade.get(identidade.clerk_user_id)

    async def criar_ou_obter_existente(self, usuario: Usuario) -> tuple[Usuario, bool]:
        existente = self.por_identidade.get(usuario.identidade.clerk_user_id)
        if existente is not None:
            return existente, False
        self.por_identidade[usuario.identidade.clerk_user_id] = usuario
        return usuario, True

    async def salvar_primeiro_acesso(self, usuario: Usuario, espaco):  # type: ignore[no-untyped-def]
        raise NotImplementedError

    async def adicionar_espaco(self, espaco) -> None:  # type: ignore[no-untyped-def]
        raise NotImplementedError


class _LeitorEspacoMemoria:
    def __init__(self, repo_usuarios: _RepoUsuariosMemoria) -> None:
        self._repo = repo_usuarios

    async def obter_espaco_do_usuario(
        self,
        espaco_id: UUID,
        usuario_id: UUID,
    ) -> ResumoEspacoProprietario | None:
        for usuario in self._repo.por_identidade.values():
            if usuario.id != usuario_id:
                continue
            for espaco in usuario.espacos:
                if espaco.id == espaco_id:
                    return ResumoEspacoProprietario(
                        id=espaco.id,
                        usuario_id=usuario.id,
                        tipo=espaco.tipo.value,
                    )
        return None


class _RepoProjetosMemoria:
    def __init__(self) -> None:
        self.projetos: dict[UUID, Projeto] = {}

    async def criar_com_configuracao(self, projeto: Projeto) -> tuple[Projeto, bool]:
        if projeto.chave_idempotencia is not None:
            existente = await self.buscar_por_chave_idempotencia(
                projeto.espaco_id, projeto.chave_idempotencia
            )
            if existente is not None:
                if existente.hash_idempotencia == projeto.hash_idempotencia:
                    return existente, False
                raise ChaveIdempotenciaConflitanteError()
        self.projetos[projeto.id] = projeto
        return projeto, True

    async def buscar_por_id_no_espaco(
        self,
        espaco_id: UUID,
        projeto_id: UUID,
    ) -> Projeto | None:
        proj = self.projetos.get(projeto_id)
        if proj is not None and proj.espaco_id == espaco_id:
            return proj
        return None

    async def buscar_por_chave_idempotencia(
        self,
        espaco_id: UUID,
        chave: ChaveIdempotencia,
    ) -> Projeto | None:
        for proj in self.projetos.values():
            if (
                proj.espaco_id == espaco_id
                and proj.chave_idempotencia is not None
                and proj.chave_idempotencia.valor == chave.valor
            ):
                return proj
        return None


def _setup() -> tuple[_RepoUsuariosMemoria, _RepoProjetosMemoria, CriarProjeto, ObterProjeto]:
    repo_u = _RepoUsuariosMemoria()
    repo_p = _RepoProjetosMemoria()
    leitor_e = _LeitorEspacoMemoria(repo_u)
    obter_ou_criar = ObterOuCriarUsuario(
        usuarios=repo_u,
        lista_permissao=_ListaPermissaoAbertaFake(),
        leitor_email=_LeitorEmailFake(),
    )
    return (
        repo_u,
        repo_p,
        CriarProjeto(repo_p, leitor_e, obter_ou_criar),
        ObterProjeto(repo_p, leitor_e, obter_ou_criar),
    )


def _registrar_usuario_com_espaco(
    repo_u: _RepoUsuariosMemoria, clerk_id: str, tipo: TipoEspaco
) -> tuple[IdentidadeExterna, UUID]:
    identidade = IdentidadeExterna(clerk_id)
    usuario = Usuario.registrar(identidade, Email(f"{clerk_id}@neo.app"))
    espaco = usuario.concluir_primeiro_acesso(
        NomeDeExibicao("User"),
        NomeDoEspaco(f"Espaco {tipo.value}"),
        tipo,
    )
    repo_u.por_identidade[clerk_id] = usuario
    return identidade, espaco.id


async def test_0044_AC_2_AC_3_AC_5_criar_com_apenas_nome_e_idempotencia() -> None:
    repo_u, _, criar, obter = _setup()
    identidade, espaco_id = _registrar_usuario_com_espaco(repo_u, "u1", TipoEspaco.TRABALHO)

    entrada = EntradaCriarProjeto(
        espaco_id=espaco_id,
        nome="  Plataforma Neo  ",
        chave_idempotencia="chave-abc",
    )
    salvo, criado = await criar.executar(identidade, entrada)
    assert criado is True
    assert salvo.nome.valor == "Plataforma Neo"
    assert salvo.status is StatusProjeto.PLANEJAMENTO
    assert salvo.ciclo_vida is CicloVidaProjeto.EVOLUCAO_CONTINUA

    # Mesma chave + mesmo payload -> replay (False)
    replay, criado_replay = await criar.executar(identidade, entrada)
    assert criado_replay is False
    assert replay.id == salvo.id

    # Mesma chave + payload diferente -> 409 idempotencia_conflitante
    with pytest.raises(ChaveIdempotenciaConflitanteError):
        await criar.executar(
            identidade,
            EntradaCriarProjeto(
                espaco_id=espaco_id,
                nome="Outro Nome",
                chave_idempotencia="chave-abc",
            ),
        )

    lido = await obter.executar(identidade, espaco_id=espaco_id, projeto_id=salvo.id)
    assert lido.id == salvo.id


async def test_0044_AC_1_AC_6_isolamento_e_validacao_espaco() -> None:
    repo_u, _, criar, obter = _setup()
    # Primeiro acesso pendente
    id_pendente = IdentidadeExterna("pendente")
    repo_u.por_identidade["pendente"] = Usuario.registrar(id_pendente, Email("p@neo.app"))
    with pytest.raises(PrimeiroAcessoPendenteError):
        await criar.executar(id_pendente, EntradaCriarProjeto(espaco_id=uuid4(), nome="X"))

    # Tipo nao suportado (estudos)
    id_est, espaco_est = _registrar_usuario_com_espaco(repo_u, "u_est", TipoEspaco.ESTUDOS)
    with pytest.raises(TipoEspacoNaoSuportadoError):
        await criar.executar(id_est, EntradaCriarProjeto(espaco_id=espaco_est, nome="Curso"))

    # Diferenciacao Espaco nao encontrado vs Projeto nao encontrado
    id_a, espaco_a = _registrar_usuario_com_espaco(repo_u, "u_a", TipoEspaco.TRABALHO)
    id_b, espaco_b = _registrar_usuario_com_espaco(repo_u, "u_b", TipoEspaco.TRABALHO)
    proj_a, _ = await criar.executar(
        id_a,
        EntradaCriarProjeto(
            espaco_id=espaco_a,
            nome="Projeto A",
            tipo="comercial",
            ciclo_vida="prazo_definido",
            data_inicio=date(2026, 12, 1),
            prazo_final=date(2026, 12, 20),
            estimativa_horas=Decimal(40),
        ),
    )

    with pytest.raises(EspacoNaoEncontradoError):
        await obter.executar(id_b, espaco_id=espaco_a, projeto_id=proj_a.id)

    with pytest.raises(ProjetoNaoEncontradoError):
        await obter.executar(id_b, espaco_id=espaco_b, projeto_id=proj_a.id)
