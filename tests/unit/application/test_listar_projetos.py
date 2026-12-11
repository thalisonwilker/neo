"""Testes de unidade do caso de uso ListarProjetos (0045)."""

from __future__ import annotations

from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

import pytest

from neo.application.identidade import ObterUsuario
from neo.application.projetos import ListarProjetos
from neo.domain.identidade import (
    Email,
    IdentidadeAutenticada,
    NomeDeExibicao,
    NomeDoEspaco,
    PrimeiroAcessoPendenteError,
    TipoEspaco,
    Usuario,
)
from neo.domain.projetos import (
    STATUS_PROJETO_ATIVOS,
    ChaveIdempotencia,
    CriteriosListagemProjetos,
    EspacoNaoEncontradoError,
    NomeDoProjeto,
    Projeto,
    ResultadoListagemProjetos,
    ResumoEspacoProprietario,
    StatusProjeto,
    TipoEspacoNaoSuportadoError,
    TipoProjeto,
)


def _identidade(nome: str) -> IdentidadeAutenticada:
    return IdentidadeAutenticada(uuid5(NAMESPACE_URL, nome))


def _usuario(identidade: IdentidadeAutenticada, email: Email) -> Usuario:
    usuario = Usuario.registrar(email=email, senha_hash="hash")
    usuario.id = identidade.usuario_id
    return usuario


class _RepoUsuariosMemoria:
    def __init__(self) -> None:
        self.por_identidade: dict[UUID, Usuario] = {}

    async def buscar_por_id(self, usuario_id: UUID) -> Usuario | None:
        return self.por_identidade.get(usuario_id)

    async def criar_ou_obter_existente(self, usuario: Usuario) -> tuple[Usuario, bool]:
        existente = self.por_identidade.get(usuario.id)
        if existente is not None:
            return existente, False
        self.por_identidade[usuario.id] = usuario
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
        self.projetos[projeto.id] = projeto
        return projeto, True

    async def buscar_por_id_no_espaco(self, espaco_id: UUID, projeto_id: UUID) -> Projeto | None:
        p = self.projetos.get(projeto_id)
        if p and p.espaco_id == espaco_id:
            return p
        return None

    async def buscar_por_chave_idempotencia(
        self, espaco_id: UUID, chave: ChaveIdempotencia
    ) -> Projeto | None:
        return None

    async def listar_por_espaco(
        self,
        espaco_id: UUID,
        criterios: CriteriosListagemProjetos,
    ) -> ResultadoListagemProjetos:
        todos = [p for p in self.projetos.values() if p.espaco_id == espaco_id]
        total_geral = len(todos)
        total_ativos = sum(1 for p in todos if p.status in STATUS_PROJETO_ATIVOS)

        filtrados = todos
        if criterios.busca:
            termo = criterios.busca.lower()
            filtrados = [p for p in filtrados if termo in p.nome.valor.lower()]
        if criterios.status:
            filtrados = [p for p in filtrados if p.status == criterios.status]
        if criterios.tipo:
            filtrados = [p for p in filtrados if p.tipo == criterios.tipo]

        total_filtrado = len(filtrados)

        # Paginacao em memoria
        inicio = (criterios.pagina - 1) * criterios.tamanho_pagina
        fim = inicio + criterios.tamanho_pagina
        pagina_itens = filtrados[inicio:fim]

        return ResultadoListagemProjetos(
            itens=tuple(pagina_itens),
            total_geral=total_geral,
            total_filtrado=total_filtrado,
            total_ativos=total_ativos,
            pagina=criterios.pagina,
            tamanho_pagina=criterios.tamanho_pagina,
        )


def _criar_caso_de_uso() -> tuple[_RepoUsuariosMemoria, _RepoProjetosMemoria, ListarProjetos]:
    repo_u = _RepoUsuariosMemoria()
    repo_p = _RepoProjetosMemoria()
    leitor = _LeitorEspacoMemoria(repo_u)
    obter_usuario = ObterUsuario(usuarios=repo_u)  # type: ignore[arg-type]
    caso_de_uso = ListarProjetos(
        projetos=repo_p,
        leitor_espaco=leitor,
        obter_usuario=obter_usuario,
    )
    return repo_u, repo_p, caso_de_uso


@pytest.mark.asyncio
async def test_0045_AC_2_seguranca_primeiro_acesso_pendente() -> None:
    repo_u, _, caso_de_uso = _criar_caso_de_uso()
    identidade = _identidade("user_pendente_0045")
    usuario = _usuario(identidade, Email("pendente@neo.app"))
    repo_u.por_identidade[identidade.usuario_id] = usuario

    with pytest.raises(PrimeiroAcessoPendenteError):
        await caso_de_uso.executar(
            identidade,
            espaco_id=uuid4(),
            criterios=CriteriosListagemProjetos(),
        )


@pytest.mark.asyncio
async def test_0045_AC_2_seguranca_espaco_nao_encontrado_ou_terceiro() -> None:
    repo_u, _, caso_de_uso = _criar_caso_de_uso()
    identidade = _identidade("user_ok_0045")
    usuario = _usuario(identidade, Email("ok@neo.app"))
    usuario.concluir_primeiro_acesso(
        nome_exibicao=NomeDeExibicao("User Ok"),
        nome_espaco=NomeDoEspaco("Trabalho Neo"),
        tipo_espaco=TipoEspaco.TRABALHO,
    )
    repo_u.por_identidade[identidade.usuario_id] = usuario

    # Espaco inexistente
    with pytest.raises(EspacoNaoEncontradoError):
        await caso_de_uso.executar(
            identidade,
            espaco_id=uuid4(),
            criterios=CriteriosListagemProjetos(),
        )


@pytest.mark.asyncio
async def test_0045_AC_2_seguranca_tipo_espaco_nao_suportado() -> None:
    repo_u, _, caso_de_uso = _criar_caso_de_uso()
    identidade = _identidade("user_estudos_0049")
    usuario = _usuario(identidade, Email("estudos@neo.app"))
    espaco = usuario.concluir_primeiro_acesso(
        nome_exibicao=NomeDeExibicao("User Pessoal"),
        nome_espaco=NomeDoEspaco("Estudos"),
        tipo_espaco=TipoEspaco.ESTUDOS,
    )
    repo_u.por_identidade[identidade.usuario_id] = usuario
    espaco_pessoal_id = espaco.id

    with pytest.raises(TipoEspacoNaoSuportadoError):
        await caso_de_uso.executar(
            identidade,
            espaco_id=espaco_pessoal_id,
            criterios=CriteriosListagemProjetos(),
        )


@pytest.mark.asyncio
async def test_0045_AC_2_AC_3_AC_7_listagem_com_sucesso_e_contadores() -> None:
    repo_u, repo_p, caso_de_uso = _criar_caso_de_uso()
    identidade = _identidade("user_trabalho_0045")
    usuario = _usuario(identidade, Email("trabalho@neo.app"))
    espaco = usuario.concluir_primeiro_acesso(
        nome_exibicao=NomeDeExibicao("Dev Lead"),
        nome_espaco=NomeDoEspaco("Neo Dev"),
        tipo_espaco=TipoEspaco.TRABALHO,
    )
    repo_u.por_identidade[identidade.usuario_id] = usuario
    espaco_id = espaco.id

    # Cria 3 projetos: 2 ativos e 1 concluido
    p1 = Projeto.criar(
        espaco_id=espaco_id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("Portal Web"),
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
    )
    p2 = Projeto.criar(
        espaco_id=espaco_id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("App Mobile"),
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
    )
    p3 = Projeto.criar(
        espaco_id=espaco_id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("Campanha Q1"),
        tipo=TipoProjeto.MARKETING,
    )
    p3.status = StatusProjeto.CONCLUIDO

    await repo_p.criar_com_configuracao(p1)
    await repo_p.criar_com_configuracao(p2)
    await repo_p.criar_com_configuracao(p3)

    # 1. Listagem sem filtros
    resultado = await caso_de_uso.executar(
        identidade,
        espaco_id=espaco_id,
        criterios=CriteriosListagemProjetos(),
    )
    assert resultado.total_geral == 3
    assert resultado.total_filtrado == 3
    assert resultado.total_ativos == 2
    assert len(resultado.itens) == 3

    # 2. Listagem com busca "Portal"
    res_busca = await caso_de_uso.executar(
        identidade,
        espaco_id=espaco_id,
        criterios=CriteriosListagemProjetos(busca="portal"),
    )
    assert res_busca.total_geral == 3
    assert res_busca.total_filtrado == 1
    assert res_busca.total_ativos == 2
    assert len(res_busca.itens) == 1
    assert res_busca.itens[0].nome.valor == "Portal Web"

    # 3. Listagem filtrada por status concluido
    res_status = await caso_de_uso.executar(
        identidade,
        espaco_id=espaco_id,
        criterios=CriteriosListagemProjetos(status=StatusProjeto.CONCLUIDO),
    )
    assert res_status.total_geral == 3
    assert res_status.total_filtrado == 1
    assert res_status.total_ativos == 2
    assert res_status.itens[0].nome.valor == "Campanha Q1"
