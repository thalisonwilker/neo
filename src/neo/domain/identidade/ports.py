"""Portas (interfaces) do bounded context Identidade."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from neo.domain.identidade.entities import Espaco, FinalidadeDoToken, Usuario
from neo.domain.identidade.value_objects import Email


class HasherDeSenha(Protocol):
    """Porta de hash de senha."""

    def gerar(self, senha: str) -> str: ...

    def conferir(self, senha_hash: str, senha: str) -> bool: ...


class EnviadorDeEmail(Protocol):
    """Porta de envio de e-mail. Nao deve atrasar nem falhar o caso de uso."""

    async def enviar(self, destinatario: Email, assunto: str, corpo: str) -> None: ...


class RepositorioDeUsuarios(Protocol):
    """Porta de persistencia para o agregado Usuario e seus Espacos."""

    async def buscar_por_id(self, usuario_id: UUID) -> Usuario | None: ...

    async def buscar_por_email(self, email: Email) -> Usuario | None: ...

    async def criar_ou_obter_existente(self, usuario: Usuario) -> tuple[Usuario, bool]: ...

    async def definir_senha(self, usuario_id: UUID, senha_hash: str) -> None: ...

    async def confirmar_email(self, usuario_id: UUID, agora: datetime) -> None: ...

    async def salvar_primeiro_acesso(self, usuario: Usuario, espaco: Espaco) -> Usuario: ...

    async def adicionar_espaco(self, espaco: Espaco) -> None: ...


class RepositorioDeSessoes(Protocol):
    """Porta de persistencia das Sessoes. Recebe apenas o hash do token."""

    async def criar(self, token_hash: str, usuario_id: UUID, expira_em: datetime) -> None: ...

    async def usuario_da_sessao(self, token_hash: str, agora: datetime) -> UUID | None: ...

    async def revogar(self, token_hash: str) -> None: ...

    async def revogar_do_usuario(
        self, usuario_id: UUID, *, exceto_hash: str | None = None
    ) -> None: ...


class RepositorioDeTokensDeConta(Protocol):
    """Porta de persistencia dos Tokens de conta. Recebe apenas o hash do token."""

    async def criar(
        self,
        token_hash: str,
        usuario_id: UUID,
        finalidade: FinalidadeDoToken,
        expira_em: datetime,
    ) -> None: ...

    async def consultar(
        self, token_hash: str, finalidade: FinalidadeDoToken, agora: datetime
    ) -> UUID | None:
        """Devolve o dono de um token valido, sem gasta-lo."""
        ...

    async def consumir(
        self, token_hash: str, finalidade: FinalidadeDoToken, agora: datetime
    ) -> UUID | None:
        """Gasta o token de forma atomica; devolve o usuario ou None se invalido."""
        ...

    async def invalidar_do_usuario(self, usuario_id: UUID) -> None: ...


class RepositorioDeTentativas(Protocol):
    """Porta do limite de tentativas por chave."""

    async def registrar_e_contar(self, chave: str, agora: datetime, desde: datetime) -> int: ...

    async def limpar(self, chave: str) -> None: ...
