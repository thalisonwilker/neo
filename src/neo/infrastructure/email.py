"""Envio de e-mail por SMTP, com saida no console para desenvolvimento."""

from __future__ import annotations

import asyncio
import logging
import smtplib
import ssl
from email.message import EmailMessage

from neo.domain.identidade import Email
from neo.infrastructure.api_settings import ApiSettings

logger = logging.getLogger("neo.email")


class EnviadorDeEmailSMTP:
    """Envia em segundo plano: o pedido nao espera o SMTP nem revela se a conta existe."""

    def __init__(self, cfg: ApiSettings) -> None:
        self._cfg = cfg
        self._pendentes: set[asyncio.Task[None]] = set()

    async def enviar(self, destinatario: Email, assunto: str, corpo: str) -> None:
        if not self._cfg.neo_smtp_host:
            if self._cfg.neo_email_console:
                print(f"--- e-mail para {destinatario.valor}: {assunto}\n{corpo}\n---", flush=True)
            else:
                logger.error("evento=EmailNaoEnviado motivo=smtp_nao_configurado")
            return
        tarefa = asyncio.create_task(self._enviar(destinatario, assunto, corpo))
        self._pendentes.add(tarefa)
        tarefa.add_done_callback(self._pendentes.discard)

    async def _enviar(self, destinatario: Email, assunto: str, corpo: str) -> None:
        try:
            await asyncio.to_thread(self._enviar_sincrono, destinatario, assunto, corpo)
        except (OSError, smtplib.SMTPException) as exc:
            logger.error(
                "evento=EmailNaoEnviado email=%s erro=%s",
                destinatario.mascarado(),
                type(exc).__name__,
            )

    def _enviar_sincrono(self, destinatario: Email, assunto: str, corpo: str) -> None:
        mensagem = EmailMessage()
        mensagem["From"] = self._cfg.neo_smtp_remetente
        mensagem["To"] = destinatario.valor
        mensagem["Subject"] = assunto
        mensagem.set_content(corpo)
        with smtplib.SMTP(self._cfg.neo_smtp_host, self._cfg.neo_smtp_port, timeout=15) as smtp:
            if self._cfg.neo_smtp_starttls:
                smtp.starttls(context=ssl.create_default_context())
            if self._cfg.neo_smtp_usuario:
                smtp.login(self._cfg.neo_smtp_usuario, self._cfg.neo_smtp_senha.get_secret_value())
            smtp.send_message(mensagem)
