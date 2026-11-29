"""Testes de aceite (E2E) da API de Projetos (0044, AC-1 a AC-8)."""

from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

import pytest
from test_api_identidade import _ApiTestHarness

from neo.domain.identidade import Email


async def _preparar_usuario(
    h: _ApiTestHarness,
    *,
    sub: str = "user_ok",
    email: str = "thalyson@gmail.com",
    concluir_primeiro_acesso: bool = True,
    tipo_espaco: str = "trabalho",
) -> tuple[dict[str, str], str]:
    await h.repo_lista.adicionar(Email(email))
    headers = h.headers(h.assinar(sub=sub))
    if not concluir_primeiro_acesso:
        assert (await h.client.get("/v1/me", headers=headers)).status_code == 200
        return headers, ""
    res = await h.client.post(
        "/v1/primeiro-acesso",
        json={"nome_exibicao": "Thalyson", "espaco": {"nome": "Neo", "tipo": tipo_espaco}},
        headers=headers,
    )
    assert res.status_code == 201
    return headers, str(res.json()["espacos"][0]["id"])


async def test_0044_AC_2_AC_3_AC_5_criar_com_apenas_nome_e_recuperar(
    api_harness: _ApiTestHarness,
    caplog: pytest.LogCaptureFixture,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)

    with caplog.at_level(logging.INFO, logger="neo.application.projetos"):
        res = await api_harness.client.post(
            f"/v1/espacos/{espaco_id}/projetos",
            json={"nome": "  Neo ERP  ", "extra": "ignorado"},
            headers={**headers, "Idempotency-Key": "chave-1"},
        )

    assert res.status_code == 201
    corpo = res.json()
    assert corpo["nome"] == "Neo ERP"
    assert corpo["espaco_id"] == espaco_id
    assert corpo["tipo"] == "desenvolvimento_software"
    assert corpo["ciclo_vida"] == "evolucao_continua"
    assert corpo["status"] == "planejamento"
    assert corpo["prioridade"] == "normal"
    assert corpo["metodologia"] == "kanban"
    assert corpo["data_inicio"] is None
    assert corpo["prazo_final"] is None
    assert corpo["data_encerramento"] is None
    assert corpo["configuracao"]["tarefas"] is True
    assert corpo["configuracao"]["git_deploys"] is False

    # Log de observabilidade sem nome do Projeto nem e-mail
    assert "evento=ProjetoCriado" in caplog.text
    assert "Neo ERP" not in caplog.text
    assert "thalyson@gmail.com" not in caplog.text

    # GET projeto + GET configuracao + GET /v1/me com projetos_ativos real
    projeto_id = corpo["id"]
    res_get = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos/{projeto_id}",
        headers=headers,
    )
    assert res_get.status_code == 200
    assert res_get.json()["id"] == projeto_id

    res_cfg = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos/{projeto_id}/configuracao",
        headers=headers,
    )
    assert res_cfg.status_code == 200
    assert res_cfg.json()["projeto_id"] == projeto_id

    res_me = await api_harness.client.get("/v1/me", headers=headers)
    assert res_me.status_code == 200
    assert res_me.json()["espacos"][0]["projetos_ativos"] == 1


async def test_0044_AC_3_AC_4_prazo_definido_e_recursos_personalizados(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)
    res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={
            "nome": "Campanha Q4",
            "descricao": "  Lançamento anual  ",
            "objetivo": "  Dobrar leads  ",
            "tipo": "marketing",
            "ciclo_vida": "prazo_definido",
            "prioridade": "alta",
            "metodologia": "scrum",
            "data_inicio": "2026-12-01",
            "prazo_final": "2026-12-20",
            "estimativa_horas": 120.5,
            "configuracao": {
                "tarefas": False,
                "epicos": False,
                "roadmap": False,
                "controle_horas": False,
                "documentacao": False,
                "controle_financeiro": True,
                "git_deploys": True,
                "agentes_skills": True,
                "workflows_automacoes": True,
            },
        },
        headers=headers,
    )
    assert res.status_code == 201
    corpo = res.json()
    assert corpo["ciclo_vida"] == "prazo_definido"
    assert corpo["data_inicio"] == "2026-12-01"
    assert corpo["prazo_final"] == "2026-12-20"
    assert corpo["estimativa_horas"] == 120.5
    assert corpo["configuracao"]["tarefas"] is False
    assert corpo["configuracao"]["workflows_automacoes"] is True


async def test_0044_AC_5_idempotencia_replay_200_conflito_409_e_homonimos(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)

    # Mesma chave + mesmo payload -> 200 OK
    res1 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={"nome": "Core"},
        headers={**headers, "Idempotency-Key": "k-1"},
    )
    assert res1.status_code == 201

    res_replay = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={"nome": "  Core  "},
        headers={**headers, "Idempotency-Key": "k-1"},
    )
    assert res_replay.status_code == 200
    assert res_replay.json()["id"] == res1.json()["id"]

    # Mesma chave + payload diferente -> 409 idempotencia_conflitante
    res_conflito = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={"nome": "Outro Nome"},
        headers={**headers, "Idempotency-Key": "k-1"},
    )
    assert res_conflito.status_code == 409
    assert res_conflito.json()["erro"] == "idempotencia_conflitante"

    # Mesmo nome com outra chave -> cria normalmente (201)
    res2 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={"nome": "Core"},
        headers={**headers, "Idempotency-Key": "k-2"},
    )
    assert res2.status_code == 201
    assert res2.json()["id"] != res1.json()["id"]


@pytest.mark.parametrize(
    ("corpo", "campo"),
    [
        ({"nome": ""}, "nome"),
        ({"nome": "   "}, "nome"),
        ({"nome": "x" * 101}, "nome"),
        ({"nome": "Ok", "descricao": "d" * 2001}, "descricao"),
        ({"nome": "Ok", "objetivo": "o" * 1001}, "objetivo"),
        ({"nome": "Ok", "tipo": "invalido"}, "tipo"),
        ({"nome": "Ok", "ciclo_vida": "sem_fim"}, "ciclo_vida"),
        ({"nome": "Ok", "prioridade": "critica"}, "prioridade"),
        ({"nome": "Ok", "metodologia": "waterfall"}, "metodologia"),
        (
            {"nome": "Ok", "ciclo_vida": "evolucao_continua", "prazo_final": "2026-12-31"},
            "prazo_final",
        ),
        (
            {"nome": "Ok", "ciclo_vida": "prazo_definido", "meta_semanal_horas": 10},
            "meta_semanal_horas",
        ),
        (
            {
                "nome": "Ok",
                "ciclo_vida": "prazo_definido",
                "data_inicio": "2026-12-10",
                "prazo_final": "2026-12-01",
            },
            "prazo_final",
        ),
        ({"nome": "Ok", "estimativa_horas": -1}, "estimativa_horas"),
        ({"nome": "Ok", "estimativa_horas": True}, "estimativa_horas"),
        ({"nome": "Ok", "meta_semanal_horas": 168.5}, "meta_semanal_horas"),
        ({"nome": "Ok", "meta_semanal_horas": True}, "meta_semanal_horas"),
    ],
)
async def test_0044_AC_2_AC_3_validacoes_422(
    api_harness: _ApiTestHarness,
    corpo: dict[str, Any],
    campo: str,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)
    res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json=corpo,
        headers=headers,
    )
    assert res.status_code == 422
    assert res.json()["erro"] == "dados_invalidos"
    assert res.json()["campo"] == campo


async def test_0044_AC_1_AC_6_seguranca_isolamento_e_diferenciacao_404(
    api_harness: _ApiTestHarness,
) -> None:
    # 401 sem token
    res_401 = await api_harness.client.post(f"/v1/espacos/{uuid4()}/projetos", json={"nome": "X"})
    assert res_401.status_code == 401

    # 403 fora da lista de permissao
    token_nao_autorizado = api_harness.assinar(sub="user_dup")
    res_403 = await api_harness.client.post(
        f"/v1/espacos/{uuid4()}/projetos",
        json={"nome": "X"},
        headers=api_harness.headers(token_nao_autorizado),
    )
    assert res_403.status_code == 403

    # 409 primeiro acesso pendente
    headers_pendente, _ = await _preparar_usuario(
        api_harness,
        sub="user_intruso",
        email="intruso@example.com",
        concluir_primeiro_acesso=False,
    )
    res_409 = await api_harness.client.post(
        f"/v1/espacos/{uuid4()}/projetos",
        json={"nome": "X"},
        headers=headers_pendente,
    )
    assert res_409.status_code == 409

    # Usuario A com 2 Espacos (Trabalho e Estudos)
    headers_a, espaco_trab_a = await _preparar_usuario(api_harness)
    res_est = await api_harness.client.post(
        "/v1/espacos",
        json={"nome": "Estudos", "tipo": "estudos"},
        headers=headers_a,
    )
    assert res_est.status_code == 201
    espaco_est_a = res_est.json()["id"]

    res_trab_2 = await api_harness.client.post(
        "/v1/espacos",
        json={"nome": "Consultoria", "tipo": "trabalho"},
        headers=headers_a,
    )
    assert res_trab_2.status_code == 201
    espaco_trab_a2 = res_trab_2.json()["id"]

    # Criar em Espaco de tipo nao suportado -> 422 tipo_espaco_nao_suportado
    res_tipo_err = await api_harness.client.post(
        f"/v1/espacos/{espaco_est_a}/projetos",
        json={"nome": "Invalido"},
        headers=headers_a,
    )
    assert res_tipo_err.status_code == 422
    assert res_tipo_err.json()["erro"] == "tipo_espaco_nao_suportado"

    # Criar Projeto no Trabalho A
    res_proj = await api_harness.client.post(
        f"/v1/espacos/{espaco_trab_a}/projetos",
        json={"nome": "Secreto"},
        headers=headers_a,
    )
    assert res_proj.status_code == 201
    proj_id = res_proj.json()["id"]

    # Espaco valido do Usuario A, Projeto de outro Espaco (Trabalho A2) ou inexistente -> 404 projeto_nao_encontrado
    res_cross_espaco = await api_harness.client.get(
        f"/v1/espacos/{espaco_trab_a2}/projetos/{proj_id}",
        headers=headers_a,
    )
    assert res_cross_espaco.status_code == 404
    assert res_cross_espaco.json()["erro"] == "projeto_nao_encontrado"

    res_proj_invalido = await api_harness.client.get(
        f"/v1/espacos/{espaco_trab_a}/projetos/nao-e-uuid",
        headers=headers_a,
    )
    assert res_proj_invalido.status_code == 404
    assert res_proj_invalido.json()["erro"] == "projeto_nao_encontrado"

    # Espaco de terceiro ou UUID invalido -> 404 espaco_nao_encontrado
    api_harness.leitor_email.mapa["user_b"] = "b@example.com"
    headers_b, _ = await _preparar_usuario(api_harness, sub="user_b", email="b@example.com")

    res_terceiro_post = await api_harness.client.post(
        f"/v1/espacos/{espaco_trab_a}/projetos",
        json={"nome": "Invasao"},
        headers=headers_b,
    )
    assert res_terceiro_post.status_code == 404
    assert res_terceiro_post.json()["erro"] == "espaco_nao_encontrado"

    res_terceiro_get = await api_harness.client.get(
        f"/v1/espacos/{espaco_trab_a}/projetos/{proj_id}",
        headers=headers_b,
    )
    assert res_terceiro_get.status_code == 404
    assert res_terceiro_get.json()["erro"] == "espaco_nao_encontrado"

    res_uuid_err = await api_harness.client.get(
        f"/v1/espacos/invalido/projetos/{proj_id}",
        headers=headers_b,
    )
    assert res_uuid_err.status_code == 404
    assert res_uuid_err.json()["erro"] == "espaco_nao_encontrado"


async def test_0045_AC_2_AC_4_listar_projetos_seguranca_e_paginacao_invalida(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)

    # 401: sem auth
    res_401 = await api_harness.client.get(f"/v1/espacos/{espaco_id}/projetos")
    assert res_401.status_code == 401

    # 404: espaco inexistente ou de terceiro
    res_404 = await api_harness.client.get(
        f"/v1/espacos/{uuid4()}/projetos",
        headers=headers,
    )
    assert res_404.status_code == 404
    assert res_404.json()["erro"] == "espaco_nao_encontrado"

    # 409: primeiro acesso pendente
    headers_pendente = api_harness.headers(api_harness.assinar(sub="pendente_0045"))
    await api_harness.repo_lista.adicionar(Email("pendente_0045@neo.app"))
    api_harness.leitor_email.mapa["pendente_0045"] = "pendente_0045@neo.app"
    await api_harness.client.get("/v1/me", headers=headers_pendente)
    res_409 = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos",
        headers=headers_pendente,
    )
    assert res_409.status_code == 409
    assert res_409.json()["erro"] == "primeiro_acesso_pendente"

    # 422: espaco do tipo pessoal
    api_harness.leitor_email.mapa["u_pessoal"] = "pessoal@neo.app"
    headers_pessoal, espaco_pessoal = await _preparar_usuario(
        api_harness,
        sub="u_pessoal",
        email="pessoal@neo.app",
        tipo_espaco="pessoal",
    )
    res_422_espaco = await api_harness.client.get(
        f"/v1/espacos/{espaco_pessoal}/projetos",
        headers=headers_pessoal,
    )
    assert res_422_espaco.status_code == 422
    assert res_422_espaco.json()["erro"] == "tipo_espaco_nao_suportado"

    # 422: paginacao invalida (pagina=0 ou tamanho_pagina > 100)
    res_p0 = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos?pagina=0",
        headers=headers,
    )
    assert res_p0.status_code == 422

    res_t101 = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos?tamanho_pagina=101",
        headers=headers,
    )
    assert res_t101.status_code == 422


async def test_0045_AC_2_AC_3_AC_7_listar_projetos_filtros_e_contadores(
    api_harness: _ApiTestHarness,
) -> None:
    api_harness.leitor_email.mapa["u_filtro_0045"] = "filtro@neo.app"
    headers, espaco_id = await _preparar_usuario(
        api_harness, sub="u_filtro_0045", email="filtro@neo.app"
    )

    # Cria 3 projetos:
    # 1. "Dashboard de Vendas" (comercial, em_andamento)
    # 2. "API Core" (desenvolvimento_software, planejamento)
    # 3. "Pesquisa de Usuários" (pesquisa, concluido)
    await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={
            "nome": "Dashboard de Vendas",
            "tipo": "comercial",
            "prioridade": "alta",
        },
        headers=headers,
    )
    await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={
            "nome": "API Core",
            "tipo": "desenvolvimento_software",
            "prioridade": "normal",
        },
        headers=headers,
    )
    res_p3 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={
            "nome": "Pesquisa de Usuários",
            "tipo": "pesquisa",
            "prioridade": "baixa",
        },
        headers=headers,
    )
    p3_id = res_p3.json()["id"]

    # Concluir o projeto 3 no banco para testar contagem de ativos
    from uuid import UUID

    from sqlalchemy import update

    from neo.infrastructure.db.models import ProjetoORM
    async with api_harness.app.state.repo_projetos._session_factory() as session, session.begin():
        await session.execute(
            update(ProjetoORM)
            .where(ProjetoORM.id == UUID(p3_id))
            .values(status="concluido")
        )

    # 1. Listagem completa: 3 geral, 3 filtrado, 2 ativos
    res_todos = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos",
        headers=headers,
    )
    assert res_todos.status_code == 200
    dados = res_todos.json()
    assert dados["total_geral"] == 3
    assert dados["total_filtrado"] == 3
    assert dados["total_ativos"] == 2
    assert len(dados["itens"]) == 3
    assert dados["pagina"] == 1
    assert dados["tamanho_pagina"] == 20
    assert dados["total_paginas"] == 1

    # 2. Busca textual case-insensitive ("vendas")
    res_busca = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos?busca=vendas",
        headers=headers,
    )
    assert res_busca.status_code == 200
    dados_busca = res_busca.json()
    assert dados_busca["total_geral"] == 3
    assert dados_busca["total_filtrado"] == 1
    assert dados_busca["total_ativos"] == 2
    assert len(dados_busca["itens"]) == 1
    assert dados_busca["itens"][0]["nome"] == "Dashboard de Vendas"

    # 3. Filtro por tipo (desenvolvimento_software)
    res_tipo = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos?tipo=desenvolvimento_software",
        headers=headers,
    )
    assert res_tipo.status_code == 200
    assert res_tipo.json()["total_filtrado"] == 1
    assert res_tipo.json()["itens"][0]["nome"] == "API Core"

    # 4. Ordenacao deterministica por nome ASC
    res_ord = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos?ordenar_por=nome&ordem=asc",
        headers=headers,
    )
    assert res_ord.status_code == 200
    nomes = [item["nome"] for item in res_ord.json()["itens"]]
    assert nomes == ["API Core", "Dashboard de Vendas", "Pesquisa de Usuários"]

    # 5. Paginacao com tamanho 2
    res_pag = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos?pagina=1&tamanho_pagina=2&ordenar_por=nome&ordem=asc",
        headers=headers,
    )
    assert res_pag.status_code == 200
    assert len(res_pag.json()["itens"]) == 2
    assert res_pag.json()["total_paginas"] == 2

