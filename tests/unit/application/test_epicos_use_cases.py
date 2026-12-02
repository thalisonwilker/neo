"""Testes unitários dos casos de uso de Épicos."""

from datetime import date
from uuid import UUID, uuid4

import pytest

from neo.application.epicos import (
    AlterarStatusEpico,
    CriarEpico,
    CriarEpicoDTO,
    EditarEpico,
    EditarEpicoDTO,
    ExcluirEpico,
    ListarEpicos,
    ObterEpico,
)
from neo.domain.epicos import Epico, EpicoNaoEncontradoError, StatusEpico
from neo.domain.tarefas.ports import ProjetoResumoTarefas


class FakeLeitorProjetos:
    def __init__(self, projetos: list[ProjetoResumoTarefas]):
        self.projetos = {p.id: p for p in projetos}

    async def obter_projeto_para_tarefas(self, espaco_id: UUID, projeto_id: UUID):
        p = self.projetos.get(projeto_id)
        if p and p.espaco_id == espaco_id:
            return p
        return None

    async def listar_projetos_elegiveis(self, espaco_id: UUID):
        return [
            p
            for p in self.projetos.values()
            if p.espaco_id == espaco_id and p.elegivel_para_novas_tarefas
        ]


class FakeRepositorioEpicos:
    def __init__(self):
        self.epicos: dict[UUID, Epico] = {}

    async def salvar(self, epico: Epico) -> None:
        self.epicos[epico.id] = epico

    async def obter_por_id(self, epico_id: UUID) -> Epico | None:
        return self.epicos.get(epico_id)

    async def listar_por_espaco(self, espaco_id: UUID, *, projeto_id=None, status=None):
        res = list(self.epicos.values())
        if projeto_id:
            res = [e for e in res if e.projeto_id == projeto_id]
        if status:
            res = [e for e in res if e.status == status]
        return res

    async def listar_por_projeto(self, projeto_id: UUID):
        return [e for e in self.epicos.values() if e.projeto_id == projeto_id]

    async def excluir(self, epico_id: UUID) -> None:
        self.epicos.pop(epico_id, None)


@pytest.mark.asyncio
async def test_criar_e_listar_epicos():
    espaco_id = uuid4()
    projeto_id = uuid4()
    leitor = FakeLeitorProjetos(
        [
            ProjetoResumoTarefas(
                id=projeto_id,
                espaco_id=espaco_id,
                nome="Projeto Alfa",
                status="em_andamento",
                recurso_tarefas_habilitado=True,
            )
        ]
    )
    repo = FakeRepositorioEpicos()

    criar_uc = CriarEpico(repo, leitor)
    listar_uc = ListarEpicos(repo)

    dto = CriarEpicoDTO(
        projeto_id=projeto_id,
        titulo="Épico 1",
        descricao="Descrição do épico",
        data_inicio=date(2026, 12, 1),
        data_alvo=date(2026, 12, 31),
    )

    criado = await criar_uc.executar(espaco_id, dto)
    assert criado.titulo == "Épico 1"
    assert criado.nome_projeto == "Projeto Alfa"
    assert criado.status == "planejamento"

    lista = await listar_uc.executar(espaco_id)
    assert len(lista) == 1
    assert lista[0].id == criado.id


@pytest.mark.asyncio
async def test_editar_alterar_status_e_excluir_epico():
    espaco_id = uuid4()
    projeto_id = uuid4()
    leitor = FakeLeitorProjetos(
        [
            ProjetoResumoTarefas(
                id=projeto_id,
                espaco_id=espaco_id,
                nome="Projeto Alfa",
                status="em_andamento",
                recurso_tarefas_habilitado=True,
            )
        ]
    )
    repo = FakeRepositorioEpicos()

    criar_uc = CriarEpico(repo, leitor)
    obter_uc = ObterEpico(repo, leitor)
    editar_uc = EditarEpico(repo, leitor)
    status_uc = AlterarStatusEpico(repo, leitor)
    excluir_uc = ExcluirEpico(repo, leitor)

    criado = await criar_uc.executar(
        espaco_id,
        CriarEpicoDTO(projeto_id=projeto_id, titulo="Inicial"),
    )

    # Editar
    editado = await editar_uc.executar(
        espaco_id,
        criado.id,
        EditarEpicoDTO(titulo="Novo Título", status=StatusEpico.EM_ANDAMENTO),
    )
    assert editado.titulo == "Novo Título"
    assert editado.status == "em_andamento"

    # Status
    com_status = await status_uc.executar(espaco_id, criado.id, StatusEpico.CONCLUIDO)
    assert com_status.status == "concluido"

    # Obter
    obtido = await obter_uc.executar(espaco_id, criado.id)
    assert obtido.id == criado.id

    # Excluir
    await excluir_uc.executar(espaco_id, criado.id)
    with pytest.raises(EpicoNaoEncontradoError):
        await obter_uc.executar(espaco_id, criado.id)
