"""Testes de aceite (E2E) 0049: Projetos em Trabalho/Pessoal e Tarefas avulsas em Estudos/Hobbies."""

from __future__ import annotations

from uuid import uuid4

import pytest
from test_api_identidade import _ApiTestHarness

from neo.domain.identidade import Email


async def _espaco(h: _ApiTestHarness, *, sub: str, tipo: str) -> tuple[dict[str, str], str]:
    email = f"{sub}@neo.local"
    h.leitor_email.mapa[sub] = email
    await h.repo_lista.adicionar(Email(email))
    headers = h.headers(h.assinar(sub=sub))
    res = await h.client.post(
        "/v1/primeiro-acesso",
        json={"nome_exibicao": "Dev", "espaco": {"nome": f"Espaço {tipo}", "tipo": tipo}},
        headers=headers,
    )
    assert res.status_code == 201
    return headers, str(res.json()["espacos"][0]["id"])


async def test_0049_AC_1_pessoal_cria_projeto_e_tarefa_vinculada(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _espaco(api_harness, sub="u_pessoal_0049", tipo="pessoal")
    res_proj = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos", json={"nome": "Reformar a casa"}, headers=headers
    )
    assert res_proj.status_code == 201
    projeto_id = res_proj.json()["id"]

    res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={"projeto_id": projeto_id, "titulo": "Pintar sala"},
        headers=headers,
    )
    assert res.status_code == 201
    assert res.json()["projeto_id"] == projeto_id

    res_sem = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas", json={"titulo": "Sem projeto"}, headers=headers
    )
    assert res_sem.status_code == 422


@pytest.mark.parametrize("tipo", ["estudos", "hobbies"])
async def test_0049_AC_2_estudos_e_hobbies_tem_tarefas_avulsas(
    api_harness: _ApiTestHarness, tipo: str
) -> None:
    headers, espaco_id = await _espaco(api_harness, sub=f"u_{tipo}_0049", tipo=tipo)

    res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={"titulo": "Estudar capítulo 1", "prioridade": "alta"},
        headers=headers,
    )
    assert res.status_code == 201
    tarefa = res.json()
    assert tarefa["projeto_id"] is None
    assert tarefa["nome_projeto"] is None

    res_lista = await api_harness.client.get(f"/v1/espacos/{espaco_id}/tarefas", headers=headers)
    assert res_lista.status_code == 200
    assert res_lista.json()["total"] == 1
    assert res_lista.json()["indicadores"]["total"] == 1

    res_status = await api_harness.client.patch(
        f"/v1/espacos/{espaco_id}/tarefas/{tarefa['id']}/status",
        json={"status": "concluida"},
        headers=headers,
    )
    assert res_status.status_code == 200
    assert res_status.json()["concluido_em"] is not None

    # Projetos nao existem nesses tipos de Espaco.
    res_proj = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/projetos", json={"nome": "Nao pode"}, headers=headers
    )
    assert res_proj.status_code == 422
    assert res_proj.json()["erro"] == "tipo_espaco_nao_suportado"


async def test_0049_AC_3_tarefa_avulsa_rejeita_projeto_e_idempotencia(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco_id = await _espaco(api_harness, sub="u_estudos_idem_0049", tipo="estudos")

    res_proj = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas",
        json={"titulo": "X", "projeto_id": str(uuid4())},
        headers=headers,
    )
    assert res_proj.status_code == 422

    h = {**headers, "Idempotency-Key": "avulsa-1"}
    corpo = {"titulo": "Revisar anotações"}
    r1 = await api_harness.client.post(f"/v1/espacos/{espaco_id}/tarefas", json=corpo, headers=h)
    r2 = await api_harness.client.post(f"/v1/espacos/{espaco_id}/tarefas", json=corpo, headers=h)
    assert r1.status_code == 201
    assert r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]

    r3 = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas", json={"titulo": "Outro"}, headers=h
    )
    assert r3.status_code == 409


@pytest.mark.parametrize("tipo", ["pessoal", "estudos", "hobbies"])
async def test_0049_AC_8_prazos_disponiveis_fora_do_trabalho(
    api_harness: _ApiTestHarness, tipo: str
) -> None:
    headers, espaco_id = await _espaco(api_harness, sub=f"u_prazos_{tipo}", tipo=tipo)
    corpo: dict[str, object] = {"titulo": "Entregar trabalho", "prazo_final": "2020-01-01"}
    if tipo == "pessoal":
        res_proj = await api_harness.client.post(
            f"/v1/espacos/{espaco_id}/projetos", json={"nome": "Casa"}, headers=headers
        )
        corpo["projeto_id"] = res_proj.json()["id"]
    res = await api_harness.client.post(
        f"/v1/espacos/{espaco_id}/tarefas", json=corpo, headers=headers
    )
    assert res.status_code == 201

    res_prazos = await api_harness.client.get(f"/v1/espacos/{espaco_id}/prazos", headers=headers)
    assert res_prazos.status_code == 200
    dados = res_prazos.json()
    assert dados["total_atrasadas"] == 1
    assert dados["atrasadas"][0]["titulo"] == "Entregar trabalho"


async def test_0049_AC_9_projetos_elegiveis_por_tipo_de_espaco(
    api_harness: _ApiTestHarness,
) -> None:
    headers, pessoal = await _espaco(api_harness, sub="u_elegiveis_pessoal", tipo="pessoal")
    res_proj = await api_harness.client.post(
        f"/v1/espacos/{pessoal}/projetos", json={"nome": "Reformar a casa"}, headers=headers
    )
    assert res_proj.status_code == 201

    res = await api_harness.client.get(
        f"/v1/espacos/{pessoal}/tarefas/projetos-elegiveis", headers=headers
    )
    assert res.status_code == 200
    assert [p["nome"] for p in res.json()] == ["Reformar a casa"]
    assert res.json()[0]["recurso_tarefas_habilitado"] is True

    headers_e, estudos = await _espaco(api_harness, sub="u_elegiveis_estudos", tipo="estudos")
    res_e = await api_harness.client.get(
        f"/v1/espacos/{estudos}/tarefas/projetos-elegiveis", headers=headers_e
    )
    assert res_e.status_code == 200
    assert res_e.json() == []

    res_404 = await api_harness.client.get(
        f"/v1/espacos/{uuid4()}/tarefas/projetos-elegiveis", headers=headers
    )
    assert res_404.status_code == 404
