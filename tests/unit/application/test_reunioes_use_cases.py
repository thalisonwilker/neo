"""Testes unitários dos casos de uso de Reuniões."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from neo.application.reunioes import (
    AlterarStatusReuniao,
    CriarReuniao,
    CriarReuniaoDTO,
    EditarReuniao,
    EditarReuniaoDTO,
    ExcluirReuniao,
    ListarReunioes,
    ObterReuniao,
)
from neo.domain.reunioes import Reuniao, ReuniaoNaoEncontradaError, StatusReuniao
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
        return [p for p in self.projetos.values() if p.espaco_id == espaco_id]


class FakeRepositorioReunioes:
    def __init__(self):
        self.reunioes: dict[UUID, Reuniao] = {}

    async def salvar(self, reuniao: Reuniao) -> None:
        self.reunioes[reuniao.id] = reuniao

    async def obter_por_id(self, reuniao_id: UUID) -> Reuniao | None:
        return self.reunioes.get(reuniao_id)

    async def listar_por_espaco(self, espaco_id: UUID, *, status=None, projeto_id=None):
        res = [r for r in self.reunioes.values() if r.espaco_id == espaco_id]
        if status:
            res = [r for r in res if r.status == status]
        if projeto_id:
            res = [r for r in res if r.projeto_id == projeto_id]
        return sorted(res, key=lambda x: x.data_inicio)

    async def excluir(self, reuniao_id: UUID) -> None:
        self.reunioes.pop(reuniao_id, None)


@pytest.mark.asyncio
async def test_ciclo_completo_reuniao():
    espaco_id = uuid4()
    usuario_id = uuid4()
    projeto_id = uuid4()

    leitor = FakeLeitorProjetos(
        [
            ProjetoResumoTarefas(
                id=projeto_id,
                espaco_id=espaco_id,
                nome="Projeto Beta",
                status="em_andamento",
                recurso_tarefas_habilitado=True,
            )
        ]
    )
    repo = FakeRepositorioReunioes()

    criar_uc = CriarReuniao(repo, leitor)
    listar_uc = ListarReunioes(repo)
    obter_uc = ObterReuniao(repo, leitor)
    editar_uc = EditarReuniao(repo, leitor)
    status_uc = AlterarStatusReuniao(repo, leitor)
    excluir_uc = ExcluirReuniao(repo)

    agora = datetime.now(UTC)
    dto = CriarReuniaoDTO(
        titulo="Alinhamento Semanal",
        data_inicio=agora,
        data_fim=agora + timedelta(minutes=45),
        projeto_id=projeto_id,
        link_url="https://meet.google.com/test-123",
        pauta="Pauta da reunião",
    )

    criada = await criar_uc.executar(espaco_id, usuario_id, dto)
    assert criada.titulo == "Alinhamento Semanal"
    assert criada.status == "agendada"
    assert criada.nome_projeto == "Projeto Beta"

    # Listar
    lista = await listar_uc.executar(espaco_id)
    assert len(lista) == 1

    # Editar
    editada = await editar_uc.executar(
        espaco_id,
        criada.id,
        EditarReuniaoDTO(titulo="Novo Assunto"),
    )
    assert editada.titulo == "Novo Assunto"

    # Marcar Realizada
    realizada = await status_uc.executar(espaco_id, criada.id, StatusReuniao.REALIZADA)
    assert realizada.status == "realizada"

    # Obter
    obtida = await obter_uc.executar(espaco_id, criada.id)
    assert obtida.status == "realizada"

    # Excluir
    await excluir_uc.executar(espaco_id, criada.id)
    with pytest.raises(ReuniaoNaoEncontradaError):
        await obter_uc.executar(espaco_id, criada.id)
