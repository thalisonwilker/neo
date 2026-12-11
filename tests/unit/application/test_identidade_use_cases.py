"""Testes unitarios dos casos de uso de Identidade (0037 AC-6 a AC-8 e 0040)."""

from __future__ import annotations

import ast
import logging
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import UUID

import pytest

from neo.application.identidade import ConcluirPrimeiroAcesso, CriarEspaco, ObterUsuario
from neo.application.identidade.contas import Contas
from neo.domain.identidade import (
    CredenciaisInvalidasError,
    DadosInvalidosError,
    Email,
    Espaco,
    IdentidadeAutenticada,
    MetaSemanal,
    PrimeiroAcessoJaConcluidoError,
    PrimeiroAcessoPendenteError,
    TipoEspaco,
    TokenInvalidoError,
    Usuario,
)


class RepoUsuariosEmMemoria:
    """Repositorio fake de Usuarios em memoria para testes de unidade."""

    def __init__(self) -> None:
        self._por_id: dict[UUID, Usuario] = {}

    def semear(self) -> IdentidadeAutenticada:
        usuario = Usuario.registrar(email=Email("ok@example.com"), senha_hash="hash")
        self._por_id[usuario.id] = usuario
        return IdentidadeAutenticada(usuario.id)

    async def buscar_por_id(self, usuario_id: UUID) -> Usuario | None:
        return deepcopy(self._por_id.get(usuario_id))

    async def salvar_primeiro_acesso(self, usuario: Usuario, espaco: Espaco) -> Usuario:
        if self._por_id[usuario.id].primeiro_acesso_concluido:
            raise PrimeiroAcessoJaConcluidoError()
        self._por_id[usuario.id] = deepcopy(usuario)
        return deepcopy(usuario)

    async def adicionar_espaco(self, espaco: Espaco) -> None:
        self._por_id[espaco.usuario_id].espacos.append(deepcopy(espaco))


def test_application_identidade_depende_apenas_do_dominio() -> None:
    """Regra de dependencias: application/ importa apenas domain/ e stdlib."""
    app_dir = Path(__file__).resolve().parents[3] / "src" / "neo" / "application"
    proibidos = {
        "fastapi",
        "starlette",
        "sqlalchemy",
        "alembic",
        "pydantic",
        "httpx",
        "jwt",
        "typer",
    }
    for py_file in app_dir.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in proibidos
                    assert not alias.name.startswith("neo.infrastructure")
                    assert not alias.name.startswith("neo.interfaces")
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in proibidos
                assert not node.module.startswith("neo.infrastructure")
                assert not node.module.startswith("neo.interfaces")


async def test_sessao_sem_usuario_e_recusada() -> None:
    """0052 AC-6: Sessao cuja conta nao existe nao da acesso."""
    usuarios = RepoUsuariosEmMemoria()
    with pytest.raises(TokenInvalidoError):
        await ObterUsuario(usuarios).executar(IdentidadeAutenticada(UUID(int=1)))


class _HasherContador:
    def __init__(self) -> None:
        self.geracoes = self.conferencias = 0

    def gerar(self, senha: str) -> str:
        self.geracoes += 1
        return "hash"

    def conferir(self, senha_hash: str, senha: str) -> bool:
        self.conferencias += 1
        return False


async def test_0052_AC_4_entrada_sem_conta_custa_uma_conferencia() -> None:
    """0052 AC-4: o tempo de resposta nao revela se o e-mail tem conta."""
    usuarios = AsyncMock()
    usuarios.buscar_por_email.return_value = None
    tentativas = AsyncMock()
    tentativas.registrar_e_contar.return_value = 1
    hasher = _HasherContador()
    contas = Contas(usuarios, AsyncMock(), AsyncMock(), tentativas, hasher, AsyncMock(), "x")

    for _ in range(2):
        with pytest.raises(CredenciaisInvalidasError):
            await contas.entrar("ninguem@example.com", "senha-qualquer")

    assert (hasher.geracoes, hasher.conferencias) == (1, 2)


async def test_AC_6_AC_7_AC_8_concluir_primeiro_acesso_e_validacoes() -> None:
    """AC-6, AC-7 e AC-8: conclui primeiro acesso uma vez, valida campos e rejeita repeticao."""
    repo_usuarios = RepoUsuariosEmMemoria()
    concluir = ConcluirPrimeiroAcesso(repo_usuarios, ObterUsuario(repo_usuarios))
    identidade = repo_usuarios.semear()

    with pytest.raises(DadosInvalidosError) as exc_nome:
        await concluir.executar(identidade, "   ", "Neo", "trabalho")
    assert exc_nome.value.campo == "nome_exibicao"

    with pytest.raises(DadosInvalidosError) as exc_tipo:
        await concluir.executar(identidade, "Thalyson", "Neo", "invalido")
    assert exc_tipo.value.campo == "espaco.tipo"

    salvo = await concluir.executar(identidade, "  Thalyson  ", "  Neo  ", "trabalho")
    assert salvo.primeiro_acesso_concluido is True
    assert salvo.nome_exibicao is not None and salvo.nome_exibicao.valor == "Thalyson"
    assert len(salvo.espacos) == 1
    assert salvo.espacos[0].tipo is TipoEspaco.TRABALHO

    with pytest.raises(PrimeiroAcessoJaConcluidoError):
        await concluir.executar(identidade, "Outro", "Outro", "pessoal")


async def _montar_criar_espaco(
    concluir_primeiro: bool = True,
) -> tuple[CriarEspaco, RepoUsuariosEmMemoria, IdentidadeAutenticada]:
    repo_usuarios = RepoUsuariosEmMemoria()
    obter_usuario = ObterUsuario(repo_usuarios)
    identidade = repo_usuarios.semear()
    if concluir_primeiro:
        concluir = ConcluirPrimeiroAcesso(repo_usuarios, obter_usuario)
        await concluir.executar(identidade, "Thalyson", "Neo", "trabalho")
    return CriarEspaco(repo_usuarios, obter_usuario), repo_usuarios, identidade


async def test_0040_AC_1_criar_espaco_persiste_e_registra_evento(
    caplog: pytest.LogCaptureFixture,
) -> None:
    criar, repo, identidade = await _montar_criar_espaco()
    with caplog.at_level(logging.INFO, logger="neo.application.identidade"):
        espaco = await criar.executar(identidade, "  Faculdade  ", "estudos", 12, True)
    assert espaco.nome.valor == "Faculdade"
    assert espaco.meta_semanal == MetaSemanal(12)
    assert espaco.agentes_sugeridos is True

    usuario = await repo.buscar_por_id(identidade.usuario_id)
    assert usuario is not None
    assert [e.nome.valor for e in usuario.espacos] == ["Neo", "Faculdade"]

    log = caplog.text
    assert "evento=EspacoCriado" in log and "tipo=estudos" in log
    assert "Faculdade" not in log and "ok@example.com" not in log


async def test_0040_AC_2_meta_e_agentes_omitidos() -> None:
    criar, _, identidade = await _montar_criar_espaco()
    espaco = await criar.executar(identidade, "Casa", "pessoal")
    assert espaco.meta_semanal == MetaSemanal(8)
    assert espaco.agentes_sugeridos is False


@pytest.mark.parametrize(
    ("nome", "tipo", "meta", "campo"),
    [
        ("   ", "trabalho", None, "nome"),
        ("x" * 101, "trabalho", None, "nome"),
        ("Ok", "lazer", None, "tipo"),
        ("Ok", "trabalho", 0, "meta_semanal"),
        ("Ok", "trabalho", 169, "meta_semanal"),
    ],
)
async def test_0040_AC_3_dados_invalidos_nao_gravam(
    nome: str, tipo: str, meta: int | None, campo: str
) -> None:
    criar, repo, identidade = await _montar_criar_espaco()
    with pytest.raises(DadosInvalidosError) as exc_info:
        await criar.executar(identidade, nome, tipo, meta)
    assert exc_info.value.campo == campo
    usuario = await repo.buscar_por_id(identidade.usuario_id)
    assert usuario is not None and len(usuario.espacos) == 1


async def test_0040_AC_4_primeiro_acesso_pendente() -> None:
    criar, repo, identidade = await _montar_criar_espaco(concluir_primeiro=False)
    with pytest.raises(PrimeiroAcessoPendenteError):
        await criar.executar(identidade, "Neo", "trabalho")
    usuario = await repo.buscar_por_id(identidade.usuario_id)
    assert usuario is not None and usuario.espacos == []


async def test_0040_AC_6_primeiro_acesso_cria_espaco_com_meta_sugerida() -> None:
    _, repo, identidade = await _montar_criar_espaco()
    usuario = await repo.buscar_por_id(identidade.usuario_id)
    assert usuario is not None
    assert usuario.espacos[0].meta_semanal == MetaSemanal(30)
    assert usuario.espacos[0].agentes_sugeridos is False
