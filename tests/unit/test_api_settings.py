"""Testes unitarios para ApiSettings (0052)."""

from __future__ import annotations

from pathlib import Path

import pytest

from neo.infrastructure.api_settings import ApiSettings

_VARIAVEIS = (
    "NEO_DATABASE_URL",
    "NEO_PAINEL_URL",
    "NEO_COOKIE_SECURE",
    "NEO_SMTP_HOST",
    "NEO_EMAIL_CONSOLE",
)


def test_0052_defaults_seguros(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Cookie Secure ligado e nenhum link impresso sem pedir."""
    monkeypatch.chdir(tmp_path)
    for var in _VARIAVEIS:
        monkeypatch.delenv(var, raising=False)

    settings = ApiSettings()

    assert settings.neo_database_url == "postgresql+asyncpg://neo:neo@localhost:5432/neo"
    assert settings.painel_url == "http://localhost:3100"
    assert settings.neo_cookie_secure is True
    assert settings.neo_email_console is False
    assert settings.neo_smtp_host == ""


def test_0052_override_por_ambiente(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NEO_PAINEL_URL", "https://neo.exemplo.dev/")
    monkeypatch.setenv("NEO_COOKIE_SECURE", "false")
    monkeypatch.setenv("NEO_SMTP_SENHA", "segredo")

    settings = ApiSettings()

    assert settings.painel_url == "https://neo.exemplo.dev"
    assert settings.neo_cookie_secure is False
    assert "segredo" not in repr(settings)
