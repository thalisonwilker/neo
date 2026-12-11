"""Rotas de contas e Sessao (0052)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from neo.application.identidade import Contas
from neo.application.identidade.contas import VALIDADE_SESSAO
from neo.domain.identidade import IdentidadeAutenticada
from neo.interfaces.api.deps import COOKIE_DE_SESSAO, obter_contas, obter_identidade_autenticada

router_auth = APIRouter(prefix="/v1/auth", tags=["Contas"])

ContasDep = Annotated[Contas, Depends(obter_contas)]


class CredenciaisRequest(BaseModel):
    email: str = Field(max_length=320)
    senha: str = Field(max_length=1024)


class EmailRequest(BaseModel):
    email: str = Field(max_length=320)


class TokenRequest(BaseModel):
    token: str = Field(max_length=200)


class TokenComSenhaRequest(TokenRequest):
    senha: str = Field(max_length=1024)


class TrocarSenhaRequest(BaseModel):
    senha_atual: str = Field(max_length=1024)
    senha_nova: str = Field(max_length=1024)


class MensagemResponse(BaseModel):
    mensagem: str


@router_auth.post("/cadastro", status_code=202, response_model=MensagemResponse)
async def cadastro(body: CredenciaisRequest, contas: ContasDep) -> MensagemResponse:
    """Resposta identica para e-mail novo ou ja cadastrado (AC-2)."""
    await contas.cadastrar(body.email, body.senha)
    return MensagemResponse(mensagem="Enviamos um e-mail com os próximos passos.")


@router_auth.post("/confirmar-email", status_code=204)
async def confirmar_email(body: TokenComSenhaRequest, contas: ContasDep) -> None:
    await contas.confirmar_email(body.token, body.senha)


@router_auth.post("/entrar", status_code=204)
async def entrar(
    request: Request, response: Response, body: CredenciaisRequest, contas: ContasDep
) -> None:
    token = await contas.entrar(body.email, body.senha)
    response.set_cookie(
        COOKIE_DE_SESSAO,
        token,
        max_age=int(VALIDADE_SESSAO.total_seconds()),
        path="/",
        secure=request.app.state.cookie_secure,
        httponly=True,
        samesite="lax",
    )


@router_auth.post("/sair", status_code=204)
async def sair(request: Request, response: Response, contas: ContasDep) -> None:
    token = request.cookies.get(COOKIE_DE_SESSAO)
    if token:
        await contas.sair(token)
    response.delete_cookie(
        COOKIE_DE_SESSAO,
        path="/",
        secure=request.app.state.cookie_secure,
        httponly=True,
        samesite="lax",
    )


@router_auth.post("/esqueci-senha", status_code=202, response_model=MensagemResponse)
async def esqueci_senha(body: EmailRequest, contas: ContasDep) -> MensagemResponse:
    await contas.pedir_nova_senha(body.email)
    return MensagemResponse(mensagem="Se houver uma conta, enviamos um link para o e-mail.")


@router_auth.post("/redefinir-senha", status_code=204)
async def redefinir_senha(body: TokenComSenhaRequest, contas: ContasDep) -> None:
    await contas.redefinir_senha(body.token, body.senha)


@router_auth.post("/trocar-senha", status_code=204)
async def trocar_senha(
    request: Request,
    body: TrocarSenhaRequest,
    contas: ContasDep,
    identidade: Annotated[IdentidadeAutenticada, Depends(obter_identidade_autenticada)],
) -> None:
    await contas.trocar_senha(
        identidade.usuario_id,
        request.cookies[COOKIE_DE_SESSAO],
        body.senha_atual,
        body.senha_nova,
    )
