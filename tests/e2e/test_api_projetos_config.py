"""Testes de aceite (E2E) da API de Configuracoes do Modulo Projetos (0046)."""

from __future__ import annotations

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


@pytest.mark.asyncio
async def test_0046_AC_9_seguranca_401_403_404_409_422(api_harness: _ApiTestHarness) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)

    # 401 sem token
    res = await api_harness.client.get(f"/v1/espacos/{espaco_id}/projetos/configuracoes")
    assert res.status_code == 401

    # 403 usuario nao permitido na lista
    h_bloqueado = api_harness.headers(api_harness.assinar(sub="user_intruso"))
    res = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos/configuracoes", headers=h_bloqueado
    )
    assert res.status_code == 403

    # 409 primeiro acesso pendente
    h_pendente, _ = await _preparar_usuario(
        api_harness,
        sub="user_dup",
        email="dup@example.com",
        concluir_primeiro_acesso=False,
    )
    res = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos/configuracoes", headers=h_pendente
    )
    assert res.status_code == 409

    # 404 espaco inexistente ou de terceiro
    res = await api_harness.client.get(
        f"/v1/espacos/{uuid4()}/projetos/configuracoes", headers=headers
    )
    assert res.status_code == 404

    # 422 espaco hobbies (sem Projetos)
    api_harness.leitor_email.mapa["usr_hobbies"] = "hobbies@gmail.com"
    h_hobbies, espaco_hobbies = await _preparar_usuario(
        api_harness,
        sub="usr_hobbies",
        email="hobbies@gmail.com",
        tipo_espaco="hobbies",
    )
    res = await api_harness.client.get(
        f"/v1/espacos/{espaco_hobbies}/projetos/configuracoes", headers=h_hobbies
    )
    assert res.status_code == 422
    assert res.json()["erro"] == "tipo_espaco_nao_suportado"


@pytest.mark.asyncio
async def test_0046_AC_1_AC_4_obter_configuracao_modulo_projetos(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)

    res = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos/configuracoes", headers=headers
    )
    assert res.status_code == 200
    corpo = res.json()

    assert corpo["espaco_id"] == espaco_id
    assert corpo["padroes"]["tipo"] == "desenvolvimento_software"
    assert corpo["padroes"]["ciclo_vida"] == "evolucao_continua"
    assert corpo["padroes"]["metodologia"] == "kanban"
    assert corpo["padroes"]["prioridade"] == "normal"

    assert corpo["recursos_padrao"]["tarefas"] is True
    assert corpo["recursos_padrao"]["controle_financeiro"] is False

    assert corpo["politica_carga_horaria"] == "alerta"
    assert corpo["alertas"]["ativo"] is True
    assert corpo["alertas"]["dias_antecedencia"] == 7

    assert set(corpo["visibilidade"]["status_padrao"]) == {
        "planejamento",
        "em_andamento",
        "pausado",
    }
    assert corpo["arquivamento"]["ativo"] is False

    balanco = corpo["balanco_carga_horaria"]
    assert balanco["meta_semanal_espaco"] == 30.0
    assert balanco["horas_alocadas_projetos"] == 0.0
    assert balanco["horas_disponiveis"] == 30.0
    assert balanco["percentual_comprometimento"] == 0.0
    assert balanco["em_sobrecarga"] is False
    assert balanco["projetos_continuos_sem_meta"] == 0


@pytest.mark.asyncio
async def test_0046_AC_2_AC_3_AC_6_AC_7_AC_8_atualizar_configuracao_modulo(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)

    payload = {
        "padroes": {
            "tipo": "marketing",
            "ciclo_vida": "prazo_definido",
            "metodologia": "scrum",
            "prioridade": "alta",
        },
        "recursos_padrao": {
            "tarefas": True,
            "epicos": False,
            "roadmap": False,
            "controle_horas": True,
            "documentacao": True,
            "controle_financeiro": True,
            "git_deploys": False,
            "agentes_skills": False,
            "workflows_automacoes": False,
        },
        "politica_carga_horaria": "restritiva",
        "alertas": {
            "ativo": True,
            "dias_antecedencia": 15,
            "alerta_prazo_proximo": True,
            "alerta_prazo_vencido": False,
        },
        "visibilidade": {
            "status_padrao": ["em_andamento"],
        },
        "arquivamento": {
            "ativo": True,
            "dias_apos_conclusao": 45,
            "dias_apos_cancelamento": 60,
            "dias_inatividade": 120,
        },
    }

    res = await api_harness.client.put(
        f"/v1/espacos/{espaco_id}/projetos/configuracoes",
        json=payload,
        headers=headers,
    )
    assert res.status_code == 200
    atualizado = res.json()
    assert atualizado["padroes"]["tipo"] == "marketing"
    assert atualizado["politica_carga_horaria"] == "restritiva"
    assert atualizado["alertas"]["dias_antecedencia"] == 15
    assert atualizado["visibilidade"]["status_padrao"] == ["em_andamento"]
    assert atualizado["arquivamento"]["ativo"] is True
    assert atualizado["arquivamento"]["dias_apos_conclusao"] == 45

    # Re-obter para garantir persistencia
    res_get = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos/configuracoes", headers=headers
    )
    assert res_get.status_code == 200
    assert res_get.json()["padroes"]["tipo"] == "marketing"
    assert res_get.json()["politica_carga_horaria"] == "restritiva"


@pytest.mark.asyncio
async def test_0046_validacao_rejeita_status_visibilidade_vazio(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)

    payload = {
        "padroes": {
            "tipo": "marketing",
            "ciclo_vida": "prazo_definido",
            "metodologia": "scrum",
            "prioridade": "alta",
        },
        "recursos_padrao": {
            "tarefas": True,
            "epicos": True,
            "roadmap": True,
            "controle_horas": True,
            "documentacao": True,
            "controle_financeiro": False,
            "git_deploys": False,
            "agentes_skills": False,
            "workflows_automacoes": False,
        },
        "politica_carga_horaria": "livre",
        "alertas": {
            "ativo": True,
            "dias_antecedencia": 7,
            "alerta_prazo_proximo": True,
            "alerta_prazo_vencido": True,
        },
        "visibilidade": {
            "status_padrao": [],  # Invalido! Pelo menos 1 deve ser selecionado
        },
        "arquivamento": {
            "ativo": False,
            "dias_apos_conclusao": 30,
            "dias_apos_cancelamento": 30,
            "dias_inatividade": 90,
        },
    }

    res = await api_harness.client.put(
        f"/v1/espacos/{espaco_id}/projetos/configuracoes",
        json=payload,
        headers=headers,
    )
    assert res.status_code == 422
    assert res.json()["campo"] == "visibilidade_status"


@pytest.mark.asyncio
async def test_0046_AC_5_politica_restritiva_bloqueia_novo_projeto_com_sobrecarga(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _preparar_usuario(api_harness)

    # 1. Aloca 25h em um projeto continuo (meta espaco = 30h)
    p1_res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={
            "nome": "Projeto Base",
            "tipo": "desenvolvimento_software",
            "ciclo_vida": "evolucao_continua",
            "meta_semanal_horas": 25,
        },
        headers=headers,
    )
    assert p1_res.status_code == 201

    # 2. Configura a politica como restritiva
    cfg_res = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/projetos/configuracoes", headers=headers
    )
    assert cfg_res.status_code == 200
    cfg = cfg_res.json()

    cfg["politica_carga_horaria"] = "restritiva"
    put_res = await api_harness.client.put(
        f"/v1/espacos/{espaco_id}/projetos/configuracoes",
        json={
            "padroes": cfg["padroes"],
            "recursos_padrao": cfg["recursos_padrao"],
            "politica_carga_horaria": "restritiva",
            "alertas": cfg["alertas"],
            "visibilidade": cfg["visibilidade"],
            "arquivamento": cfg["arquivamento"],
        },
        headers=headers,
    )
    assert put_res.status_code == 200

    # 3. Tenta criar novo projeto continuo com 10h (totalizaria 35h > 30h) -> 422 sobrecarga_de_horas
    res_bloqueado = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={
            "nome": "Projeto Bloqueado",
            "tipo": "desenvolvimento_software",
            "ciclo_vida": "evolucao_continua",
            "meta_semanal_horas": 10,
        },
        headers=headers,
    )
    assert res_bloqueado.status_code == 422
    corpo_bloq = res_bloqueado.json()
    assert corpo_bloq["erro"] == "sobrecarga_de_horas"
    assert corpo_bloq["campo"] == "meta_semanal_horas"

    # 4. Alocando 5h (totaliza 30h <= 30h) -> 201 Created
    res_permitido = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos",
        json={
            "nome": "Projeto Permitido",
            "tipo": "desenvolvimento_software",
            "ciclo_vida": "evolucao_continua",
            "meta_semanal_horas": 5,
        },
        headers=headers,
    )
    assert res_permitido.status_code == 201
