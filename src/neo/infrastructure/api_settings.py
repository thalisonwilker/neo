"""Configuracoes da API FastAPI e integracoes de infraestrutura."""

from __future__ import annotations

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class ApiSettings(BaseSettings):
    """Configuracoes tipadas carregadas de variaveis de ambiente e `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    neo_database_url: str = Field(
        default="postgresql+asyncpg://neo:neo@localhost:5432/neo",
        alias="NEO_DATABASE_URL",
    )
    neo_painel_url: str = Field(default="http://localhost:3100", alias="NEO_PAINEL_URL")
    neo_cookie_secure: bool = Field(default=True, alias="NEO_COOKIE_SECURE")
    neo_smtp_host: str = Field(default="", alias="NEO_SMTP_HOST")
    neo_smtp_port: int = Field(default=587, alias="NEO_SMTP_PORT")
    neo_smtp_usuario: str = Field(default="", alias="NEO_SMTP_USUARIO")
    neo_smtp_senha: SecretStr = Field(default=SecretStr(""), alias="NEO_SMTP_SENHA")
    neo_smtp_remetente: str = Field(default="neo@localhost", alias="NEO_SMTP_REMETENTE")
    neo_smtp_starttls: bool = Field(default=True, alias="NEO_SMTP_STARTTLS")
    # So para desenvolvimento: imprime o e-mail (com o link) no console em vez de enviar.
    neo_email_console: bool = Field(default=False, alias="NEO_EMAIL_CONSOLE")

    @property
    def painel_url(self) -> str:
        """Origem publica do painel, sem barra no final."""
        return self.neo_painel_url.rstrip("/")


def obter_api_settings() -> ApiSettings:
    """Carrega uma instancia de configuracoes da API a partir do ambiente atual."""
    return ApiSettings()
