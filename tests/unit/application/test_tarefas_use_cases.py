"""Testes unitarios dos casos de uso de Tarefas (0047)."""

from datetime import date
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

import pytest

from neo.application.tarefas.alterar_status_tarefa import AlterarStatusTarefa
from neo.application.tarefas.criar_tarefa import CriarTarefa
from neo.application.tarefas.dtos import (
    EntradaAlterarStatusTarefa,
    EntradaCriarTarefa,
    EntradaEditarTarefa,
    EntradaListarTarefas,
    EntradaTransferirTarefa,
)
from neo.application.tarefas.editar_tarefa import EditarTarefa
from neo.application.tarefas.excluir_tarefa import ExcluirTarefa
from neo.application.tarefas.listar_tarefas import ListarTarefas
from neo.application.tarefas.obter_tarefa import ObterTarefa
from neo.application.tarefas.transferir_tarefa import TransferirTarefa
from neo.domain.identidade import (
    Email,
    Espaco,
    IdentidadeAutenticada,
    NomeDeExibicao,
    NomeDoEspaco,
    TipoEspaco,
    Usuario,
)
from neo.domain.tarefas.entities import Tarefa
from neo.domain.tarefas.errors import (
    ChaveIdempotenciaTarefaConflitanteError,
    ProjetoSemRecursoTarefasError,
    ProjetoStatusInvalidoParaTarefasError,
    TarefaNaoEncontradaError,
    TransferenciaMesmoProjetoError,
)
from neo.domain.tarefas.ports import (
    LeitorDeProjetosParaTarefas,
    ProjetoResumoTarefas,
    RepositorioDeTarefas,
)
from neo.domain.tarefas.value_objects import (
    CriteriosListagemTarefas,
    IndicadoresTarefas,
    PrioridadeTarefa,
    StatusTarefa,
)


def _identidade(nome: str) -> IdentidadeAutenticada:
    return IdentidadeAutenticada(uuid5(NAMESPACE_URL, nome))


def _usuario(identidade: IdentidadeAutenticada, email: Email) -> Usuario:
    usuario = Usuario.registrar(email=email, senha_hash="hash")
    usuario.id = identidade.usuario_id
    return usuario


class FakeObterUsuario:
    def __init__(self, usuario: Usuario) -> None:
        self.usuario = usuario

    async def executar(self, identidade: IdentidadeAutenticada) -> Usuario:
        return self.usuario


class FakeLeitorDeEspacoParaProjetos:
    def __init__(self, espaco: Espaco | None) -> None:
        self.espaco = espaco

    async def obter_espaco_do_usuario(self, espaco_id: UUID, usuario_id: UUID) -> Espaco | None:
        if self.espaco and self.espaco.id == espaco_id:
            return self.espaco
        return None


class FakeLeitorDeProjetos(LeitorDeProjetosParaTarefas):
    def __init__(self, projetos: list[ProjetoResumoTarefas]) -> None:
        self.projetos = {p.id: p for p in projetos}

    async def obter_projeto_para_tarefas(
        self, espaco_id: UUID, projeto_id: UUID
    ) -> ProjetoResumoTarefas | None:
        p = self.projetos.get(projeto_id)
        if p and p.espaco_id == espaco_id:
            return p
        return None

    async def listar_projetos_elegiveis(self, espaco_id: UUID) -> list[ProjetoResumoTarefas]:
        return [
            p
            for p in self.projetos.values()
            if p.espaco_id == espaco_id and p.elegivel_para_novas_tarefas
        ]


class InMemoryRepositorioDeTarefas(RepositorioDeTarefas):
    def __init__(self) -> None:
        self.tarefas: dict[UUID, Tarefa] = {}

    async def salvar(self, tarefa: Tarefa) -> None:
        self.tarefas[tarefa.id] = tarefa

    async def obter_por_id(self, espaco_id: UUID, tarefa_id: UUID) -> Tarefa | None:
        return self.tarefas.get(tarefa_id)

    async def obter_por_idempotencia(
        self, espaco_id: UUID, chave_idempotencia: str
    ) -> Tarefa | None:
        for t in self.tarefas.values():
            if t.espaco_id == espaco_id and t.chave_idempotencia == chave_idempotencia:
                return t
        return None

    async def listar(
        self, espaco_id: UUID, criterios: CriteriosListagemTarefas
    ) -> tuple[list[Tarefa], int]:
        resultado = list(self.tarefas.values())
        if criterios.projeto_id is not None:
            resultado = [t for t in resultado if t.projeto_id == criterios.projeto_id]
        if criterios.status is not None:
            resultado = [t for t in resultado if t.status == criterios.status]
        if criterios.prioridade is not None:
            resultado = [t for t in resultado if t.prioridade == criterios.prioridade]
        if criterios.busca:
            b = criterios.busca.lower()
            resultado = [
                t
                for t in resultado
                if b in t.titulo.lower() or (t.descricao and b in t.descricao.lower())
            ]

        total = len(resultado)
        inicio = (criterios.pagina - 1) * criterios.tamanho_pagina
        fim = inicio + criterios.tamanho_pagina
        return resultado[inicio:fim], total

    async def obter_indicadores(
        self,
        espaco_id: UUID,
        projeto_id: UUID | None = None,
        data_referencia: date | None = None,
    ) -> IndicadoresTarefas:
        itens = list(self.tarefas.values())
        if projeto_id is not None:
            itens = [t for t in itens if t.projeto_id == projeto_id]

        total = len(itens)
        pendentes = sum(1 for t in itens if t.status == StatusTarefa.PENDENTE)
        em_andamento = sum(1 for t in itens if t.status == StatusTarefa.EM_ANDAMENTO)
        bloqueadas = sum(1 for t in itens if t.status == StatusTarefa.BLOQUEADA)
        concluidas = sum(1 for t in itens if t.status == StatusTarefa.CONCLUIDA)
        canceladas = sum(1 for t in itens if t.status == StatusTarefa.CANCELADA)
        atrasadas = sum(1 for t in itens if t.esta_atrasada(data_referencia))

        return IndicadoresTarefas.calcular(
            total=total,
            pendentes=pendentes,
            em_andamento=em_andamento,
            bloqueadas=bloqueadas,
            concluidas=concluidas,
            canceladas=canceladas,
            atrasadas=atrasadas,
        )

    async def excluir(self, espaco_id: UUID, tarefa_id: UUID) -> None:
        self.tarefas.pop(tarefa_id, None)


@pytest.fixture
def ambiente():
    identidade = _identidade("user_123")
    user = _usuario(identidade, Email("dev@neo.local"))
    espaco = user.concluir_primeiro_acesso(
        NomeDeExibicao("Dev"),
        NomeDoEspaco("Espaço Dev"),
        TipoEspaco.TRABALHO,
    )
    proj1 = ProjetoResumoTarefas(
        id=uuid4(),
        espaco_id=espaco.id,
        nome="Projeto Alfa",
        status="em_andamento",
        recurso_tarefas_habilitado=True,
    )
    proj_desabilitado = ProjetoResumoTarefas(
        id=uuid4(),
        espaco_id=espaco.id,
        nome="Projeto Beta Sem Tarefas",
        status="em_andamento",
        recurso_tarefas_habilitado=False,
    )
    proj_concluido = ProjetoResumoTarefas(
        id=uuid4(),
        espaco_id=espaco.id,
        nome="Projeto Gama Concluído",
        status="concluido",
        recurso_tarefas_habilitado=True,
    )
    proj2 = ProjetoResumoTarefas(
        id=uuid4(),
        espaco_id=espaco.id,
        nome="Projeto Delta",
        status="planejamento",
        recurso_tarefas_habilitado=True,
    )

    repo = InMemoryRepositorioDeTarefas()
    leitor_espaco = FakeLeitorDeEspacoParaProjetos(espaco)
    leitor_proj = FakeLeitorDeProjetos([proj1, proj_desabilitado, proj_concluido, proj2])
    obter_usuario = FakeObterUsuario(user)
    identidade = _identidade("user_123")

    return {
        "user": user,
        "espaco": espaco,
        "proj1": proj1,
        "proj_desabilitado": proj_desabilitado,
        "proj_concluido": proj_concluido,
        "proj2": proj2,
        "repo": repo,
        "leitor_espaco": leitor_espaco,
        "leitor_proj": leitor_proj,
        "obter_usuario": obter_usuario,
        "identidade": identidade,
    }


@pytest.mark.asyncio
async def test_criar_tarefa_sucesso_e_idempotencia(ambiente) -> None:
    caso = CriarTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        leitor_projetos=ambiente["leitor_proj"],
        obter_usuario=ambiente["obter_usuario"],
    )

    entrada = EntradaCriarTarefa(
        espaco_id=ambiente["espaco"].id,
        projeto_id=ambiente["proj1"].id,
        titulo="Criar API",
        descricao="Endpoint de tarefas",
        prioridade="alta",
        status="pendente",
        chave_idempotencia="idemp-1",
    )

    tarefa, criada = await caso.executar(ambiente["identidade"], entrada)
    assert criada is True
    assert tarefa.titulo == "Criar API"
    assert tarefa.prioridade == PrioridadeTarefa.ALTA

    # Repetição idêntica
    tarefa_replay, criada_replay = await caso.executar(ambiente["identidade"], entrada)
    assert criada_replay is False
    assert tarefa_replay.id == tarefa.id

    # Repetição com conflito
    entrada_conflito = EntradaCriarTarefa(
        espaco_id=ambiente["espaco"].id,
        projeto_id=ambiente["proj1"].id,
        titulo="Outro Título",
        chave_idempotencia="idemp-1",
    )
    with pytest.raises(ChaveIdempotenciaTarefaConflitanteError):
        await caso.executar(ambiente["identidade"], entrada_conflito)


@pytest.mark.asyncio
async def test_criar_tarefa_rejeita_projeto_desabilitado_ou_concluido(ambiente) -> None:
    caso = CriarTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        leitor_projetos=ambiente["leitor_proj"],
        obter_usuario=ambiente["obter_usuario"],
    )

    # Recurso desabilitado
    with pytest.raises(ProjetoSemRecursoTarefasError):
        await caso.executar(
            ambiente["identidade"],
            EntradaCriarTarefa(
                espaco_id=ambiente["espaco"].id,
                projeto_id=ambiente["proj_desabilitado"].id,
                titulo="T",
            ),
        )

    # Status concluído
    with pytest.raises(ProjetoStatusInvalidoParaTarefasError):
        await caso.executar(
            ambiente["identidade"],
            EntradaCriarTarefa(
                espaco_id=ambiente["espaco"].id,
                projeto_id=ambiente["proj_concluido"].id,
                titulo="T",
            ),
        )


@pytest.mark.asyncio
async def test_listar_tarefas_e_indicadores(ambiente) -> None:
    criar = CriarTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        leitor_projetos=ambiente["leitor_proj"],
        obter_usuario=ambiente["obter_usuario"],
    )
    await criar.executar(
        ambiente["identidade"],
        EntradaCriarTarefa(
            espaco_id=ambiente["espaco"].id,
            projeto_id=ambiente["proj1"].id,
            titulo="Tarefa 1",
            status="pendente",
        ),
    )
    await criar.executar(
        ambiente["identidade"],
        EntradaCriarTarefa(
            espaco_id=ambiente["espaco"].id,
            projeto_id=ambiente["proj1"].id,
            titulo="Tarefa 2",
            status="concluida",
        ),
    )

    listar = ListarTarefas(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        leitor_projetos=ambiente["leitor_proj"],
        obter_usuario=ambiente["obter_usuario"],
    )
    res = await listar.executar(
        ambiente["identidade"],
        EntradaListarTarefas(espaco_id=ambiente["espaco"].id),
    )
    assert res.total == 2
    assert len(res.itens) == 2
    assert res.indicadores.total == 2
    assert res.indicadores.concluidas == 1
    assert res.indicadores.percentual_conclusao == 50.0


@pytest.mark.asyncio
async def test_alterar_status_e_editar(ambiente) -> None:
    criar = CriarTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        leitor_projetos=ambiente["leitor_proj"],
        obter_usuario=ambiente["obter_usuario"],
    )
    tarefa, _ = await criar.executar(
        ambiente["identidade"],
        EntradaCriarTarefa(
            espaco_id=ambiente["espaco"].id,
            projeto_id=ambiente["proj1"].id,
            titulo="Tarefa Original",
            status="pendente",
        ),
    )

    alterar_status = AlterarStatusTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        obter_usuario=ambiente["obter_usuario"],
    )
    res_status = await alterar_status.executar(
        ambiente["identidade"],
        EntradaAlterarStatusTarefa(
            espaco_id=ambiente["espaco"].id,
            tarefa_id=tarefa.id,
            status="concluida",
        ),
    )
    assert res_status.status == "concluida"
    assert res_status.concluido_em is not None

    editar = EditarTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        obter_usuario=ambiente["obter_usuario"],
    )
    res_edit = await editar.executar(
        ambiente["identidade"],
        EntradaEditarTarefa(
            espaco_id=ambiente["espaco"].id,
            tarefa_id=tarefa.id,
            titulo="Tarefa Editada",
            status="concluida",
            prioridade="urgente",
        ),
    )
    assert res_edit.titulo == "Tarefa Editada"
    assert res_edit.prioridade == "urgente"
    assert res_edit.concluido_em == res_status.concluido_em  # Preservado


@pytest.mark.asyncio
async def test_transferir_tarefa(ambiente) -> None:
    criar = CriarTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        leitor_projetos=ambiente["leitor_proj"],
        obter_usuario=ambiente["obter_usuario"],
    )
    tarefa, _ = await criar.executar(
        ambiente["identidade"],
        EntradaCriarTarefa(
            espaco_id=ambiente["espaco"].id,
            projeto_id=ambiente["proj1"].id,
            titulo="Tarefa a Transferir",
        ),
    )

    transferir = TransferirTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        leitor_projetos=ambiente["leitor_proj"],
        obter_usuario=ambiente["obter_usuario"],
    )

    # Rejeita mesmo projeto
    with pytest.raises(TransferenciaMesmoProjetoError):
        await transferir.executar(
            ambiente["identidade"],
            EntradaTransferirTarefa(
                espaco_id=ambiente["espaco"].id,
                tarefa_id=tarefa.id,
                novo_projeto_id=ambiente["proj1"].id,
            ),
        )

    # Rejeita projeto concluido
    with pytest.raises(ProjetoStatusInvalidoParaTarefasError):
        await transferir.executar(
            ambiente["identidade"],
            EntradaTransferirTarefa(
                espaco_id=ambiente["espaco"].id,
                tarefa_id=tarefa.id,
                novo_projeto_id=ambiente["proj_concluido"].id,
            ),
        )

    # Sucesso para proj2
    res_transf = await transferir.executar(
        ambiente["identidade"],
        EntradaTransferirTarefa(
            espaco_id=ambiente["espaco"].id,
            tarefa_id=tarefa.id,
            novo_projeto_id=ambiente["proj2"].id,
        ),
    )
    assert res_transf.projeto_id == ambiente["proj2"].id


@pytest.mark.asyncio
async def test_excluir_tarefa(ambiente) -> None:
    criar = CriarTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        leitor_projetos=ambiente["leitor_proj"],
        obter_usuario=ambiente["obter_usuario"],
    )
    tarefa, _ = await criar.executar(
        ambiente["identidade"],
        EntradaCriarTarefa(
            espaco_id=ambiente["espaco"].id,
            projeto_id=ambiente["proj1"].id,
            titulo="Tarefa Deletável",
        ),
    )

    excluir = ExcluirTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        obter_usuario=ambiente["obter_usuario"],
    )
    await excluir.executar(ambiente["identidade"], ambiente["espaco"].id, tarefa.id)

    obter = ObterTarefa(
        tarefas=ambiente["repo"],
        leitor_espaco=ambiente["leitor_espaco"],
        obter_usuario=ambiente["obter_usuario"],
    )
    with pytest.raises(TarefaNaoEncontradaError):
        await obter.executar(ambiente["identidade"], ambiente["espaco"].id, tarefa.id)
