"""Testes de aceite (E2E) de contas e identidade da API (0052 e 0037 AC-1, AC-6 a AC-9)."""

from __future__ import annotations

import asyncio
import logging
import re
import secrets
import sqlite3
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid5

import httpx
import pytest

import neo.infrastructure.db.models  # noqa: F401
from neo.application.identidade.contas import hash_de_token
from neo.domain.identidade import Email
from neo.infrastructure.api_settings import ApiSettings
from neo.infrastructure.db import (
    Base,
    RepositorioDeUsuariosSQLAlchemy,
    criar_engine,
    criar_session_factory,
    verificar_conexao_banco,
)
from neo.interfaces.api import create_app

PAINEL = "http://localhost:3100"
SENHA = "senha-bem-comprida"


class _CaixaDeSaida:
    def __init__(self) -> None:
        self.enviados: list[tuple[str, str, str]] = []

    async def enviar(self, destinatario: Email, assunto: str, corpo: str) -> None:
        self.enviados.append((destinatario.valor, assunto, corpo))

    def ultimo_token(self) -> str:
        achado = re.search(r"#token=([\w-]+)", self.enviados[-1][2])
        assert achado, self.enviados[-1][2]
        return achado.group(1)


@dataclass
class _ApiTestHarness:
    client: httpx.AsyncClient
    repo_usuarios: RepositorioDeUsuariosSQLAlchemy
    caixa: _CaixaDeSaida
    banco: Path
    app: Any
    db_ok: bool = True

    def assinar(self, *, sub: str = "user_ok", expira_em: timedelta = timedelta(days=1)) -> str:
        """Cria (se preciso) um Usuario confirmado e abre uma Sessao para ele."""
        usuario_id = uuid5(NAMESPACE_URL, sub).hex
        token = secrets.token_urlsafe(32)
        agora = datetime.now(UTC).replace(tzinfo=None)
        with sqlite3.connect(self.banco) as conexao:
            conexao.execute(
                "INSERT OR IGNORE INTO usuarios "
                "(id, email, senha_hash, email_confirmado_em, criado_em) VALUES (?, ?, ?, ?, ?)",
                (usuario_id, f"{sub}@neo.test", "sem-senha", str(agora), str(agora)),
            )
            conexao.execute(
                "INSERT INTO sessoes (token_hash, usuario_id, expira_em) VALUES (?, ?, ?)",
                (hash_de_token(token), usuario_id, str(agora + expira_em)),
            )
        return token

    def headers(self, token: str) -> dict[str, str]:
        return {"Cookie": f"neo_sessao={token}"}

    async def cadastrar(self, email: str, senha: str = SENHA) -> httpx.Response:
        return await self.client.post("/v1/auth/cadastro", json={"email": email, "senha": senha})

    async def entrar(self, email: str, senha: str = SENHA) -> httpx.Response:
        self.client.cookies.clear()
        resposta = await self.client.post("/v1/auth/entrar", json={"email": email, "senha": senha})
        self.client.cookies.clear()
        return resposta

    async def conta_confirmada(self, email: str) -> str:
        """Cadastra, confirma e entra; devolve o token da Sessao."""
        await self.cadastrar(email)
        res = await self.client.post(
            "/v1/auth/confirmar-email", json={"token": self.caixa.ultimo_token(), "senha": SENHA}
        )
        assert res.status_code == 204
        return _token_do_cookie(await self.entrar(email))


def _token_do_cookie(resposta: httpx.Response) -> str:
    assert resposta.status_code == 204, resposta.text
    return resposta.headers["set-cookie"].split("neo_sessao=")[1].split(";")[0]


@pytest.fixture
async def api_harness(tmp_path: Path) -> AsyncIterator[_ApiTestHarness]:
    """App FastAPI real sobre SQLite async, com caixa de saida de e-mail em memoria."""
    banco = tmp_path / "api_e2e.db"
    engine = criar_engine(f"sqlite+aiosqlite:///{banco}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    repo_usuarios = RepositorioDeUsuariosSQLAlchemy(criar_session_factory(engine))
    caixa = _CaixaDeSaida()

    async def _health() -> bool:
        return await verificar_conexao_banco(engine)

    app = create_app(
        settings=ApiSettings(NEO_PAINEL_URL=PAINEL, NEO_COOKIE_SECURE=True),
        enviador_de_email=caixa,
        repo_usuarios=repo_usuarios,
        health_check=_health,
    )

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://api.test") as client:
        harness = _ApiTestHarness(
            client=client, repo_usuarios=repo_usuarios, caixa=caixa, banco=banco, app=app
        )

        async def _health_dinamico() -> bool:
            return harness.db_ok and await verificar_conexao_banco(engine)

        app.state.health_check = _health_dinamico
        yield harness

    await engine.dispose()


async def test_AC_1_health_sem_token_ok_e_erro_banco(api_harness: _ApiTestHarness) -> None:
    res_ok = await api_harness.client.get("/health")
    assert res_ok.status_code == 200
    assert res_ok.json() == {"status": "ok", "db": "ok"}

    api_harness.db_ok = False
    res_erro = await api_harness.client.get("/health")
    assert res_erro.status_code == 503


async def test_0052_AC_1_cadastro_envia_confirmacao_e_valida(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    assert (await h.cadastrar("  Ana@Exemplo.com ")).status_code == 202
    assert h.caixa.enviados[-1][0] == "ana@exemplo.com"
    assert "/auth/confirmar-email#token=" in h.caixa.enviados[-1][2]

    curta = await h.cadastrar("b@exemplo.com", "curta")
    assert (curta.status_code, curta.json()["campo"]) == (422, "senha")
    longa = await h.cadastrar("b@exemplo.com", "x" * 129)
    assert longa.status_code == 422
    invalido = await h.cadastrar("nao-e-email")
    assert (invalido.status_code, invalido.json()["campo"]) == (422, "email")


async def test_0052_AC_2_email_existente_nao_e_revelado(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    novo = await h.cadastrar("ana@exemplo.com")
    repetido = await h.cadastrar("ana@exemplo.com", "outra-senha-grande")

    assert (repetido.status_code, repetido.json()) == (novo.status_code, novo.json())
    assert "já tem uma" in h.caixa.enviados[-1][2]
    # A senha original continua valendo.
    assert (await h.entrar("ana@exemplo.com", "outra-senha-grande")).status_code == 401
    assert (await h.entrar("ana@exemplo.com")).status_code == 403


async def test_0052_AC_3_confirmacao_de_uso_unico_e_expiravel(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    await h.cadastrar("ana@exemplo.com")
    token = h.caixa.ultimo_token()
    url = "/v1/auth/confirmar-email"

    assert (await h.client.post(url, json={"token": token, "senha": SENHA})).status_code == 204
    usado = await h.client.post(url, json={"token": token, "senha": SENHA})
    assert (usado.status_code, usado.json()["erro"]) == (400, "link_invalido")

    await h.cadastrar("bia@exemplo.com")
    with sqlite3.connect(h.banco) as conexao:
        conexao.execute("UPDATE tokens_de_conta SET expira_em = '2000-01-01 00:00:00'")
    expirado = await h.client.post(url, json={"token": h.caixa.ultimo_token(), "senha": SENHA})
    assert expirado.status_code == 400


async def test_0052_AC_3_confirmacao_exige_a_senha_da_conta(
    api_harness: _ApiTestHarness,
) -> None:
    h = api_harness
    # Um terceiro cadastra o e-mail da Ana; ela recebe o link, mas nao sabe a senha dele.
    await h.cadastrar("ana@exemplo.com", "senha-do-invasor")
    token = h.caixa.ultimo_token()
    url = "/v1/auth/confirmar-email"

    assert (await h.client.post(url, json={"token": token})).status_code == 422
    errada = await h.client.post(url, json={"token": token, "senha": SENHA})
    assert (errada.status_code, errada.json()["campo"]) == (422, "senha")
    invasor = await h.entrar("ana@exemplo.com", "senha-do-invasor")
    assert invasor.json()["erro"] == "email_nao_confirmado"

    # O link continua valendo para quem sabe a senha.
    certa = await h.client.post(url, json={"token": token, "senha": "senha-do-invasor"})
    assert certa.status_code == 204


async def test_0052_AC_3_AC_5_confirmacao_limita_tentativas(
    api_harness: _ApiTestHarness,
) -> None:
    h = api_harness
    await h.cadastrar("ana@exemplo.com")
    corpo = {"token": h.caixa.ultimo_token(), "senha": "senha-errada-aqui"}
    for _ in range(5):
        res = await h.client.post("/v1/auth/confirmar-email", json=corpo)
        assert res.status_code == 422

    bloqueado = await h.client.post("/v1/auth/confirmar-email", json={**corpo, "senha": SENHA})
    assert bloqueado.status_code == 429


async def test_0052_AC_4_entrar(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    await h.cadastrar("ana@exemplo.com")
    pendente = await h.entrar("ana@exemplo.com")
    assert (pendente.status_code, pendente.json()["erro"]) == (403, "email_nao_confirmado")
    await h.client.post(
        "/v1/auth/confirmar-email", json={"token": h.caixa.ultimo_token(), "senha": SENHA}
    )

    ok = await h.entrar("ANA@exemplo.com")
    cookie = ok.headers["set-cookie"].lower()
    assert ok.status_code == 204
    assert "httponly" in cookie and "samesite=lax" in cookie and "secure" in cookie

    errada = await h.entrar("ana@exemplo.com", "senha-errada-aqui")
    inexistente = await h.entrar("ninguem@exemplo.com")
    assert errada.status_code == inexistente.status_code == 401
    assert errada.json() == inexistente.json()


async def test_0052_AC_5_limite_de_tentativas(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    await h.conta_confirmada("ana@exemplo.com")
    for _ in range(5):
        assert (await h.entrar("ana@exemplo.com", "senha-errada-aqui")).status_code == 401

    bloqueado = await h.entrar("ana@exemplo.com")
    assert (bloqueado.status_code, bloqueado.json()["erro"]) == (429, "muitas_tentativas")

    with sqlite3.connect(h.banco) as conexao:
        conexao.execute("UPDATE tentativas SET em = '2000-01-01 00:00:00'")
    assert (await h.entrar("ana@exemplo.com")).status_code == 204


async def test_0052_AC_6_rotas_protegidas(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    vencida = h.assinar(expira_em=timedelta(seconds=-10))
    for headers in ({}, h.headers("inventado"), h.headers(vencida)):
        res = await h.client.get("/v1/me", headers=headers)
        assert (res.status_code, res.json()["erro"]) == (401, "token_invalido")

    ana = await h.client.get("/v1/me", headers=h.headers(h.assinar(sub="ana")))
    bia = await h.client.get("/v1/me", headers=h.headers(h.assinar(sub="bia")))
    assert (ana.json()["email"], bia.json()["email"]) == ("ana@neo.test", "bia@neo.test")


async def test_0052_AC_7_sair_revoga_no_servidor(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    token = await h.conta_confirmada("ana@exemplo.com")
    res = await h.client.post("/v1/auth/sair", headers=h.headers(token))

    assert res.status_code == 204
    assert 'neo_sessao=""' in res.headers["set-cookie"]
    assert (await h.client.get("/v1/me", headers=h.headers(token))).status_code == 401


async def test_0052_AC_8_pedir_nova_senha_sem_revelar_e_com_limite(
    api_harness: _ApiTestHarness,
) -> None:
    h = api_harness
    await h.conta_confirmada("ana@exemplo.com")
    with sqlite3.connect(h.banco) as conexao:
        conexao.execute("DELETE FROM tentativas")
    antes = len(h.caixa.enviados)
    url = "/v1/auth/esqueci-senha"

    existe = await h.client.post(url, json={"email": "ana@exemplo.com"})
    nao_existe = await h.client.post(url, json={"email": "ninguem@exemplo.com"})
    assert (existe.status_code, existe.json()) == (nao_existe.status_code, nao_existe.json())
    assert len(h.caixa.enviados) == antes + 1

    for _ in range(5):
        await h.client.post(url, json={"email": "ana@exemplo.com"})
    assert len(h.caixa.enviados) == antes + 3


async def test_0052_AC_9_redefinir_senha(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    sessao = await h.conta_confirmada("ana@exemplo.com")
    url = "/v1/auth/redefinir-senha"
    await h.client.post("/v1/auth/esqueci-senha", json={"email": "ana@exemplo.com"})
    antigo = h.caixa.ultimo_token()
    await h.client.post("/v1/auth/esqueci-senha", json={"email": "ana@exemplo.com"})
    atual = h.caixa.ultimo_token()

    nova = "senha-nova-bem-grande"
    assert (await h.client.post(url, json={"token": atual, "senha": nova})).status_code == 204
    for token in (atual, antigo):
        res = await h.client.post(url, json={"token": token, "senha": nova})
        assert res.status_code == 400
    assert (await h.client.get("/v1/me", headers=h.headers(sessao))).status_code == 401
    assert (await h.entrar("ana@exemplo.com", nova)).status_code == 204


async def test_0052_AC_10_segredos_fora_do_banco_e_dos_logs(
    api_harness: _ApiTestHarness, caplog: pytest.LogCaptureFixture
) -> None:
    h = api_harness
    with caplog.at_level(logging.INFO):
        sessao = await h.conta_confirmada("segredo@exemplo.com")
        await h.entrar("segredo@exemplo.com", "senha-errada-aqui")

    with sqlite3.connect(h.banco) as conexao:
        senha_hash = conexao.execute("SELECT senha_hash FROM usuarios").fetchone()[0]
        guardados = [r[0] for r in conexao.execute("SELECT token_hash FROM sessoes")]
    assert senha_hash.startswith("$argon2id$")
    assert sessao not in guardados and hash_de_token(sessao) in guardados

    logs = "\n".join(r.getMessage() for r in caplog.records)
    for proibido in (SENHA, "senha-errada-aqui", sessao, "segredo@exemplo.com", senha_hash):
        assert proibido not in logs
    assert "s***@exemplo.com" in logs


async def test_0052_AC_11_origem_dos_pedidos(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    corpo = {"email": "ana@exemplo.com", "senha": SENHA}
    url = "/v1/auth/cadastro"

    de_fora = await h.client.post(url, json=corpo, headers={"Origin": "https://evil.example"})
    assert (de_fora.status_code, de_fora.json()["erro"]) == (403, "origem_recusada")
    assert h.caixa.enviados == []

    do_painel = await h.client.post(url, json=corpo, headers={"Origin": PAINEL})
    assert do_painel.status_code == 202


async def test_0052_AC_12_trocar_senha_revoga_outras_sessoes(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    atual = await h.conta_confirmada("ana@exemplo.com")
    outra = _token_do_cookie(await h.entrar("ana@exemplo.com"))
    url = "/v1/auth/trocar-senha"
    nova = "senha-nova-bem-grande"

    errada = await h.client.post(
        url, json={"senha_atual": "x" * 12, "senha_nova": nova}, headers=h.headers(atual)
    )
    assert (errada.status_code, errada.json()["campo"]) == (422, "senha_atual")
    ok = await h.client.post(
        url, json={"senha_atual": SENHA, "senha_nova": nova}, headers=h.headers(atual)
    )
    assert ok.status_code == 204
    assert (await h.client.get("/v1/me", headers=h.headers(atual))).status_code == 200
    assert (await h.client.get("/v1/me", headers=h.headers(outra))).status_code == 401


async def test_0052_borda_cadastros_simultaneos(api_harness: _ApiTestHarness) -> None:
    h = api_harness
    respostas = await asyncio.gather(h.cadastrar("dup@exemplo.com"), h.cadastrar("dup@exemplo.com"))
    assert [r.status_code for r in respostas] == [202, 202]
    with sqlite3.connect(h.banco) as conexao:
        assert conexao.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 1


async def test_AC_6_AC_7_AC_8_primeiro_acesso_validacoes_e_repeticao(
    api_harness: _ApiTestHarness,
) -> None:
    """0037 AC-6 a AC-8: conclui o Primeiro acesso, valida 422 e bloqueia 409."""
    headers = api_harness.headers(api_harness.assinar())
    url = "/v1/primeiro-acesso"

    invalidos = [
        ("   ", "Neo", "trabalho", "nome_exibicao"),
        ("a" * 61, "Neo", "trabalho", "nome_exibicao"),
        ("Ana", "  ", "trabalho", "espaco.nome"),
        ("Ana", "b" * 101, "trabalho", "espaco.nome"),
        ("Ana", "Neo", "invalido", "espaco.tipo"),
    ]
    for nome, espaco, tipo, campo in invalidos:
        res = await api_harness.client.post(
            url,
            headers=headers,
            json={"nome_exibicao": nome, "espaco": {"nome": espaco, "tipo": tipo}},
        )
        assert (res.status_code, res.json()["campo"]) == (422, campo)

    ok = await api_harness.client.post(
        url,
        headers=headers,
        json={"nome_exibicao": "  Ana  ", "espaco": {"nome": "  Neo  ", "tipo": "trabalho"}},
    )
    assert ok.status_code == 201
    assert ok.json()["nome_exibicao"] == "Ana"
    assert [e["nome"] for e in ok.json()["espacos"]] == ["Neo"]

    de_novo = await api_harness.client.post(
        url,
        headers=headers,
        json={"nome_exibicao": "Novo", "espaco": {"nome": "Outro", "tipo": "pessoal"}},
    )
    assert (de_novo.status_code, de_novo.json()["erro"]) == (409, "primeiro_acesso_ja_concluido")
