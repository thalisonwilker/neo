"""Testes de aceite (E2E) da API de Orcamentos (0050, AC-2 a AC-7)."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from test_api_identidade import _ApiTestHarness

from neo.domain.identidade import Email


async def _espaco(h: _ApiTestHarness, *, sub: str, tipo: str = "trabalho") -> tuple[dict, str]:
    email = f"{sub}@neo.local"
    h.leitor_email.mapa[sub] = email
    await h.repo_lista.adicionar(Email(email))
    headers = h.headers(h.assinar(sub=sub))
    res = await h.client.post(
        "/v1/primeiro-acesso",
        json={"nome_exibicao": "Dev", "espaco": {"nome": "Espaço", "tipo": tipo}},
        headers=headers,
    )
    assert res.status_code == 201
    return headers, str(res.json()["espacos"][0]["id"])


async def _projeto(h: _ApiTestHarness, headers: dict, espaco: str, nome: str) -> str:
    res = await h.client.post(
        f"/v1/espacos/{espaco}/projetos", json={"nome": nome}, headers=headers
    )
    assert res.status_code == 201
    return str(res.json()["id"])


def _corpo(tipo: str = "despesa", valor: int = 10_000, **extra: object) -> dict[str, object]:
    base: dict[str, object] = {
        "tipo": tipo,
        "valor_centavos": valor,
        "data": "2026-12-05",
        "descricao": "Servidor",
    }
    base.update(extra)
    return base


async def test_0050_AC_2_criar_lancamento_e_validacoes(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    headers, espaco = await _espaco(h, sub="orc_criar")
    projeto = await _projeto(h, headers, espaco, "Portal")

    res = await h.client.post(
        f"/v1/espacos/{espaco}/lancamentos", json=_corpo(projeto_id=projeto), headers=headers
    )
    assert res.status_code == 201
    dados = res.json()
    assert dados["valor_centavos"] == 10_000
    assert dados["nome_projeto"] == "Portal"
    assert dados["tipo"] == "despesa"

    sem_projeto = await h.client.post(
        f"/v1/espacos/{espaco}/lancamentos", json=_corpo("receita", 5_000), headers=headers
    )
    assert sem_projeto.status_code == 201
    assert sem_projeto.json()["projeto_id"] is None

    for invalido in (
        _corpo(valor=0),
        _corpo(valor=-5),
        _corpo(descricao="   "),
        _corpo(tipo="transferencia"),
        _corpo(valor=100_000_000_000),
    ):
        r = await h.client.post(f"/v1/espacos/{espaco}/lancamentos", json=invalido, headers=headers)
        assert r.status_code == 422, invalido
        assert r.json()["erro"] == "dados_invalidos"

    r_float = await h.client.post(
        f"/v1/espacos/{espaco}/lancamentos", json=_corpo(valor=10.5), headers=headers
    )
    assert r_float.status_code == 422

    r_proj = await h.client.post(
        f"/v1/espacos/{espaco}/lancamentos", json=_corpo(projeto_id=str(uuid4())), headers=headers
    )
    assert r_proj.status_code == 404
    assert r_proj.json()["erro"] == "projeto_nao_encontrado"


async def test_0050_AC_3_AC_4_listar_filtrar_editar_excluir(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    headers, espaco = await _espaco(h, sub="orc_listar")
    projeto = await _projeto(h, headers, espaco, "Portal")
    base = f"/v1/espacos/{espaco}/lancamentos"

    await h.client.post(
        base,
        json=_corpo("receita", 100_000, data="2026-11-10", descricao="Cliente A"),
        headers=headers,
    )
    await h.client.post(
        base,
        json=_corpo(
            "despesa", 30_000, data="2026-12-02", descricao="Hospedagem", projeto_id=projeto
        ),
        headers=headers,
    )
    criado = await h.client.post(
        base, json=_corpo("despesa", 5_000, data="2026-12-09", descricao="Domínio"), headers=headers
    )
    lancamento_id = criado.json()["id"]

    todos = (await h.client.get(base, headers=headers)).json()
    assert todos["total"] == 3
    assert [i["data"] for i in todos["itens"]] == ["2026-12-09", "2026-12-02", "2026-11-10"]
    assert todos["total_receitas_centavos"] == 100_000
    assert todos["total_despesas_centavos"] == 35_000

    dezembro = (await h.client.get(f"{base}?mes=2026-12", headers=headers)).json()
    assert dezembro["total"] == 2
    assert dezembro["total_receitas_centavos"] == 0

    so_despesas = (
        await h.client.get(f"{base}?tipo=despesa&projeto_id={projeto}", headers=headers)
    ).json()
    assert [i["descricao"] for i in so_despesas["itens"]] == ["Hospedagem"]

    busca = (await h.client.get(f"{base}?busca=domín", headers=headers)).json()
    assert busca["total"] == 1

    pagina = (await h.client.get(f"{base}?tamanho_pagina=2&pagina=2", headers=headers)).json()
    assert len(pagina["itens"]) == 1 and pagina["paginas"] == 2

    assert (await h.client.get(f"{base}?mes=2026-13", headers=headers)).status_code == 422
    assert (await h.client.get(f"{base}?pagina=0", headers=headers)).status_code == 422

    editado = await h.client.put(
        f"{base}/{lancamento_id}",
        json=_corpo("receita", 7_500, data="2026-12-10", descricao="Reembolso", projeto_id=projeto),
        headers=headers,
    )
    assert editado.status_code == 200
    assert editado.json()["tipo"] == "receita"
    assert editado.json()["nome_projeto"] == "Portal"

    assert (await h.client.delete(f"{base}/{lancamento_id}", headers=headers)).status_code == 204
    assert (await h.client.delete(f"{base}/{lancamento_id}", headers=headers)).status_code == 404
    assert (
        await h.client.put(f"{base}/{uuid4()}", json=_corpo(), headers=headers)
    ).status_code == 404
    assert (await h.client.get(base, headers=headers)).json()["total"] == 2


async def test_0050_AC_5_AC_6_resumo_e_teto(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    headers, espaco = await _espaco(h, sub="orc_resumo")
    portal = await _projeto(h, headers, espaco, "Portal")
    app = await _projeto(h, headers, espaco, "App")
    base = f"/v1/espacos/{espaco}/lancamentos"

    async def lanca(tipo: str, valor: int, data: str, projeto: str | None = None) -> None:
        corpo = _corpo(tipo, valor, data=data)
        if projeto:
            corpo["projeto_id"] = projeto
        assert (await h.client.post(base, json=corpo, headers=headers)).status_code == 201

    await lanca("receita", 200_000, "2026-10-15", portal)
    await lanca("despesa", 50_000, "2026-11-03", portal)
    await lanca("despesa", 25_000, "2026-12-01", portal)
    await lanca("receita", 10_000, "2026-12-20")
    await lanca("despesa", 4_000, "2026-12-21", app)

    teto = await h.client.put(
        f"/v1/espacos/{espaco}/projetos/{portal}/orcamento",
        json={"valor_planejado_centavos": 100_000},
        headers=headers,
    )
    assert teto.status_code == 200
    assert teto.json()["valor_planejado_centavos"] == 100_000

    res = await h.client.get(f"/v1/espacos/{espaco}/orcamento/resumo?mes=2026-12", headers=headers)
    assert res.status_code == 200
    r = res.json()
    assert r["mes"] == "2026-12"
    assert r["no_mes"] == {
        "receitas_centavos": 10_000,
        "despesas_centavos": 29_000,
        "saldo_centavos": -19_000,
    }
    assert r["acumulado"] == {
        "receitas_centavos": 210_000,
        "despesas_centavos": 79_000,
        "saldo_centavos": 131_000,
    }

    linhas = {linha["nome"]: linha for linha in r["por_projeto"]}
    assert set(linhas) == {"Portal", "App", "Sem projeto"}
    assert linhas["Portal"]["acumulado"]["saldo_centavos"] == 200_000 - 75_000
    assert linhas["Portal"]["planejado_centavos"] == 100_000
    assert linhas["Portal"]["percentual_consumido"] == 75.0
    assert linhas["App"]["planejado_centavos"] is None
    assert linhas["App"]["percentual_consumido"] is None
    assert linhas["Sem projeto"]["projeto_id"] is None

    assert [p["mes"] for p in r["evolucao"]] == [
        "2026-07",
        "2026-08",
        "2026-09",
        "2026-10",
        "2026-11",
        "2026-12",
    ]
    assert r["evolucao"][3]["receitas_centavos"] == 200_000
    assert r["evolucao"][5]["saldo_centavos"] == -19_000

    removido = await h.client.put(
        f"/v1/espacos/{espaco}/projetos/{portal}/orcamento",
        json={"valor_planejado_centavos": None},
        headers=headers,
    )
    assert removido.json()["valor_planejado_centavos"] is None
    r2 = (
        await h.client.get(f"/v1/espacos/{espaco}/orcamento/resumo?mes=2026-12", headers=headers)
    ).json()
    assert {linha["nome"]: linha for linha in r2["por_projeto"]}["Portal"][
        "planejado_centavos"
    ] is None

    for ruim in ({"valor_planejado_centavos": 0}, {"valor_planejado_centavos": -1}):
        assert (
            await h.client.put(
                f"/v1/espacos/{espaco}/projetos/{portal}/orcamento", json=ruim, headers=headers
            )
        ).status_code == 422
    assert (
        await h.client.put(
            f"/v1/espacos/{espaco}/projetos/{uuid4()}/orcamento",
            json={"valor_planejado_centavos": 1},
            headers=headers,
        )
    ).status_code == 404
    assert (
        await h.client.get(f"/v1/espacos/{espaco}/orcamento/resumo?mes=abc", headers=headers)
    ).status_code == 422


async def test_0050_resumo_sem_mes_usa_mes_atual_e_espaco_vazio(
    api_harness: _ApiTestHarness,
) -> None:
    headers, espaco = await _espaco(api_harness, sub="orc_vazio")
    res = await api_harness.client.get(f"/v1/espacos/{espaco}/orcamento/resumo", headers=headers)
    assert res.status_code == 200
    r = res.json()
    hoje = date.today()
    assert r["mes"].startswith(str(hoje.year - 1)) or r["mes"].startswith(str(hoje.year))
    assert r["acumulado"]["saldo_centavos"] == 0
    assert r["por_projeto"] == []
    assert len(r["evolucao"]) == 6


async def test_0050_AC_7_seguranca(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    headers, espaco = await _espaco(h, sub="orc_dono")
    outro, espaco_outro = await _espaco(h, sub="orc_outro")
    base = f"/v1/espacos/{espaco}/lancamentos"

    assert (await h.client.get(base)).status_code == 401
    assert (await h.client.get(base, headers=outro)).status_code == 404
    assert (await h.client.post(base, json=_corpo(), headers=outro)).status_code == 404
    assert (
        await h.client.get(f"/v1/espacos/{espaco}/orcamento/resumo", headers=outro)
    ).status_code == 404
    assert (
        await h.client.get("/v1/espacos/nao-e-uuid/lancamentos", headers=headers)
    ).status_code == 404

    criado = await h.client.post(base, json=_corpo(), headers=headers)
    lid = criado.json()["id"]
    # Lancamento de um espaco nao pode ser acessado por outro espaco do mesmo usuario/outro usuario.
    assert (
        await h.client.delete(f"/v1/espacos/{espaco_outro}/lancamentos/{lid}", headers=outro)
    ).status_code == 404

    for tipo in ("pessoal", "estudos", "hobbies"):
        hd, esp = await _espaco(h, sub=f"orc_{tipo}", tipo=tipo)
        r = await h.client.get(f"/v1/espacos/{esp}/lancamentos", headers=hd)
        assert r.status_code == 422
        assert r.json()["erro"] == "tipo_espaco_nao_suportado"
