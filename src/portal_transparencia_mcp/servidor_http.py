"""Modo HTTP: monta o app streamable-http e protege o endpoint MCP com token e/ou caminho secreto."""

from __future__ import annotations

import hmac
import ipaddress
import logging
import re
import traceback
import os
import sys
from dataclasses import dataclass
from typing import Any

ENV_TOKEN = "MCP_TOKEN"
ENV_SEGREDO = "MCP_SEGREDO_URL"
ENV_SEM_AUTENTICACAO = "MCP_PERMITIR_SEM_AUTENTICACAO"
TAMANHO_MINIMO = 16
TAMANHO_RECOMENDADO = 32
MAX_SESSOES_HTTP = 1000
TIMEOUT_SESSAO_HTTP = 30 * 60.0
MAX_CORPO_HTTP = 4 * 1024 * 1024


class ConfiguracaoInvalida(Exception):
    pass


@dataclass(frozen=True)
class Protecao:
    token: str | None = None
    segredo: str | None = None

    @property
    def ativa(self) -> bool:
        return bool(self.token or self.segredo)

    def avisos_de_forca(self) -> list[str]:
        """Avisa valores aceitos, mas mais curtos que o recomendado para uso público."""
        avisos = []
        for nome, valor in ((ENV_TOKEN, self.token), (ENV_SEGREDO, self.segredo)):
            if valor is not None and len(valor) < TAMANHO_RECOMENDADO:
                avisos.append(
                    f"{nome} tem menos de {TAMANHO_RECOMENDADO} caracteres; "
                    "para uso público, gere um valor aleatório mais longo."
                )
        return avisos

    @classmethod
    def do_ambiente(cls) -> "Protecao":
        token = (os.environ.get(ENV_TOKEN) or "").strip() or None
        segredo = (os.environ.get(ENV_SEGREDO) or "").strip().strip("/") or None
        for nome, valor in ((ENV_TOKEN, token), (ENV_SEGREDO, segredo)):
            if valor is not None and len(valor) < TAMANHO_MINIMO:
                raise ConfiguracaoInvalida(
                    f"{nome} precisa ter pelo menos {TAMANHO_MINIMO} caracteres. "
                    "Gere um valor com: python -c \"import secrets; print(secrets.token_urlsafe(32))\""
                )
        if segredo is not None and not all(c.isalnum() or c in "-_" for c in segredo):
            raise ConfiguracaoInvalida(f"{ENV_SEGREDO} só pode ter letras, números, '-' e '_'.")
        return cls(token=token, segredo=segredo)


_PADROES_SEGREDO_LOG = (
    re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s\"']+"),
    re.compile(r"(?i)(chave-api-dados\s*[:=]\s*)[^\s\"']+"),
    re.compile(r"(?i)(mcp-session-id\s*[:=]\s*)[^\s\"']+"),
    re.compile(r"(/chave/)[A-Za-z0-9_-]+"),
    re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"),
)


def _mascarar_log(texto: str) -> str:
    for padrao in _PADROES_SEGREDO_LOG:
        if padrao.groups:
            texto = padrao.sub(r"\1***", texto)
        else:
            texto = padrao.sub("***", texto)
    return texto


class FiltroSegredosLog(logging.Filter):
    """Mascara credenciais e identificadores de sessão antes de o log ser emitido."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = _mascarar_log(record.getMessage())
        record.args = ()
        if record.exc_info:
            record.exc_text = _mascarar_log(
                "".join(traceback.format_exception(*record.exc_info)).rstrip())
            record.exc_info = None
        elif record.exc_text:
            record.exc_text = _mascarar_log(record.exc_text)
        if record.stack_info:
            record.stack_info = _mascarar_log(record.stack_info)
        return True


def instalar_filtro_segredos_log() -> None:
    """Instala a máscara nos loggers do SDK e do servidor HTTP já conhecidos."""
    filtro = FiltroSegredosLog()
    nomes = [nome for nome in logging.Logger.manager.loggerDict
             if nome == "mcp" or nome.startswith("mcp.") or nome.startswith("uvicorn")]
    for nome in nomes:
        logger = logging.getLogger(nome)
        if not any(isinstance(item, FiltroSegredosLog) for item in logger.filters):
            logger.addFilter(filtro)

def host_local(host: str) -> bool:
    if host in ("localhost", ""):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def caminho_mcp(base: str, protecao: Protecao) -> str:
    base = "/" + base.strip("/")
    return f"{base.rstrip('/')}/{protecao.segredo}" if protecao.segredo else base


class ExigirToken:
    """Middleware ASGI: exige 'Authorization: Bearer <token>' no endpoint MCP."""

    def __init__(self, app: Any, token: str, caminho: str):
        self.app = app
        self._token = token.encode()
        self._caminho = caminho.rstrip("/")

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("path", "").rstrip("/") != self._caminho:
            await self.app(scope, receive, send)
            return
        recebido = b""
        for nome, valor in scope.get("headers", []):
            if nome.lower() == b"authorization":
                recebido = valor
                break
        esquema, _, credencial = recebido.partition(b" ")
        if esquema.lower() == b"bearer" and hmac.compare_digest(credencial.strip(), self._token):
            await self.app(scope, receive, send)
            return
        corpo = b'{"erro":"nao autorizado: envie Authorization: Bearer <MCP_TOKEN>"}'
        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [(b"content-type", b"application/json"),
                        (b"www-authenticate", b'Bearer realm="mcp-portal-transparencia"'),
                        (b"cache-control", b"no-store"),
                        (b"x-content-type-options", b"nosniff"),
                        (b"content-length", str(len(corpo)).encode())],
        })
        await send({"type": "http.response.body", "body": corpo})


def criar_app(mcp: Any, *, host: str, caminho_base: str = "/mcp", protecao: Protecao | None = None,
              transport_security: Any = None, com_sessao: bool = False) -> tuple[Any, str]:
    """Devolve (app ASGI, caminho efetivo do endpoint MCP).

    Com ``com_sessao`` o servidor mantém sessões (cabeçalho mcp-session-id) e responde por SSE, o que a
    chave por usuário precisa para ligar a chave a quem a informou e para abrir a página da chave.
    """
    protecao = protecao or Protecao()
    caminho = caminho_mcp(caminho_base, protecao)
    app = mcp.streamable_http_app(streamable_http_path=caminho, stateless_http=not com_sessao,
                                  json_response=not com_sessao, transport_security=transport_security,
                                  host=host, max_sessions=MAX_SESSOES_HTTP,
                                  session_idle_timeout=TIMEOUT_SESSAO_HTTP,
                                  max_request_body_size=MAX_CORPO_HTTP)
    if protecao.token:
        # O lifespan do Starlette continua funcionando: o middleware repassa tudo que não é o endpoint.
        app = ExigirToken(app, protecao.token, caminho)
    return app, caminho


def aviso_hosts_permitidos(host: str, hosts: list[str]) -> str | None:
    """Avisa quando um servidor fora da máquina local fica sem validação de Host/Origin."""
    if hosts or host_local(host):
        return None
    return ("Aviso: MCP_ALLOWED_HOSTS não foi definido; fora da máquina local, o servidor não valida "
            "os cabeçalhos Host e Origin. Defina o domínio público ou faça essa validação no proxy.")


def verificar_exposicao(host: str, protecao: Protecao) -> None:
    """Recusa servir sem proteção fora da máquina local, a menos que isso seja pedido explicitamente."""
    if protecao.ativa or host_local(host):
        return
    if os.environ.get(ENV_SEM_AUTENTICACAO, "").strip().lower() in ("1", "true", "sim", "yes"):
        print(f"Aviso: servindo em {host} sem {ENV_TOKEN} nem {ENV_SEGREDO}. Quem souber a URL usa a sua chave.",
              file=sys.stderr)
        return
    raise ConfiguracaoInvalida(
        f"O servidor vai escutar em {host} sem proteção: qualquer pessoa que achar a URL usaria a sua chave "
        f"da API. Defina {ENV_TOKEN} (para clientes que mandam cabeçalho Authorization) e/ou {ENV_SEGREDO} "
        f"(caminho secreto, para o conector personalizado do Claude). Para servir assim mesmo, defina "
        f"{ENV_SEM_AUTENTICACAO}=1."
    )
