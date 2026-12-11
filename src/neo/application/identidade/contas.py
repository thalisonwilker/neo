"""Casos de uso de contas, Sessao e senha (0052)."""

from __future__ import annotations

import hashlib
import logging
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

from neo.domain.identidade import (
    CredenciaisInvalidasError,
    DadosInvalidosError,
    Email,
    EmailNaoConfirmadoError,
    EnviadorDeEmail,
    FinalidadeDoToken,
    HasherDeSenha,
    LinkInvalidoError,
    MuitasTentativasError,
    RepositorioDeSessoes,
    RepositorioDeTentativas,
    RepositorioDeTokensDeConta,
    RepositorioDeUsuarios,
    Senha,
    Usuario,
)

logger = logging.getLogger("neo.application.identidade")

VALIDADE_SESSAO = timedelta(days=30)
VALIDADE_CONFIRMACAO = timedelta(hours=24)
VALIDADE_REDEFINICAO = timedelta(hours=1)
JANELA_ENTRADA = timedelta(minutes=15)
MAXIMO_ENTRADAS = 5
JANELA_ENVIO = timedelta(hours=1)
MAXIMO_ENVIOS = 3


def hash_de_token(token: str) -> str:
    """O banco so guarda o SHA-256 dos tokens, que sao aleatorios de 256 bits."""
    return hashlib.sha256(token.encode()).hexdigest()


def _agora_utc() -> datetime:
    return datetime.now(UTC)


@dataclass
class Contas:
    """Cadastro, confirmacao, entrada, saida e senha."""

    usuarios: RepositorioDeUsuarios
    sessoes: RepositorioDeSessoes
    tokens: RepositorioDeTokensDeConta
    tentativas: RepositorioDeTentativas
    hasher: HasherDeSenha
    email: EnviadorDeEmail
    url_do_painel: str
    agora: Callable[[], datetime] = _agora_utc
    _hash_sem_conta: str = field(init=False, repr=False)

    def __post_init__(self) -> None:
        # Calculado uma vez: a entrada sem conta custa o mesmo que a com conta.
        self._hash_sem_conta = self.hasher.gerar(secrets.token_urlsafe(32))

    async def cadastrar(self, email_bruto: str, senha_bruta: str) -> None:
        """Cria a conta. A resposta e a mesma quando o e-mail ja existe (AC-2)."""
        email = Email(email_bruto)
        senha = Senha(senha_bruta)
        # O hash e calculado nos dois caminhos para nao revelar a conta pelo tempo de resposta.
        senha_hash = self.hasher.gerar(senha.valor)
        usuario, criado = await self.usuarios.criar_ou_obter_existente(
            Usuario.registrar(email=email, senha_hash=senha_hash, agora=self.agora())
        )
        if criado:
            logger.info("evento=ContaCadastrada usuario_id=%s", usuario.id)
            await self._enviar_confirmacao(usuario)
        elif await self._pode_enviar(email):
            await self.email.enviar(
                email,
                "Tentativa de cadastro no Neo",
                "Alguém tentou criar uma conta no Neo com este e-mail, que já tem uma.\n"
                f"Se foi você, entre em {self.url_do_painel}/auth/sign-in ou redefina a senha.",
            )

    async def confirmar_email(self, token: str, senha: str) -> None:
        """Confirma a conta com o link e a senha de quem a criou (AC-3)."""
        token_hash = hash_de_token(token)
        finalidade = FinalidadeDoToken.CONFIRMAR_EMAIL
        usuario_id = await self.tokens.consultar(token_hash, finalidade, self.agora())
        usuario = await self.usuarios.buscar_por_id(usuario_id) if usuario_id else None
        if usuario is None:
            raise LinkInvalidoError()
        # O link so e gasto com a senha certa: um erro de digitacao nao o inutiliza.
        await self._exigir_senha(usuario, senha, campo="senha")
        if await self.tokens.consumir(token_hash, finalidade, self.agora()) is None:
            raise LinkInvalidoError()
        await self.usuarios.confirmar_email(usuario.id, self.agora())
        logger.info("evento=EmailConfirmado usuario_id=%s", usuario.id)

    async def entrar(self, email_bruto: str, senha: str) -> str:
        """Abre uma Sessao e devolve o token que vai no cookie (AC-4, AC-5)."""
        try:
            email = Email(email_bruto)
        except DadosInvalidosError as exc:
            raise CredenciaisInvalidasError() from exc

        chave = f"entrar:{email.valor}"
        agora = self.agora()
        # Registra antes de conferir: tentativas simultaneas nao furam o limite.
        total = await self.tentativas.registrar_e_contar(chave, agora, agora - JANELA_ENTRADA)
        if total > MAXIMO_ENTRADAS:
            logger.warning("evento=EntradaBloqueada email=%s", email.mascarado())
            raise MuitasTentativasError()

        usuario = await self.usuarios.buscar_por_email(email)
        senha_hash = usuario.senha_hash if usuario else self._hash_sem_conta
        if not self.hasher.conferir(senha_hash, senha[:128]) or usuario is None:
            logger.warning("evento=EntradaRecusada email=%s", email.mascarado())
            raise CredenciaisInvalidasError()

        await self.tentativas.limpar(chave)
        if not usuario.email_confirmado:
            await self._enviar_confirmacao(usuario)
            raise EmailNaoConfirmadoError()
        logger.info("evento=Entrada usuario_id=%s", usuario.id)
        return await self._abrir_sessao(usuario.id)

    async def usuario_da_sessao(self, token: str) -> UUID | None:
        """Devolve o dono de uma Sessao valida."""
        return await self.sessoes.usuario_da_sessao(hash_de_token(token), self.agora())

    async def sair(self, token: str) -> None:
        """Revoga a Sessao no servidor (AC-7)."""
        await self.sessoes.revogar(hash_de_token(token))

    async def pedir_nova_senha(self, email_bruto: str) -> None:
        """Envia o link de redefinicao, se a conta existir (AC-8)."""
        email = Email(email_bruto)
        usuario = await self.usuarios.buscar_por_email(email)
        if not await self._pode_enviar(email) or usuario is None:
            return
        token = await self._emitir_token(
            usuario.id, FinalidadeDoToken.REDEFINIR_SENHA, VALIDADE_REDEFINICAO
        )
        await self.email.enviar(
            email,
            "Redefinir sua senha do Neo",
            "Use o link abaixo para criar uma nova senha. Ele vale por 1 hora.\n\n"
            f"{self.url_do_painel}/auth/redefinir-senha#token={token}",
        )

    async def redefinir_senha(self, token: str, senha_nova: str) -> None:
        """Troca a senha pelo link, confirma o e-mail e encerra as Sessoes (AC-9)."""
        senha = Senha(senha_nova)
        usuario_id = await self.tokens.consumir(
            hash_de_token(token), FinalidadeDoToken.REDEFINIR_SENHA, self.agora()
        )
        if usuario_id is None:
            raise LinkInvalidoError()
        await self.usuarios.definir_senha(usuario_id, self.hasher.gerar(senha.valor))
        await self.usuarios.confirmar_email(usuario_id, self.agora())
        await self.sessoes.revogar_do_usuario(usuario_id)
        await self.tokens.invalidar_do_usuario(usuario_id)
        logger.info("evento=SenhaRedefinida usuario_id=%s", usuario_id)

    async def trocar_senha(
        self, usuario_id: UUID, token_atual: str, senha_atual: str, senha_nova: str
    ) -> None:
        """Troca a senha de quem ja entrou, mantendo apenas a Sessao atual (AC-12)."""
        usuario = await self.usuarios.buscar_por_id(usuario_id)
        senha = Senha(senha_nova)
        if usuario is None:
            raise CredenciaisInvalidasError()
        await self._exigir_senha(usuario, senha_atual, campo="senha_atual")
        await self.usuarios.definir_senha(usuario_id, self.hasher.gerar(senha.valor))
        await self.sessoes.revogar_do_usuario(usuario_id, exceto_hash=hash_de_token(token_atual))
        await self.tokens.invalidar_do_usuario(usuario_id)
        logger.info("evento=SenhaTrocada usuario_id=%s", usuario_id)

    async def _exigir_senha(self, usuario: Usuario, senha: str, *, campo: str) -> None:
        """Confere a senha da conta sob o mesmo limite de tentativas da entrada."""
        chave = f"entrar:{usuario.email.valor}"
        agora = self.agora()
        total = await self.tentativas.registrar_e_contar(chave, agora, agora - JANELA_ENTRADA)
        if total > MAXIMO_ENTRADAS:
            raise MuitasTentativasError()
        if not self.hasher.conferir(usuario.senha_hash, senha[:128]):
            raise DadosInvalidosError("A senha está incorreta.", campo=campo)
        await self.tentativas.limpar(chave)

    async def _abrir_sessao(self, usuario_id: UUID) -> str:
        token = secrets.token_urlsafe(32)
        await self.sessoes.criar(hash_de_token(token), usuario_id, self.agora() + VALIDADE_SESSAO)
        return token

    async def _emitir_token(
        self, usuario_id: UUID, finalidade: FinalidadeDoToken, validade: timedelta
    ) -> str:
        token = secrets.token_urlsafe(32)
        await self.tokens.criar(
            hash_de_token(token), usuario_id, finalidade, self.agora() + validade
        )
        return token

    async def _pode_enviar(self, email: Email) -> bool:
        agora = self.agora()
        total = await self.tentativas.registrar_e_contar(
            f"envio:{email.valor}", agora, agora - JANELA_ENVIO
        )
        return total <= MAXIMO_ENVIOS

    async def _enviar_confirmacao(self, usuario: Usuario) -> None:
        if not await self._pode_enviar(usuario.email):
            return
        token = await self._emitir_token(
            usuario.id, FinalidadeDoToken.CONFIRMAR_EMAIL, VALIDADE_CONFIRMACAO
        )
        await self.email.enviar(
            usuario.email,
            "Confirme seu e-mail no Neo",
            "Confirme sua conta pelo link abaixo. Ele vale por 24 horas.\n"
            "Se você não criou a conta, ignore esta mensagem.\n\n"
            f"{self.url_do_painel}/auth/confirmar-email#token={token}",
        )
