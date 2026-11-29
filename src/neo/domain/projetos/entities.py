"""Entidades e raiz de agregado do bounded context Projetos."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from neo.domain.projetos.errors import DadosProjetoInvalidosError
from neo.domain.projetos.value_objects import (
    ChaveIdempotencia,
    CicloVidaProjeto,
    DescricaoDoProjeto,
    EstimativaHoras,
    MetaSemanalProjeto,
    MetodologiaProjeto,
    NomeDoProjeto,
    ObjetivoDoProjeto,
    PadroesNovosProjetos,
    PoliticaAlertasPrazo,
    PoliticaArquivamento,
    PoliticaCargaHoraria,
    PoliticaVisibilidadeListagem,
    PrioridadeProjeto,
    RecursosModularesPadrao,
    StatusProjeto,
    TipoProjeto,
)


@dataclass
class ConfiguracaoDeProjeto:
    """Configuracao logica 1:1 das preferencias modulares de um Projeto."""

    projeto_id: UUID
    criado_em: datetime
    atualizado_em: datetime
    tarefas: bool = True
    epicos: bool = True
    roadmap: bool = True
    controle_horas: bool = True
    documentacao: bool = True
    controle_financeiro: bool = False
    git_deploys: bool = False
    agentes_skills: bool = False
    workflows_automacoes: bool = False

    def como_dict(self) -> dict[str, bool]:
        """Retorna as 9 preferencias booleanas para serializacao/hash."""
        return {
            "tarefas": self.tarefas,
            "epicos": self.epicos,
            "roadmap": self.roadmap,
            "controle_horas": self.controle_horas,
            "documentacao": self.documentacao,
            "controle_financeiro": self.controle_financeiro,
            "git_deploys": self.git_deploys,
            "agentes_skills": self.agentes_skills,
            "workflows_automacoes": self.workflows_automacoes,
        }


def _formatar_decimal_hash(valor: Decimal | None) -> str | None:
    return format(valor, "f") if valor is not None else None


def calcular_hash_payload_criacao(
    *,
    nome: NomeDoProjeto,
    descricao: DescricaoDoProjeto | None,
    objetivo: ObjetivoDoProjeto | None,
    tipo: TipoProjeto,
    ciclo_vida: CicloVidaProjeto,
    prioridade: PrioridadeProjeto,
    metodologia: MetodologiaProjeto,
    data_inicio: date | None,
    prazo_final: date | None,
    estimativa_horas: EstimativaHoras | None,
    meta_semanal_horas: MetaSemanalProjeto | None,
    configuracao: dict[str, bool],
) -> str:
    """Calcula SHA-256 canonico dos dados normalizados de criacao para validar idempotencia."""
    corpo = {
        "nome": nome.valor,
        "descricao": descricao.valor if descricao is not None else None,
        "objetivo": objetivo.valor if objetivo is not None else None,
        "tipo": tipo.value,
        "ciclo_vida": ciclo_vida.value,
        "prioridade": prioridade.value,
        "metodologia": metodologia.value,
        "data_inicio": data_inicio.isoformat() if data_inicio is not None else None,
        "prazo_final": prazo_final.isoformat() if prazo_final is not None else None,
        "estimativa_horas": _formatar_decimal_hash(
            estimativa_horas.valor if estimativa_horas is not None else None
        ),
        "meta_semanal_horas": _formatar_decimal_hash(
            meta_semanal_horas.valor if meta_semanal_horas is not None else None
        ),
        "configuracao": configuracao,
    }
    bruto = json.dumps(corpo, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()


@dataclass
class Projeto:
    """Raiz de agregado representando um Projeto dentro de um Espaco Trabalho."""

    id: UUID
    espaco_id: UUID
    criado_por_usuario_id: UUID
    nome: NomeDoProjeto
    descricao: DescricaoDoProjeto | None
    objetivo: ObjetivoDoProjeto | None
    tipo: TipoProjeto
    ciclo_vida: CicloVidaProjeto
    status: StatusProjeto
    prioridade: PrioridadeProjeto
    metodologia: MetodologiaProjeto
    data_inicio: date | None
    prazo_final: date | None
    data_encerramento: datetime | None
    estimativa_horas: EstimativaHoras | None
    meta_semanal_horas: MetaSemanalProjeto | None
    configuracao: ConfiguracaoDeProjeto
    criado_em: datetime
    atualizado_em: datetime
    chave_idempotencia: ChaveIdempotencia | None = None
    hash_idempotencia: str | None = None

    @classmethod
    def criar(
        cls,
        *,
        espaco_id: UUID,
        criado_por_usuario_id: UUID,
        nome: NomeDoProjeto,
        descricao: DescricaoDoProjeto | None = None,
        objetivo: ObjetivoDoProjeto | None = None,
        tipo: TipoProjeto = TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        ciclo_vida: CicloVidaProjeto | None = None,
        prioridade: PrioridadeProjeto = PrioridadeProjeto.NORMAL,
        metodologia: MetodologiaProjeto = MetodologiaProjeto.KANBAN,
        data_inicio: date | None = None,
        prazo_final: date | None = None,
        estimativa_horas: EstimativaHoras | None = None,
        meta_semanal_horas: MetaSemanalProjeto | None = None,
        configuracao_flags: dict[str, bool] | None = None,
        chave_idempotencia: ChaveIdempotencia | None = None,
        agora: datetime | None = None,
    ) -> Projeto:
        """Cria novo Projeto no status Planejamento com configuracao 1:1 e invariantes validadas."""
        ciclo = ciclo_vida if ciclo_vida is not None else CicloVidaProjeto.sugerido_para(tipo)

        if ciclo is CicloVidaProjeto.PRAZO_DEFINIDO and meta_semanal_horas is not None:
            raise DadosProjetoInvalidosError(
                "Meta semanal de horas não se aplica a projetos com prazo definido.",
                campo="meta_semanal_horas",
            )
        if ciclo is CicloVidaProjeto.EVOLUCAO_CONTINUA and prazo_final is not None:
            raise DadosProjetoInvalidosError(
                "Prazo final não se aplica a projetos de evolução contínua.",
                campo="prazo_final",
            )
        if data_inicio is not None and prazo_final is not None and prazo_final < data_inicio:
            raise DadosProjetoInvalidosError(
                "O prazo final não pode ser anterior à data de início.",
                campo="prazo_final",
            )

        ts = agora or datetime.now(UTC)
        projeto_id = uuid4()
        flags = configuracao_flags or {}
        configuracao = ConfiguracaoDeProjeto(
            projeto_id=projeto_id,
            criado_em=ts,
            atualizado_em=ts,
            tarefas=flags.get("tarefas", True),
            epicos=flags.get("epicos", True),
            roadmap=flags.get("roadmap", True),
            controle_horas=flags.get("controle_horas", True),
            documentacao=flags.get("documentacao", True),
            controle_financeiro=flags.get("controle_financeiro", False),
            git_deploys=flags.get("git_deploys", False),
            agentes_skills=flags.get("agentes_skills", False),
            workflows_automacoes=flags.get("workflows_automacoes", False),
        )
        hash_payload = (
            calcular_hash_payload_criacao(
                nome=nome,
                descricao=descricao,
                objetivo=objetivo,
                tipo=tipo,
                ciclo_vida=ciclo,
                prioridade=prioridade,
                metodologia=metodologia,
                data_inicio=data_inicio,
                prazo_final=prazo_final,
                estimativa_horas=estimativa_horas,
                meta_semanal_horas=meta_semanal_horas,
                configuracao=configuracao.como_dict(),
            )
            if chave_idempotencia is not None
            else None
        )
        return cls(
            id=projeto_id,
            espaco_id=espaco_id,
            criado_por_usuario_id=criado_por_usuario_id,
            nome=nome,
            descricao=descricao,
            objetivo=objetivo,
            tipo=tipo,
            ciclo_vida=ciclo,
            status=StatusProjeto.PLANEJAMENTO,
            prioridade=prioridade,
            metodologia=metodologia,
            data_inicio=data_inicio,
            prazo_final=prazo_final,
            data_encerramento=None,
            estimativa_horas=estimativa_horas,
            meta_semanal_horas=meta_semanal_horas,
            configuracao=configuracao,
            criado_em=ts,
            atualizado_em=ts,
            chave_idempotencia=chave_idempotencia,
            hash_idempotencia=hash_payload,
        )


@dataclass
class ConfiguracaoDeProjetosDoEspaco:
    """Configuracao agregada 1:1 do modulo Projetos por Espaco Trabalho (0046)."""

    espaco_id: UUID
    padroes: PadroesNovosProjetos
    recursos_padrao: RecursosModularesPadrao
    politica_carga_horaria: PoliticaCargaHoraria
    alertas: PoliticaAlertasPrazo
    visibilidade: PoliticaVisibilidadeListagem
    arquivamento: PoliticaArquivamento
    criado_em: datetime
    atualizado_em: datetime

    @classmethod
    def criar_padrao(
        cls,
        espaco_id: UUID,
        *,
        agora: datetime | None = None,
    ) -> ConfiguracaoDeProjetosDoEspaco:
        momento = agora or datetime.now(UTC)
        return cls(
            espaco_id=espaco_id,
            padroes=PadroesNovosProjetos(),
            recursos_padrao=RecursosModularesPadrao(),
            politica_carga_horaria=PoliticaCargaHoraria.ALERTA,
            alertas=PoliticaAlertasPrazo(),
            visibilidade=PoliticaVisibilidadeListagem(),
            arquivamento=PoliticaArquivamento(),
            criado_em=momento,
            atualizado_em=momento,
        )

    def atualizar(
        self,
        *,
        padroes: PadroesNovosProjetos | None = None,
        recursos_padrao: RecursosModularesPadrao | None = None,
        politica_carga_horaria: PoliticaCargaHoraria | None = None,
        alertas: PoliticaAlertasPrazo | None = None,
        visibilidade: PoliticaVisibilidadeListagem | None = None,
        arquivamento: PoliticaArquivamento | None = None,
        agora: datetime | None = None,
    ) -> None:
        if padroes is not None:
            self.padroes = padroes
        if recursos_padrao is not None:
            self.recursos_padrao = recursos_padrao
        if politica_carga_horaria is not None:
            self.politica_carga_horaria = politica_carga_horaria
        if alertas is not None:
            self.alertas = alertas
        if visibilidade is not None:
            self.visibilidade = visibilidade
        if arquivamento is not None:
            self.arquivamento = arquivamento
        self.atualizado_em = agora or datetime.now(UTC)
