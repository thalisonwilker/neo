"""Testes de aceite (E2E) da API de Tarefas (0047, AC-1 a AC-14)."""

from __future__ import annotations

import logging
from uuid import uuid4

import pytest
from test_api_identidade import _ApiTestHarness

from neo.domain.identidade import Email


async def _preparar_espaco_e_projeto(
    h: _ApiTestHarness,
    *,
    sub: str = "user_tarefas",
    email: str = "dev_tarefas@neo.local",
    projeto_nome: str = "Projeto Principal",
    status_projeto: str = "em_andamento",
    recurso_tarefas: bool = True,
) -> tuple[dict[str, str], str, str]:
    h.leitor_email.mapa[sub] = email
    await h.repo_lista.adicionar(Email(email))
    headers = h.headers(h.assinar(sub=sub))
    res_espaco = await h.client.post(
        "/v1/primeiro-acesso",
        json={
            "nome_exibicao": "Dev Tarefas",
            "espaco": {"nome": "Espaço Trabalho", "tipo": "trabalho"},
        },
        headers=headers,
    )
    assert res_espaco.status_code == 201
    espaco_id = str(res_espaco.json()["espacos"][0]["id"])

    res_proj = await h.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={
            "nome": projeto_nome,
            "configuracao": {"tarefas": recurso_tarefas},
        },
        headers=headers,
    )
    assert res_proj.status_code == 201
    projeto_id = str(res_proj.json()["id"])
    return headers, espaco_id, projeto_id


async def test_0047_AC_3_AC_6_criar_tarefa_e_idempotencia(
    api_harness: _ApiTestHarness,
    caplog: pytest.LogCaptureFixture,
) -> None:
    headers, espaco_id, projeto_id = await _preparar_espaco_e_projeto(api_harness)

    # 1. Criar tarefa com sucesso
    with caplog.at_level(logging.INFO, logger="neo.application.tarefas"):
        res = await api_harness.client.post(
            f"/v1/espacos/{espaco_id}/tarefas",
            json={
                "projeto_id": projeto_id,
                "titulo": "  Implementar Autenticação JWT  ",
                "descricao": "Detalhes de segurança",
                "prioridade": "alta",
                "status": "pendente",
                "estimativa_horas": 10.5,
            },
            headers={**headers, "Idempotency-Key": "idemp-tarefa-1"},
        )
    assert res.status_code == 201
    corpo = res.json()
    assert corpo["titulo"] == "Implementar Autenticação JWT"
    assert corpo["projeto_id"] == projeto_id
    assert corpo["prioridade"] == "alta"
    assert corpo["status"] == "pendente"
    assert corpo["concluido_em"] is None
    tarefa_id = corpo["id"]

    # Log de observabilidade sem titulo nem descricao
    assert "evento=TarefaCriada" in caplog.text
    assert "Implementar Autenticação" not in caplog.text

    # 2. Replay idempotente -> 200 OK
    res_replay = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={
            "projeto_id": projeto_id,
            "titulo": "Implementar Autenticação JWT",
            "descricao": "Detalhes de segurança",
            "prioridade": "alta",
            "status": "pendente",
            "estimativa_horas": 10.5,
        },
        headers={**headers, "Idempotency-Key": "idemp-tarefa-1"},
    )
    assert res_replay.status_code == 200
    assert res_replay.json()["id"] == tarefa_id

    # 3. Conflito de idempotencia -> 409 Conflict
    res_conflito = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={
            "projeto_id": projeto_id,
            "titulo": "Titulo Totalmente Diferente",
        },
        headers={**headers, "Idempotency-Key": "idemp-tarefa-1"},
    )
    assert res_conflito.status_code == 409


async def test_0047_AC_6_rejeita_projeto_inexistente_ou_desabilitado(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id, _ = await _preparar_espaco_e_projeto(api_harness)

    # 1. Projeto inexistente -> 404 neutro
    fake_proj_id = str(uuid4())
    res_404 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={"projeto_id": fake_proj_id, "titulo": "Tarefa"},
        headers=headers,
    )
    assert res_404.status_code == 404

    # 2. Criar projeto com tarefas desabilitadas
    res_proj_desab = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={"nome": "Projeto Sem Tarefas", "configuracao": {"tarefas": False}},
        headers=headers,
    )
    proj_desab_id = str(res_proj_desab.json()["id"])

    res_422 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={"projeto_id": proj_desab_id, "titulo": "Tarefa"},
        headers=headers,
    )
    assert res_422.status_code == 422
    assert res_422.json()["erro"] == "projeto_sem_recurso_tarefas"


async def test_0047_AC_7_AC_8_AC_9_listagem_filtros_e_status_inline(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id, projeto_id = await _preparar_espaco_e_projeto(api_harness)

    # Cria tarefa 1
    t1_res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={"projeto_id": projeto_id, "titulo": "Tarefa Alpha", "prioridade": "baixa"},
        headers=headers,
    )
    t1_id = t1_res.json()["id"]

    # Cria tarefa 2
    t2_res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={"projeto_id": projeto_id, "titulo": "Tarefa Beta", "prioridade": "urgente"},
        headers=headers,
    )
    _ = t2_res.json()["id"]

    # Listar consolidado na Home
    res_lista = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/tarefas",
        headers=headers,
    )
    assert res_lista.status_code == 200
    dados = res_lista.json()
    assert dados["total"] == 2
    assert dados["indicadores"]["total"] == 2
    assert dados["indicadores"]["pendentes"] == 2

    # Filtrar por busca
    res_busca = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/tarefas?busca=Alpha",
        headers=headers,
    )
    assert res_busca.status_code == 200
    assert res_busca.json()["total"] == 1
    assert res_busca.json()["itens"][0]["id"] == t1_id

    # Alterar status inline para concluida
    res_status = await api_harness.client.patch(
        f"/v1/espacos/{espaco_id}/tarefas/{t1_id}/status",
        json={"status": "concluida"},
        headers=headers,
    )
    assert res_status.status_code == 200
    assert res_status.json()["status"] == "concluida"
    assert res_status.json()["concluido_em"] is not None

    # Indicadores recalculados: 1 concluida de 2 total -> 50%
    res_ind = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/tarefas/indicadores",
        headers=headers,
    )
    assert res_ind.status_code == 200
    assert res_ind.json()["concluidas"] == 1
    assert res_ind.json()["percentual_conclusao"] == 50.0


async def test_0047_AC_10_AC_11_editar_transferir_e_excluir(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id, proj1_id = await _preparar_espaco_e_projeto(api_harness)

    # Segundo projeto elegivel
    res_p2 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={"nome": "Projeto Destino"},
        headers=headers,
    )
    proj2_id = str(res_p2.json()["id"])

    # Criar tarefa no projeto 1
    t_res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={"projeto_id": proj1_id, "titulo": "Tarefa Movel"},
        headers=headers,
    )
    tarefa_id = t_res.json()["id"]

    # Editar
    res_edit = await api_harness.client.put(
        f"/v1/espacos/{espaco_id}/tarefas/{tarefa_id}",
        json={
            "titulo": "Tarefa Movel Atualizada",
            "descricao": "Nova descricao",
            "prioridade": "alta",
            "status": "pendente",
        },
        headers=headers,
    )
    assert res_edit.status_code == 200
    assert res_edit.json()["titulo"] == "Tarefa Movel Atualizada"

    # Transferir para mesmo projeto -> 422
    res_mesmo = await api_harness.client.patch(
        f"/v1/espacos/{espaco_id}/tarefas/{tarefa_id}/transferir",
        json={"novo_projeto_id": proj1_id},
        headers=headers,
    )
    assert res_mesmo.status_code == 422
    assert res_mesmo.json()["erro"] == "transferencia_mesmo_projeto"

    # Transferir com sucesso para proj2
    res_transf = await api_harness.client.patch(
        f"/v1/espacos/{espaco_id}/tarefas/{tarefa_id}/transferir",
        json={"novo_projeto_id": proj2_id},
        headers=headers,
    )
    assert res_transf.status_code == 200
    assert res_transf.json()["projeto_id"] == proj2_id

    # Excluir tarefa -> 204
    res_del = await api_harness.client.delete(
        f"/v1/espacos/{espaco_id}/tarefas/{tarefa_id}",
        headers=headers,
    )
    assert res_del.status_code == 204

    # Verificar que nao existe mais -> 404
    res_get = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/tarefas/{tarefa_id}",
        headers=headers,
    )
    assert res_get.status_code == 404
