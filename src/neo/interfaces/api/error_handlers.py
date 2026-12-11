"""Mapeamento padronizado de erros de dominio e validacao para respostas JSON."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from neo.domain.epicos import (
    DadosEpicoInvalidosError,
    EpicoNaoEncontradoError,
)
from neo.domain.identidade import (
    CredenciaisInvalidasError,
    DadosInvalidosError,
    EmailNaoConfirmadoError,
    LinkInvalidoError,
    MuitasTentativasError,
    PrimeiroAcessoJaConcluidoError,
    PrimeiroAcessoPendenteError,
    TokenInvalidoError,
)
from neo.domain.orcamentos import DadosLancamentoInvalidosError, LancamentoNaoEncontradoError
from neo.domain.projetos import (
    ChaveIdempotenciaConflitanteError,
    DadosProjetoInvalidosError,
    EspacoNaoEncontradoError,
    ProjetoNaoEncontradoError,
    SobrecargaDeCargaHorariaRestritivaError,
    TipoEspacoNaoSuportadoError,
)
from neo.domain.reunioes import (
    DadosReuniaoInvalidosError,
    ReuniaoNaoEncontradaError,
)
from neo.domain.tarefas import (
    ChaveIdempotenciaTarefaConflitanteError,
    DadosTarefaInvalidosError,
    ProjetoSemRecursoTarefasError,
    ProjetoStatusInvalidoParaTarefasError,
    TarefaNaoEncontradaError,
    TransferenciaMesmoProjetoError,
)


def _json_erro(
    status_code: int,
    erro: str,
    mensagem: str,
    *,
    campo: str | None = None,
) -> JSONResponse:
    conteudo: dict[str, str] = {"erro": erro, "mensagem": mensagem}
    if campo is not None:
        conteudo["campo"] = campo
    return JSONResponse(status_code=status_code, content=conteudo)


def registrar_error_handlers(app: FastAPI) -> None:
    """Registra handlers globais mantendo o contrato `{erro, mensagem}` em pt-BR."""

    @app.exception_handler(TokenInvalidoError)
    async def _tratar_token_invalido(_: Request, exc: TokenInvalidoError) -> JSONResponse:
        return _json_erro(401, exc.codigo, exc.mensagem)

    @app.exception_handler(CredenciaisInvalidasError)
    async def _tratar_credenciais(_: Request, exc: CredenciaisInvalidasError) -> JSONResponse:
        return _json_erro(401, exc.codigo, exc.mensagem)

    @app.exception_handler(EmailNaoConfirmadoError)
    async def _tratar_email_nao_confirmado(
        _: Request, exc: EmailNaoConfirmadoError
    ) -> JSONResponse:
        return _json_erro(403, exc.codigo, exc.mensagem)

    @app.exception_handler(MuitasTentativasError)
    async def _tratar_muitas_tentativas(_: Request, exc: MuitasTentativasError) -> JSONResponse:
        return _json_erro(429, exc.codigo, exc.mensagem)

    @app.exception_handler(LinkInvalidoError)
    async def _tratar_link_invalido(_: Request, exc: LinkInvalidoError) -> JSONResponse:
        return _json_erro(400, exc.codigo, exc.mensagem)

    @app.exception_handler(PrimeiroAcessoJaConcluidoError)
    async def _tratar_primeiro_acesso_concluido(
        _: Request, exc: PrimeiroAcessoJaConcluidoError
    ) -> JSONResponse:
        return _json_erro(409, exc.codigo, exc.mensagem)

    @app.exception_handler(PrimeiroAcessoPendenteError)
    async def _tratar_primeiro_acesso_pendente(
        _: Request, exc: PrimeiroAcessoPendenteError
    ) -> JSONResponse:
        return _json_erro(409, exc.codigo, exc.mensagem)

    @app.exception_handler(DadosInvalidosError)
    async def _tratar_dados_invalidos(_: Request, exc: DadosInvalidosError) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem, campo=exc.campo)

    @app.exception_handler(EspacoNaoEncontradoError)
    async def _tratar_espaco_nao_encontrado(
        _: Request, exc: EspacoNaoEncontradoError
    ) -> JSONResponse:
        return _json_erro(404, exc.codigo, exc.mensagem)

    @app.exception_handler(ProjetoNaoEncontradoError)
    async def _tratar_projeto_nao_encontrado(
        _: Request, exc: ProjetoNaoEncontradoError
    ) -> JSONResponse:
        return _json_erro(404, exc.codigo, exc.mensagem)

    @app.exception_handler(TipoEspacoNaoSuportadoError)
    async def _tratar_tipo_espaco_nao_suportado(
        _: Request, exc: TipoEspacoNaoSuportadoError
    ) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem)

    @app.exception_handler(DadosProjetoInvalidosError)
    async def _tratar_dados_projeto_invalidos(
        _: Request, exc: DadosProjetoInvalidosError
    ) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem, campo=exc.campo)

    @app.exception_handler(ChaveIdempotenciaConflitanteError)
    async def _tratar_idempotencia_conflitante(
        _: Request, exc: ChaveIdempotenciaConflitanteError
    ) -> JSONResponse:
        return _json_erro(409, exc.codigo, exc.mensagem)

    @app.exception_handler(SobrecargaDeCargaHorariaRestritivaError)
    async def _tratar_sobrecarga_carga_horaria(
        _: Request, exc: SobrecargaDeCargaHorariaRestritivaError
    ) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem, campo=exc.campo)

    @app.exception_handler(DadosTarefaInvalidosError)
    async def _tratar_dados_tarefa_invalidos(
        _: Request, exc: DadosTarefaInvalidosError
    ) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem, campo=exc.campo)

    @app.exception_handler(TarefaNaoEncontradaError)
    async def _tratar_tarefa_nao_encontrada(
        _: Request, exc: TarefaNaoEncontradaError
    ) -> JSONResponse:
        return _json_erro(404, exc.codigo, exc.mensagem)

    @app.exception_handler(ProjetoSemRecursoTarefasError)
    async def _tratar_projeto_sem_recurso_tarefas(
        _: Request, exc: ProjetoSemRecursoTarefasError
    ) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem, campo=exc.campo)

    @app.exception_handler(ProjetoStatusInvalidoParaTarefasError)
    async def _tratar_projeto_status_invalido_tarefas(
        _: Request, exc: ProjetoStatusInvalidoParaTarefasError
    ) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem, campo=exc.campo)

    @app.exception_handler(TransferenciaMesmoProjetoError)
    async def _tratar_transferencia_mesmo_projeto(
        _: Request, exc: TransferenciaMesmoProjetoError
    ) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem, campo=exc.campo)

    @app.exception_handler(ChaveIdempotenciaTarefaConflitanteError)
    async def _tratar_idempotencia_tarefa_conflitante(
        _: Request, exc: ChaveIdempotenciaTarefaConflitanteError
    ) -> JSONResponse:
        return _json_erro(409, exc.codigo, exc.mensagem)

    @app.exception_handler(DadosEpicoInvalidosError)
    async def _tratar_dados_epico_invalidos(
        _: Request, exc: DadosEpicoInvalidosError
    ) -> JSONResponse:
        return _json_erro(422, "dados_invalidos", str(exc), campo=exc.campo)

    @app.exception_handler(EpicoNaoEncontradoError)
    async def _tratar_epico_nao_encontrado(
        _: Request, exc: EpicoNaoEncontradoError
    ) -> JSONResponse:
        return _json_erro(404, "epico_nao_encontrado", str(exc))

    @app.exception_handler(DadosReuniaoInvalidosError)
    async def _tratar_dados_reuniao_invalidos(
        _: Request, exc: DadosReuniaoInvalidosError
    ) -> JSONResponse:
        return _json_erro(422, "dados_invalidos", str(exc), campo=exc.campo)

    @app.exception_handler(ReuniaoNaoEncontradaError)
    async def _tratar_reuniao_nao_encontrada(
        _: Request, exc: ReuniaoNaoEncontradaError
    ) -> JSONResponse:
        return _json_erro(404, "reuniao_nao_encontrada", str(exc))

    @app.exception_handler(DadosLancamentoInvalidosError)
    async def _tratar_dados_lancamento_invalidos(
        _: Request, exc: DadosLancamentoInvalidosError
    ) -> JSONResponse:
        return _json_erro(422, exc.codigo, exc.mensagem, campo=exc.campo)

    @app.exception_handler(LancamentoNaoEncontradoError)
    async def _tratar_lancamento_nao_encontrado(
        _: Request, exc: LancamentoNaoEncontradoError
    ) -> JSONResponse:
        return _json_erro(404, exc.codigo, exc.mensagem)

    @app.exception_handler(RequestValidationError)
    async def _tratar_validacao_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        campo: str | None = None
        erros = exc.errors()
        if erros:
            loc = [str(parte) for parte in erros[0].get("loc", ()) if parte != "body"]
            if loc:
                campo = ".".join(loc)
        return _json_erro(
            422,
            "dados_invalidos",
            "Verifique os dados informados e tente novamente.",
            campo=campo,
        )
