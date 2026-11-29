"""Testes de unidade dos casos de uso de configuracao de projetos (0046)."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.projetos import (
    AtualizarConfiguracaoProjetosEspaco,
    CriarProjeto,
    EntradaAtualizarConfiguracaoProjetos,
    EntradaCriarProjeto,
    ObterConfiguracaoProjetosEspaco,
)
from neo.domain.identidade import (
    Email,
    IdentidadeExterna,
    MetaSemanal,
    NomeDeExibicao,
    NomeDoEspaco,
    PrimeiroAcessoPendenteError,
    TipoEspaco,
    Usuario,
)
from neo.domain.projetos import (
    ChaveIdempotencia,
    ChaveIdempotenciaConflitanteError,
    CicloVidaProjeto,
    ConfiguracaoDeProjetosDoEspaco,
    EspacoNaoEncontradoError,
    MetodologiaProjeto,
    PadroesNovosProjetos,
    PoliticaAlertasPrazo,
    PoliticaArquivamento,
    PoliticaCargaHoraria,
    PoliticaVisibilidadeListagem,
    PrioridadeProjeto,
    Projeto,
    RecursosModularesPadrao,
    ResumoEspacoProprietario,
    SobrecargaDeCargaHorariaRestritivaError,
    StatusProjeto,
    TipoEspacoNaoSuportadoError,
    TipoProjeto,
)


class _LeitorEmailFake:
    async def obter_email_principal(self, identidade: IdentidadeExterna) -> Email:
        return Email(f"{identidade.clerk_user_id}@neo.app")


class _ListaPermissaoAbertaFake:
    async def esta_autorizado(self, email: Email) -> bool:
        return True


class _RepoUsuariosMemoria:
    def __init__(self) -> None:
        self.por_identidade: dict[str, Usuario] = {}

    async def buscar_por_identidade(self, identidade: IdentidadeExterna) -> Usuario | None:
        return self.por_identidade.get(identidade.clerk_user_id)

    async def criar_ou_obter_existente(self, usuario: Usuario) -> tuple[Usuario, bool]:
        existente = self.por_identidade.get(usuario.identidade.clerk_user_id)
        if existente is not None:
            return existente, False
        self.por_identidade[usuario.identidade.clerk_user_id] = usuario
        return usuario, True


class _LeitorEspacoMemoria:
    def __init__(self, repo_usuarios: _RepoUsuariosMemoria) -> None:
        self._repo = repo_usuarios

    async def obter_espaco_do_usuario(
        self,
        espaco_id: UUID,
        usuario_id: UUID,
    ) -> ResumoEspacoProprietario | None:
        for usuario in self._repo.por_identidade.values():
            if usuario.id != usuario_id:
                continue
            for espaco in usuario.espacos:
                if espaco.id == espaco_id:
                    return ResumoEspacoProprietario(
                        id=espaco.id,
                        usuario_id=usuario.id,
                        tipo=espaco.tipo.value,
                        meta_semanal=Decimal(espaco.meta_semanal.valor),
                    )
        return None


class _RepoProjetosMemoria:
    def __init__(self) -> None:
        self.projetos: dict[UUID, Projeto] = {}

    async def criar_com_configuracao(self, projeto: Projeto) -> tuple[Projeto, bool]:
        if projeto.chave_idempotencia is not None:
            existente = await self.buscar_por_chave_idempotencia(
                projeto.espaco_id, projeto.chave_idempotencia
            )
            if existente is not None:
                if existente.hash_idempotencia == projeto.hash_idempotencia:
                    return existente, False
                raise ChaveIdempotenciaConflitanteError()
        self.projetos[projeto.id] = projeto
        return projeto, True

    async def buscar_por_id_no_espaco(
        self,
        espaco_id: UUID,
        projeto_id: UUID,
    ) -> Projeto | None:
        proj = self.projetos.get(projeto_id)
        if proj is not None and proj.espaco_id == espaco_id:
            return proj
        return None

    async def buscar_por_chave_idempotencia(
        self,
        espaco_id: UUID,
        chave: ChaveIdempotencia,
    ) -> Projeto | None:
        for proj in self.projetos.values():
            if (
                proj.espaco_id == espaco_id
                and proj.chave_idempotencia is not None
                and proj.chave_idempotencia.valor == chave.valor
            ):
                return proj
        return None


class _RepoConfiguracaoProjetosMemoria:
    def __init__(self) -> None:
        self.configs: dict[UUID, ConfiguracaoDeProjetosDoEspaco] = {}
        self.horas_alocadas: dict[UUID, Decimal] = {}
        self.sem_meta: dict[UUID, int] = {}

    async def obter_ou_criar_padrao(self, espaco_id: UUID) -> ConfiguracaoDeProjetosDoEspaco:
        if espaco_id not in self.configs:
            self.configs[espaco_id] = ConfiguracaoDeProjetosDoEspaco.criar_padrao(espaco_id)
        return self.configs[espaco_id]

    async def salvar(
        self,
        configuracao: ConfiguracaoDeProjetosDoEspaco,
    ) -> ConfiguracaoDeProjetosDoEspaco:
        self.configs[configuracao.espaco_id] = configuracao
        return configuracao

    async def calcular_horas_alocadas_projetos_ativos(
        self,
        espaco_id: UUID,
    ) -> tuple[Decimal, int]:
        return (
            self.horas_alocadas.get(espaco_id, Decimal("0.0")),
            self.sem_meta.get(espaco_id, 0),
        )


def _setup_ambiente():
    repo_u = _RepoUsuariosMemoria()
    obter_ou_criar = ObterOuCriarUsuario(
        usuarios=repo_u,
        lista_permissao=_ListaPermissaoAbertaFake(),
        leitor_email=_LeitorEmailFake(),
    )
    leitor_espaco = _LeitorEspacoMemoria(repo_u)
    repo_cfg = _RepoConfiguracaoProjetosMemoria()
    repo_proj = _RepoProjetosMemoria()
    return repo_u, obter_ou_criar, leitor_espaco, repo_cfg, repo_proj


@pytest.mark.asyncio
async def test_obter_configuracao_primeiro_acesso_pendente_rejeita() -> None:
    repo_u, obter_ou_criar, leitor, repo_cfg, _ = _setup_ambiente()
    caso = ObterConfiguracaoProjetosEspaco(repo_cfg, leitor, obter_ou_criar)

    identidade = IdentidadeExterna("usr_pendente")
    usr = Usuario.registrar(identidade, Email("pendente@neo.app"))
    await repo_u.criar_ou_obter_existente(usr)

    with pytest.raises(PrimeiroAcessoPendenteError):
        await caso.executar(identidade, uuid4())


@pytest.mark.asyncio
async def test_obter_configuracao_espaco_inexistente_ou_terceiro_rejeita_404() -> None:
    repo_u, obter_ou_criar, leitor, repo_cfg, _ = _setup_ambiente()
    caso = ObterConfiguracaoProjetosEspaco(repo_cfg, leitor, obter_ou_criar)

    identidade = IdentidadeExterna("usr_ok")
    usr = Usuario.registrar(identidade, Email("ok@neo.app"))
    usr.concluir_primeiro_acesso(
        NomeDeExibicao("User"), NomeDoEspaco("Trab"), TipoEspaco.TRABALHO, MetaSemanal(30)
    )
    await repo_u.criar_ou_obter_existente(usr)

    with pytest.raises(EspacoNaoEncontradoError):
        await caso.executar(identidade, uuid4())


@pytest.mark.asyncio
async def test_obter_configuracao_espaco_nao_trabalho_rejeita_422() -> None:
    repo_u, obter_ou_criar, leitor, repo_cfg, _ = _setup_ambiente()
    caso = ObterConfiguracaoProjetosEspaco(repo_cfg, leitor, obter_ou_criar)

    identidade = IdentidadeExterna("usr_pessoal")
    usr = Usuario.registrar(identidade, Email("pessoal@neo.app"))
    espaco = usr.concluir_primeiro_acesso(
        NomeDeExibicao("User"), NomeDoEspaco("Pessoal"), TipoEspaco.PESSOAL, MetaSemanal(10)
    )
    await repo_u.criar_ou_obter_existente(usr)

    with pytest.raises(TipoEspacoNaoSuportadoError):
        await caso.executar(identidade, espaco.id)


@pytest.mark.asyncio
async def test_obter_configuracao_sucesso_calcula_balanco() -> None:
    repo_u, obter_ou_criar, leitor, repo_cfg, _ = _setup_ambiente()
    caso = ObterConfiguracaoProjetosEspaco(repo_cfg, leitor, obter_ou_criar)

    identidade = IdentidadeExterna("usr_trab")
    usr = Usuario.registrar(identidade, Email("trab@neo.app"))
    espaco = usr.concluir_primeiro_acesso(
        NomeDeExibicao("User"), NomeDoEspaco("Trabalho"), TipoEspaco.TRABALHO, MetaSemanal(30)
    )
    await repo_u.criar_ou_obter_existente(usr)

    repo_cfg.horas_alocadas[espaco.id] = Decimal("24.0")
    repo_cfg.sem_meta[espaco.id] = 2

    config, balanco = await caso.executar(identidade, espaco.id)

    assert config.espaco_id == espaco.id
    assert config.politica_carga_horaria == PoliticaCargaHoraria.ALERTA
    assert balanco.meta_semanal_espaco == Decimal("30.0")
    assert balanco.horas_alocadas_projetos == Decimal("24.0")
    assert balanco.horas_disponiveis == Decimal("6.0")
    assert balanco.percentual_comprometimento == Decimal("80.0")
    assert balanco.em_sobrecarga is False
    assert balanco.projetos_continuos_sem_meta == 2


@pytest.mark.asyncio
async def test_atualizar_configuracao_sucesso() -> None:
    repo_u, obter_ou_criar, leitor, repo_cfg, _ = _setup_ambiente()
    caso_atualizar = AtualizarConfiguracaoProjetosEspaco(repo_cfg, leitor, obter_ou_criar)

    identidade = IdentidadeExterna("usr_upd")
    usr = Usuario.registrar(identidade, Email("upd@neo.app"))
    espaco = usr.concluir_primeiro_acesso(
        NomeDeExibicao("User"), NomeDoEspaco("Trabalho"), TipoEspaco.TRABALHO, MetaSemanal(40)
    )
    await repo_u.criar_ou_obter_existente(usr)

    entrada = EntradaAtualizarConfiguracaoProjetos(
        espaco_id=espaco.id,
        padroes=PadroesNovosProjetos(
            tipo=TipoProjeto.MARKETING,
            ciclo_vida=CicloVidaProjeto.PRAZO_DEFINIDO,
            metodologia=MetodologiaProjeto.SCRUM,
            prioridade=PrioridadeProjeto.ALTA,
        ),
        recursos_padrao=RecursosModularesPadrao(
            tarefas=True,
            epicos=True,
            roadmap=True,
            controle_horas=True,
            documentacao=True,
            controle_financeiro=True,
            git_deploys=False,
            agentes_skills=False,
            workflows_automacoes=False,
        ),
        politica_carga_horaria=PoliticaCargaHoraria.RESTRITIVA,
        alertas=PoliticaAlertasPrazo(
            ativo=True,
            dias_antecedencia=15,
            alerta_prazo_proximo=True,
            alerta_prazo_vencido=False,
        ),
        visibilidade=PoliticaVisibilidadeListagem(
            status_padrao=(StatusProjeto.EM_ANDAMENTO,),
        ),
        arquivamento=PoliticaArquivamento(
            ativo=True,
            dias_apos_conclusao=60,
            dias_apos_cancelamento=30,
            dias_inatividade=90,
        ),
    )

    salvo, balanco = await caso_atualizar.executar(identidade, entrada)

    assert salvo.politica_carga_horaria == PoliticaCargaHoraria.RESTRITIVA
    assert salvo.padroes.tipo == TipoProjeto.MARKETING
    assert salvo.recursos_padrao.controle_financeiro is True
    assert balanco.politica == PoliticaCargaHoraria.RESTRITIVA


@pytest.mark.asyncio
async def test_criar_projeto_politica_restritiva_bloqueia_sobrecarga() -> None:
    repo_u, obter_ou_criar, leitor, repo_cfg, repo_proj = _setup_ambiente()
    caso_criar = CriarProjeto(
        projetos=repo_proj,
        leitor_espaco=leitor,
        obter_ou_criar=obter_ou_criar,
        repo_configuracao=repo_cfg,
    )

    identidade = IdentidadeExterna("usr_restr")
    usr = Usuario.registrar(identidade, Email("restr@neo.app"))
    espaco = usr.concluir_primeiro_acesso(
        NomeDeExibicao("User"), NomeDoEspaco("Trabalho"), TipoEspaco.TRABALHO, MetaSemanal(30)
    )
    await repo_u.criar_ou_obter_existente(usr)

    # Configura como Restritiva
    cfg = await repo_cfg.obter_ou_criar_padrao(espaco.id)
    cfg.atualizar(politica_carga_horaria=PoliticaCargaHoraria.RESTRITIVA)
    await repo_cfg.salvar(cfg)

    # Já temos 25h alocadas de 30h
    repo_cfg.horas_alocadas[espaco.id] = Decimal("25.0")

    # Tentativa de alocar 10h -> total 35h > 30h -> DEVE FALHAR
    with pytest.raises(SobrecargaDeCargaHorariaRestritivaError) as exc_info:
        await caso_criar.executar(
            identidade,
            EntradaCriarProjeto(
                espaco_id=espaco.id,
                nome="Projeto Bloqueado",
                tipo="desenvolvimento_software",
                ciclo_vida="evolucao_continua",
                meta_semanal_horas=10,
            ),
        )
    assert exc_info.value.codigo == "sobrecarga_de_horas"

    # Tentativa de alocar 5h -> total 30h <= 30h -> DEVE PASSAR
    salvo, criado = await caso_criar.executar(
        identidade,
        EntradaCriarProjeto(
            espaco_id=espaco.id,
            nome="Projeto Aceito",
            tipo="desenvolvimento_software",
            ciclo_vida="evolucao_continua",
            meta_semanal_horas=5,
        ),
    )
    assert criado is True
    assert salvo.nome.valor == "Projeto Aceito"


@pytest.mark.asyncio
async def test_criar_projeto_politica_alerta_permite_sobrecarga() -> None:
    repo_u, obter_ou_criar, leitor, repo_cfg, repo_proj = _setup_ambiente()
    caso_criar = CriarProjeto(
        projetos=repo_proj,
        leitor_espaco=leitor,
        obter_ou_criar=obter_ou_criar,
        repo_configuracao=repo_cfg,
    )

    identidade = IdentidadeExterna("usr_alerta")
    usr = Usuario.registrar(identidade, Email("alerta@neo.app"))
    espaco = usr.concluir_primeiro_acesso(
        NomeDeExibicao("User"), NomeDoEspaco("Trabalho"), TipoEspaco.TRABALHO, MetaSemanal(30)
    )
    await repo_u.criar_ou_obter_existente(usr)

    # Política padrão é ALERTA
    repo_cfg.horas_alocadas[espaco.id] = Decimal("25.0")

    salvo, criado = await caso_criar.executar(
        identidade,
        EntradaCriarProjeto(
            espaco_id=espaco.id,
            nome="Projeto Sobrecarga Alerta",
            tipo="desenvolvimento_software",
            ciclo_vida="evolucao_continua",
            meta_semanal_horas=15,
        ),
    )
    assert criado is True
    assert salvo.meta_semanal_horas is not None
    assert salvo.meta_semanal_horas.valor == Decimal("15.0")
