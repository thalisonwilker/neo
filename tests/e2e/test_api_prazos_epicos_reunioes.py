"""Testes de aceite (E2E) da API de Prazos, Épicos e Reuniões (0048, AC-1 a AC-12)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from test_api_identidade import _ApiTestHarness

from neo.domain.identidade import Email

FUSO_SP = ZoneInfo("America/Sao_Paulo")


async def _preparar_espaco_e_projeto(
    h: _ApiTestHarness,
    *,
    sub: str = "user_prazos_epicos",
    email: str = "dev_0048@neo.local",
    projeto_nome: str = "Projeto Inovação",
    recurso_tarefas: bool = True,
) -> tuple[dict[str, str], str, str]:
    h.leitor_email.mapa[sub] = email
    await h.repo_lista.adicionar(Email(email))
    headers = h.headers(h.assinar(sub=sub))
    res_espaco = await h.client.post(
        "/v1/primeiro-acesso",
        json={
            "nome_exibicao": "Dev 0048",
            "espaco": {"nome": "Espaço Principal", "tipo": "trabalho"},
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


async def test_0048_epicos_crud_e_vinculo_tarefas(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id, projeto_id = await _preparar_espaco_e_projeto(api_harness)

    # 1. Criar Épico
    payload_epico = {
        "projeto_id": projeto_id,
        "titulo": "Épico Fundacional",
        "descricao": "Arquitetura base do sistema",
        "status": "planejamento",
        "data_inicio": "2026-12-01",
        "data_alvo": "2026-12-31",
    }

    res_criar = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/epicos",
        json=payload_epico,
        headers=headers,
    )
    assert res_criar.status_code == 201
    dados_epico = res_criar.json()
    epico_id = dados_epico["id"]
    assert dados_epico["titulo"] == "Épico Fundacional"
    assert dados_epico["percentual_conclusao"] == 0
    assert dados_epico["total_tarefas"] == 0

    # 2. Criar tarefas vinculadas ao épico
    res_t1 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={
            "projeto_id": projeto_id,
            "titulo": "Tarefa 1 do Épico",
            "epico_id": epico_id,
            "status": "concluida",
        },
        headers=headers,
    )
    assert res_t1.status_code == 201

    res_t2 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={
            "projeto_id": projeto_id,
            "titulo": "Tarefa 2 do Épico",
            "epico_id": epico_id,
            "status": "pendente",
        },
        headers=headers,
    )
    assert res_t2.status_code == 201
    t2_id = res_t2.json()["id"]

    # 3. Listar épicos e verificar progresso (1 concluída de 2 = 50%)
    res_listar = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/epicos",
        headers=headers,
    )
    assert res_listar.status_code == 200
    epicos = res_listar.json()
    assert len(epicos) == 1
    assert epicos[0]["id"] == epico_id
    assert epicos[0]["total_tarefas"] == 2
    assert epicos[0]["tarefas_concluidas"] == 1
    assert epicos[0]["percentual_conclusao"] == 50.0

    # 4. Obter épico por ID
    res_obter = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/epicos/{epico_id}",
        headers=headers,
    )
    assert res_obter.status_code == 200
    assert res_obter.json()["titulo"] == "Épico Fundacional"

    # 5. Editar épico
    res_editar = await api_harness.client.put(
        f"/v1/espacos/{espaco_id}/epicos/{epico_id}",
        json={
            "titulo": "Épico Fundacional Atualizado",
            "descricao": "Nova descrição",
            "data_inicio": "2026-12-05",
            "data_alvo": "2027-01-15",
        },
        headers=headers,
    )
    assert res_editar.status_code == 200
    assert res_editar.json()["titulo"] == "Épico Fundacional Atualizado"

    # 6. Alterar status do épico
    res_status = await api_harness.client.patch(
        f"/v1/espacos/{espaco_id}/epicos/{epico_id}/status",
        json={"status": "em_andamento"},
        headers=headers,
    )
    assert res_status.status_code == 200
    assert res_status.json()["status"] == "em_andamento"

    # 7. Excluir épico e verificar desacoplamento das tarefas (ON DELETE SET NULL)
    res_del = await api_harness.client.delete(
        f"/v1/espacos/{espaco_id}/epicos/{epico_id}",
        headers=headers,
    )
    assert res_del.status_code == 204

    # Tarefa 2 continua existindo, mas com epico_id nulo
    res_t2_check = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/tarefas/{t2_id}",
        headers=headers,
    )
    assert res_t2_check.status_code == 200
    assert res_t2_check.json()["epico_id"] is None


async def test_0048_reunioes_crud_e_filtros(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id, projeto_id = await _preparar_espaco_e_projeto(api_harness)

    # 1. Criar Reunião
    payload_reuniao = {
        "projeto_id": projeto_id,
        "titulo": "Alinhamento Estratégico",
        "data_inicio": "2026-12-01T10:00:00",
        "data_fim": "2026-12-01T11:00:00",
        "link_url": "https://meet.google.com/abc-defg-hij",
        "pauta": "Pauta de alinhamento com a equipe.",
        "status": "agendada",
    }
    res_criar = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/reunioes",
        json=payload_reuniao,
        headers=headers,
    )
    assert res_criar.status_code == 201
    reuniao_id = res_criar.json()["id"]
    assert res_criar.json()["titulo"] == "Alinhamento Estratégico"
    assert res_criar.json()["link_url"] == "https://meet.google.com/abc-defg-hij"

    # 2. Criar segunda reunião sem projeto (geral do espaço)
    res_geral = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/reunioes",
        json={
            "titulo": "Reunião Geral Semanal",
            "data_inicio": "2026-12-02T14:00:00",
            "data_fim": "2026-12-02T15:00:00",
            "status": "agendada",
        },
        headers=headers,
    )
    assert res_geral.status_code == 201
    assert res_geral.json()["projeto_id"] is None

    # 3. Listar reuniões
    res_listar = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/reunioes",
        headers=headers,
    )
    assert res_listar.status_code == 200
    reunioes = res_listar.json()
    assert len(reunioes) == 2

    # Filtro por status
    res_filtro_status = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/reunioes?status=realizada",
        headers=headers,
    )
    assert res_filtro_status.status_code == 200
    assert len(res_filtro_status.json()) == 0

    # 4. Obter e Editar
    res_obter = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/reunioes/{reuniao_id}",
        headers=headers,
    )
    assert res_obter.status_code == 200
    assert res_obter.json()["titulo"] == "Alinhamento Estratégico"

    res_editar = await api_harness.client.put(
        f"/v1/espacos/{espaco_id}/reunioes/{reuniao_id}",
        json={
            "titulo": "Alinhamento Estratégico Modificado",
            "data_inicio": "2026-12-01T10:30:00",
            "data_fim": "2026-12-01T11:30:00",
            "link_url": "https://teams.microsoft.com/l/meetup-join/123",
            "pauta": "Pauta modificada.",
        },
        headers=headers,
    )
    assert res_editar.status_code == 200
    assert res_editar.json()["titulo"] == "Alinhamento Estratégico Modificado"

    # 5. Alterar Status
    res_alt_status = await api_harness.client.patch(
        f"/v1/espacos/{espaco_id}/reunioes/{reuniao_id}/status",
        json={"status": "realizada"},
        headers=headers,
    )
    assert res_alt_status.status_code == 200
    assert res_alt_status.json()["status"] == "realizada"

    # 6. Excluir Reunião
    res_del = await api_harness.client.delete(
        f"/v1/espacos/{espaco_id}/reunioes/{reuniao_id}",
        headers=headers,
    )
    assert res_del.status_code == 204


async def test_0048_prazos_consolidados_e_indicadores(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id, projeto_id = await _preparar_espaco_e_projeto(api_harness)

    agora = datetime.now(FUSO_SP)
    hoje_str = agora.strftime("%Y-%m-%d")

    # Tarefa atrasada (ontem)
    res_atrasada = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={
            "projeto_id": projeto_id,
            "titulo": "Tarefa Atrasada",
            "prazo_final": "2020-01-01",
            "status": "pendente",
        },
        headers=headers,
    )
    assert res_atrasada.status_code == 201

    # Tarefa hoje
    res_hoje = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={
            "projeto_id": projeto_id,
            "titulo": "Tarefa Vence Hoje",
            "prazo_final": hoje_str,
            "status": "em_andamento",
        },
        headers=headers,
    )
    assert res_hoje.status_code == 201

    # Tarefa sem prazo (não deve constar nos prazos consolidados)
    res_sem_prazo = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={
            "projeto_id": projeto_id,
            "titulo": "Tarefa Sem Prazo",
            "status": "pendente",
        },
        headers=headers,
    )
    assert res_sem_prazo.status_code == 201

    # Consultar prazos consolidados
    res_prazos = await api_harness.client.get(
        f"/v1/espacos/{espaco_id}/prazos",
        headers=headers,
    )
    assert res_prazos.status_code == 200
    dados = res_prazos.json()

    # Indicadores consolidados
    assert dados["total_com_prazo"] == 2
    assert dados["total_atrasadas"] >= 1
    assert dados["total_hoje"] >= 1

    # Seções
    assert len(dados["atrasadas"]) >= 1
    assert any(t["titulo"] == "Tarefa Atrasada" for t in dados["atrasadas"])
    assert any(t["titulo"] == "Tarefa Vence Hoje" for t in dados["vencem_hoje"])


async def test_0048_seguranca_isolamento_multi_tenant_e_validacoes(
    api_harness: _ApiTestHarness,
) -> None:
    headers_u1, espaco_1, proj_1 = await _preparar_espaco_e_projeto(
        api_harness,
        sub="user_1",
        email="user_1@neo.local",
    )
    headers_u2, _espaco_2, _ = await _preparar_espaco_e_projeto(
        api_harness,
        sub="user_2",
        email="user_2@neo.local",
    )

    # 1. Sem autenticação (401)
    res_401 = await api_harness.client.get(f"/v1/espacos/{espaco_1}/prazos")
    assert res_401.status_code == 401

    # 2. Criar épico em espaço alheio -> 404 neutro
    res_404_epico = await api_harness.client.post(
        f"/v1/espacos/{espaco_1}/epicos",
        json={
            "projeto_id": proj_1,
            "titulo": "Ataque Multi-tenant",
        },
        headers=headers_u2,
    )
    assert res_404_epico.status_code == 404

    # 3. Criar reunião com data_fim menor que data_inicio -> 422
    res_422 = await api_harness.client.post(
        f"/v1/espacos/{espaco_1}/reunioes",
        json={
            "titulo": "Reunião Temporal Inválida",
            "data_inicio": "2026-12-01T15:00:00",
            "data_fim": "2026-12-01T14:00:00",
        },
        headers=headers_u1,
    )
    assert res_422.status_code == 422
