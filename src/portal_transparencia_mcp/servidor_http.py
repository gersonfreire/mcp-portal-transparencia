"""Modo HTTP: monta o app streamable-http e protege o endpoint MCP com token e/ou caminho secreto."""

from __future__ import annotations

import hmac
import ipaddress
import os
import sys
from dataclasses import dataclass
from typing import Any

ENV_TOKEN = "MCP_TOKEN"
ENV_SEGREDO = "MCP_SEGREDO_URL"
ENV_SEM_AUTENTICACAO = "MCP_PERMITIR_SEM_AUTENTICACAO"
TAMANHO_MINIMO = 16


class ConfiguracaoInvalida(Exception):
    pass


@dataclass(frozen=True)
class Protecao:
    token: str | None = None
    segredo: str | None = None

    @property
    def ativa(self) -> bool:
        return bool(self.token or self.segredo)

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
                                  host=host)
    if protecao.token:
        # O lifespan do Starlette continua funcionando: o middleware repassa tudo que não é o endpoint.
        app = ExigirToken(app, protecao.token, caminho)
    return app, caminho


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
