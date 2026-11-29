"""Testes de unidade do bounded context Projetos (0044)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from neo.domain.projetos import (
    STATUS_PROJETO_ATIVOS,
    ChaveIdempotencia,
    CicloVidaProjeto,
    DadosProjetoInvalidosError,
    DescricaoDoProjeto,
    EstimativaHoras,
    MetaSemanalProjeto,
    MetodologiaProjeto,
    NomeDoProjeto,
    ObjetivoDoProjeto,
    PrioridadeProjeto,
    Projeto,
    StatusProjeto,
    TipoProjeto,
    calcular_hash_payload_criacao,
)


def test_0044_AC_2_nome_descricao_objetivo_limites_e_trim() -> None:
    assert NomeDoProjeto("  Portal Neo  ").valor == "Portal Neo"
    assert NomeDoProjeto("p" * 100).valor == "p" * 100
    for invalido in ("", "   ", "p" * 101):
        with pytest.raises(DadosProjetoInvalidosError) as exc:
            NomeDoProjeto(invalido)
        assert exc.value.campo == "nome"

    assert DescricaoDoProjeto.parse_opcional(None) is None
    assert DescricaoDoProjeto.parse_opcional("   \n  ") is None
    assert DescricaoDoProjeto.parse_opcional("  desc  ") == DescricaoDoProjeto("desc")
    assert DescricaoDoProjeto("d" * 2000).valor == "d" * 2000
    with pytest.raises(DadosProjetoInvalidosError) as exc_desc:
        DescricaoDoProjeto("d" * 2001)
    assert exc_desc.value.campo == "descricao"

    assert ObjetivoDoProjeto.parse_opcional(None) is None
    assert ObjetivoDoProjeto.parse_opcional("  ") is None
    assert ObjetivoDoProjeto("o" * 1000).valor == "o" * 1000
    with pytest.raises(DadosProjetoInvalidosError) as exc_obj:
        ObjetivoDoProjeto("o" * 1001)
    assert exc_obj.value.campo == "objetivo"


def test_0044_AC_3_horas_datas_e_ciclo_de_vida() -> None:
    assert EstimativaHoras(Decimal(0)).valor == Decimal("0.00")
    assert EstimativaHoras(Decimal("125.5")).valor == Decimal("125.50")
    with pytest.raises(DadosProjetoInvalidosError) as exc_est:
        EstimativaHoras(Decimal("-0.01"))
    assert exc_est.value.campo == "estimativa_horas"

    with pytest.raises(DadosProjetoInvalidosError):
        EstimativaHoras(True)  # type: ignore[arg-type]

    assert MetaSemanalProjeto(Decimal(0)).valor == Decimal("0.00")
    assert MetaSemanalProjeto(Decimal(168)).valor == Decimal("168.00")
    for fora in (Decimal(-1), Decimal("168.01")):
        with pytest.raises(DadosProjetoInvalidosError) as exc_meta:
            MetaSemanalProjeto(fora)
        assert exc_meta.value.campo == "meta_semanal_horas"

    assert (
        CicloVidaProjeto.sugerido_para(TipoProjeto.DESENVOLVIMENTO_SOFTWARE)
        is CicloVidaProjeto.EVOLUCAO_CONTINUA
    )
    assert CicloVidaProjeto.sugerido_para(TipoProjeto.COMERCIAL) is CicloVidaProjeto.PRAZO_DEFINIDO


def test_0044_AC_2_a_AC_5_projeto_padroes_e_invariantes() -> None:
    espaco_id = uuid4()
    usuario_id = uuid4()
    projeto = Projeto.criar(
        espaco_id=espaco_id,
        criado_por_usuario_id=usuario_id,
        nome=NomeDoProjeto("ERP Interno"),
    )
    assert projeto.tipo is TipoProjeto.DESENVOLVIMENTO_SOFTWARE
    assert projeto.ciclo_vida is CicloVidaProjeto.EVOLUCAO_CONTINUA
    assert projeto.prioridade is PrioridadeProjeto.NORMAL
    assert projeto.metodologia is MetodologiaProjeto.KANBAN
    assert projeto.status is StatusProjeto.PLANEJAMENTO
    assert projeto.status in STATUS_PROJETO_ATIVOS
    assert projeto.data_encerramento is None
    assert projeto.configuracao.projeto_id == projeto.id
    assert projeto.configuracao.como_dict() == {
        "tarefas": True,
        "epicos": True,
        "roadmap": True,
        "controle_horas": True,
        "documentacao": True,
        "controle_financeiro": False,
        "git_deploys": False,
        "agentes_skills": False,
        "workflows_automacoes": False,
    }

    # Incompativel: evolucao_continua nao aceita prazo_final
    with pytest.raises(DadosProjetoInvalidosError) as exc_prazo:
        Projeto.criar(
            espaco_id=espaco_id,
            criado_por_usuario_id=usuario_id,
            nome=NomeDoProjeto("SaaS"),
            ciclo_vida=CicloVidaProjeto.EVOLUCAO_CONTINUA,
            prazo_final=date(2026, 12, 31),
        )
    assert exc_prazo.value.campo == "prazo_final"

    # Incompativel: prazo_definido nao aceita meta_semanal_horas
    with pytest.raises(DadosProjetoInvalidosError) as exc_meta:
        Projeto.criar(
            espaco_id=espaco_id,
            criado_por_usuario_id=usuario_id,
            nome=NomeDoProjeto("Campanha"),
            tipo=TipoProjeto.MARKETING,
            ciclo_vida=CicloVidaProjeto.PRAZO_DEFINIDO,
            meta_semanal_horas=MetaSemanalProjeto(Decimal(12)),
        )
    assert exc_meta.value.campo == "meta_semanal_horas"

    # prazo_final anterior a data_inicio
    with pytest.raises(DadosProjetoInvalidosError) as exc_ordem:
        Projeto.criar(
            espaco_id=espaco_id,
            criado_por_usuario_id=usuario_id,
            nome=NomeDoProjeto("Lancamento"),
            ciclo_vida=CicloVidaProjeto.PRAZO_DEFINIDO,
            data_inicio=date(2026, 12, 10),
            prazo_final=date(2026, 12, 1),
        )
    assert exc_ordem.value.campo == "prazo_final"


def test_0044_AC_5_chave_e_hash_idempotencia() -> None:
    chave = ChaveIdempotencia("  req-123  ")
    assert chave.valor == "req-123"
    with pytest.raises(DadosProjetoInvalidosError):
        ChaveIdempotencia("")
    with pytest.raises(DadosProjetoInvalidosError):
        ChaveIdempotencia("k" * 129)

    h1 = calcular_hash_payload_criacao(
        nome=NomeDoProjeto("Neo"),
        descricao=None,
        objetivo=None,
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        ciclo_vida=CicloVidaProjeto.EVOLUCAO_CONTINUA,
        prioridade=PrioridadeProjeto.NORMAL,
        metodologia=MetodologiaProjeto.KANBAN,
        data_inicio=None,
        prazo_final=None,
        estimativa_horas=None,
        meta_semanal_horas=None,
        configuracao={"tarefas": True},
    )
    h2 = calcular_hash_payload_criacao(
        nome=NomeDoProjeto("Neo 2"),
        descricao=None,
        objetivo=None,
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        ciclo_vida=CicloVidaProjeto.EVOLUCAO_CONTINUA,
        prioridade=PrioridadeProjeto.NORMAL,
        metodologia=MetodologiaProjeto.KANBAN,
        data_inicio=None,
        prazo_final=None,
        estimativa_horas=None,
        meta_semanal_horas=None,
        configuracao={"tarefas": True},
    )
    assert len(h1) == 64
    assert h1 != h2


def test_0045_AC_3_AC_4_criterios_e_resultado_listagem_projetos() -> None:
    from neo.domain.projetos import (
        CampoOrdenacaoProjeto,
        CriteriosListagemProjetos,
        DirecaoOrdenacao,
        ResultadoListagemProjetos,
    )

    padrao = CriteriosListagemProjetos()
    assert padrao.busca is None
    assert padrao.status is None
    assert padrao.tipo is None
    assert padrao.ordenar_por is CampoOrdenacaoProjeto.ATUALIZADO_EM
    assert padrao.ordem is DirecaoOrdenacao.DESC
    assert padrao.pagina == 1
    assert padrao.tamanho_pagina == 20

    custom = CriteriosListagemProjetos(
        busca="  Portal de Vendas  ",
        status=StatusProjeto.EM_ANDAMENTO,
        tipo=TipoProjeto.COMERCIAL,
        ordenar_por=CampoOrdenacaoProjeto.NOME,
        ordem=DirecaoOrdenacao.ASC,
        pagina=3,
        tamanho_pagina=50,
    )
    assert custom.busca == "Portal de Vendas"
    assert custom.status is StatusProjeto.EM_ANDAMENTO
    assert custom.tipo is TipoProjeto.COMERCIAL
    assert custom.ordenar_por is CampoOrdenacaoProjeto.NOME
    assert custom.ordem is DirecaoOrdenacao.ASC
    assert custom.pagina == 3
    assert custom.tamanho_pagina == 50

    # Busca em branco vira None
    assert CriteriosListagemProjetos(busca="   ").busca is None

    # Validacao de paginação
    for p_invalida in (0, -1, False):  # type: ignore[arg-type]
        with pytest.raises(DadosProjetoInvalidosError) as exc_p:
            CriteriosListagemProjetos(pagina=p_invalida)  # type: ignore[arg-type]
        assert exc_p.value.campo == "pagina"

    for t_invalido in (0, -5, 101, True):  # type: ignore[arg-type]
        with pytest.raises(DadosProjetoInvalidosError) as exc_t:
            CriteriosListagemProjetos(tamanho_pagina=t_invalido)  # type: ignore[arg-type]
        assert exc_t.value.campo == "tamanho_pagina"

    # Enums parse
    assert CampoOrdenacaoProjeto.parse(None) is CampoOrdenacaoProjeto.ATUALIZADO_EM
    assert CampoOrdenacaoProjeto.parse("criado_em") is CampoOrdenacaoProjeto.CRIADO_EM
    with pytest.raises(DadosProjetoInvalidosError) as exc_cp:
        CampoOrdenacaoProjeto.parse("invalido")
    assert exc_cp.value.campo == "ordenar_por"

    assert DirecaoOrdenacao.parse(None) is DirecaoOrdenacao.DESC
    assert DirecaoOrdenacao.parse("asc") is DirecaoOrdenacao.ASC
    with pytest.raises(DadosProjetoInvalidosError) as exc_dir:
        DirecaoOrdenacao.parse("invalido")
    assert exc_dir.value.campo == "ordem"

    # Calculo de total_paginas
    resultado_vazio = ResultadoListagemProjetos(
        itens=(),
        total_geral=0,
        total_filtrado=0,
        total_ativos=0,
        pagina=1,
        tamanho_pagina=20,
    )
    assert resultado_vazio.total_paginas == 1

    resultado_com_itens = ResultadoListagemProjetos(
        itens=(),
        total_geral=55,
        total_filtrado=45,
        total_ativos=30,
        pagina=1,
        tamanho_pagina=20,
    )
    assert resultado_com_itens.total_paginas == 3

