"""OAuth 2.1 no modo HTTP: este servidor é o *resource server*, não o emissor.

Quem opera um serviço hospedado pode ligar um provedor de identidade externo
(Keycloak, Auth0, Entra ID, Google etc.) e exigir um access token JWT válido
no cabeçalho ``Authorization: Bearer`` do endpoint MCP. O servidor só valida
o token: assinatura contra o JWKS do emissor, ``iss``, ``aud``, validade e
escopos exigidos. Ele não emite tokens, não tem contas, não cobra nada e não
guarda o token.

Sem as variáveis abaixo, nada muda: o modo local (stdio) continua gratuito e
completo, e o modo HTTP continua aceitando o token compartilhado
(``MCP_TOKEN``) e/ou o caminho secreto (``MCP_SEGREDO_URL``) de sempre. Com
OAuth ligado, o token compartilhado, se também estiver definido, continua
valendo — ligar o OAuth não quebra quem já usa o servidor.

Configuração (tudo ou nada):

- ``MCP_OAUTH_ISSUER``: emissor, ex. ``https://login.exemplo.com/realms/mcp``.
- ``MCP_OAUTH_AUDIENCE``: audiência esperada no token (``aud``). Se omitida,
  vale ``MCP_OAUTH_RESOURCE_URL``.
- ``MCP_OAUTH_RESOURCE_URL``: URL pública deste recurso, ex.
  ``https://mcp.exemplo.com.br/mcp``; é o que o documento de metadados
  (RFC 9728) anuncia aos clientes MCP.
- ``MCP_OAUTH_JWKS_URL``: opcional; sem ela, o endereço das chaves é
  descoberto no documento ``.well-known`` do emissor.
- ``MCP_OAUTH_ESCOPOS``: escopos exigidos, separados por espaço ou vírgula
  (ex. ``portal:ler``). Sem escopos, qualquer token válido do emissor serve.
- ``MCP_OAUTH_ALGORITMOS``: algoritmos de assinatura aceitos, separados por
  vírgula. Padrão ``RS256,ES256``; só algoritmos assimétricos são aceitos.

Limites honestos: não há cobrança, planos, cotas por pessoa nem revogação
individual neste código — revogar é papel do provedor (token curto) e cobrar
exigiria um serviço hospedado com regras próprias, fora deste repositório.
Nenhuma ferramenta fica atrás de pagamento: quem entra, por qualquer um dos
mecanismos, usa o mesmo conjunto completo.
"""

from __future__ import annotations

import asyncio
import json
import os
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urlparse

ENV_ISSUER = "MCP_OAUTH_ISSUER"
ENV_AUDIENCE = "MCP_OAUTH_AUDIENCE"
ENV_RESOURCE_URL = "MCP_OAUTH_RESOURCE_URL"
ENV_JWKS_URL = "MCP_OAUTH_JWKS_URL"
ENV_ESCOPOS = "MCP_OAUTH_ESCOPOS"
ENV_ALGORITMOS = "MCP_OAUTH_ALGORITMOS"

# Só assinatura assimétrica: a chave pública vem do JWKS do emissor. HS*
# exigiria um segredo compartilhado com o provedor e "none" não assina nada.
ALGORITMOS_PERMITIDOS = frozenset(
    {"RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512", "EdDSA"}
)
ALGORITMOS_PADRAO = ("RS256", "ES256")
TOLERANCIA_SEGUNDOS = 30
TIMEOUT_DESCOBERTA = 5.0


class ConfiguracaoOAuthInvalida(Exception):
    pass


class ErroOAuth(Exception):
    """Recusa de um token, já traduzida para a resposta HTTP (RFC 6750)."""

    def __init__(self, status: int, codigo: str, descricao: str,
                 escopos_faltantes: tuple[str, ...] = ()):
        super().__init__(descricao)
        self.status = status
        self.codigo = codigo
        self.descricao = descricao
        self.escopos_faltantes = escopos_faltantes


def _url_valida(nome: str, valor: str) -> str:
    partes = urlparse(valor)
    local = partes.scheme == "http" and partes.hostname in ("127.0.0.1", "localhost", "::1")
    if (partes.scheme != "https" or not partes.netloc) and not local:
        raise ConfiguracaoOAuthInvalida(
            f"{nome} precisa ser uma URL HTTPS (http só em 127.0.0.1/localhost, para testes): {valor!r}")
    if partes.username or partes.password or partes.query or partes.fragment:
        raise ConfiguracaoOAuthInvalida(
            f"{nome} não pode ter credenciais embutidas, consulta nem fragmento.")
    return valor.rstrip("/")


@dataclass(frozen=True)
class ConfigOAuth:
    issuer: str
    audience: str
    resource_url: str | None = None
    jwks_url: str | None = None
    escopos: tuple[str, ...] = ()
    algoritmos: tuple[str, ...] = ALGORITMOS_PADRAO

    @property
    def recurso(self) -> str:
        """Identificador do recurso anunciado nos metadados (RFC 9728)."""
        return self.resource_url or self.audience

    @property
    def url_metadados(self) -> str | None:
        """URL do documento de metadados, quando o recurso é uma URL."""
        partes = urlparse(self.recurso)
        if partes.scheme not in ("http", "https") or not partes.netloc:
            return None
        caminho = partes.path.rstrip("/")
        return f"{partes.scheme}://{partes.netloc}/.well-known/oauth-protected-resource{caminho}"

    def metadados(self) -> dict[str, Any]:
        """Documento RFC 9728 que o cliente MCP lê para achar o emissor."""
        documento: dict[str, Any] = {
            "resource": self.recurso,
            "authorization_servers": [self.issuer],
            "bearer_methods_supported": ["header"],
        }
        if self.escopos:
            documento["scopes_supported"] = list(self.escopos)
        return documento

    @classmethod
    def do_ambiente(cls) -> "ConfigOAuth | None":
        """None quando o OAuth não foi pedido; erro quando foi pedido pela metade."""
        valores = {
            nome: (os.environ.get(nome) or "").strip()
            for nome in (ENV_ISSUER, ENV_AUDIENCE, ENV_RESOURCE_URL, ENV_JWKS_URL,
                         ENV_ESCOPOS, ENV_ALGORITMOS)
        }
        if not any(valores.values()):
            return None
        if not valores[ENV_ISSUER]:
            raise ConfiguracaoOAuthInvalida(
                f"OAuth pedido pela metade: defina {ENV_ISSUER} (o emissor do provedor) "
                f"ou remova as variáveis MCP_OAUTH_*.")
        issuer = _url_valida(ENV_ISSUER, valores[ENV_ISSUER])
        resource_url = (_url_valida(ENV_RESOURCE_URL, valores[ENV_RESOURCE_URL])
                        if valores[ENV_RESOURCE_URL] else None)
        audience = valores[ENV_AUDIENCE] or resource_url or ""
        if not audience or any(c.isspace() for c in audience):
            raise ConfiguracaoOAuthInvalida(
                f"Defina {ENV_AUDIENCE} (a audiência esperada no token) ou "
                f"{ENV_RESOURCE_URL} (a URL pública do endpoint, usada também como audiência).")
        jwks_url = (_url_valida(ENV_JWKS_URL, valores[ENV_JWKS_URL])
                    if valores[ENV_JWKS_URL] else None)
        escopos = tuple(dict.fromkeys(
            valores[ENV_ESCOPOS].replace(",", " ").split()))
        algoritmos = ALGORITMOS_PADRAO
        if valores[ENV_ALGORITMOS]:
            algoritmos = tuple(dict.fromkeys(
                a.strip() for a in valores[ENV_ALGORITMOS].split(",") if a.strip()))
            recusados = [a for a in algoritmos if a not in ALGORITMOS_PERMITIDOS]
            if recusados or not algoritmos:
                raise ConfiguracaoOAuthInvalida(
                    f"{ENV_ALGORITMOS} só aceita algoritmos assimétricos "
                    f"({', '.join(sorted(ALGORITMOS_PERMITIDOS))}); recusado: "
                    f"{', '.join(recusados) or '(vazio)'}.")
        return cls(issuer=issuer, audience=audience, resource_url=resource_url,
                   jwks_url=jwks_url, escopos=escopos, algoritmos=algoritmos)


def _descobrir_jwks(issuer: str) -> str:
    """Lê o documento de descoberta do emissor e devolve o ``jwks_uri``.

    Tenta OpenID Connect e depois OAuth 2.0 (RFC 8414). O ``issuer`` do
    documento precisa ser o configurado: sem isso, um documento trocado
    apontaria as chaves para outro emissor.
    """
    ultimo_erro: Exception | None = None
    for sufixo in ("/.well-known/openid-configuration",
                   "/.well-known/oauth-authorization-server"):
        try:
            pedido = urllib.request.Request(
                issuer + sufixo, headers={"Accept": "application/json"})
            with urllib.request.urlopen(pedido, timeout=TIMEOUT_DESCOBERTA) as resposta:
                documento = json.loads(resposta.read(64 * 1024).decode("utf-8"))
        except Exception as exc:  # rede, HTTP, JSON: tenta o próximo formato
            ultimo_erro = exc
            continue
        if str(documento.get("issuer", "")).rstrip("/") != issuer:
            raise ErroOAuth(401, "invalid_token",
                            "o documento de descoberta não é do emissor configurado")
        jwks_uri = documento.get("jwks_uri")
        if isinstance(jwks_uri, str) and jwks_uri:
            return _url_valida(ENV_JWKS_URL, jwks_uri)
        ultimo_erro = ValueError("documento de descoberta sem jwks_uri")
    raise ErroOAuth(401, "invalid_token",
                    f"não foi possível descobrir as chaves do emissor ({ultimo_erro})")


@dataclass
class VerificadorOAuth:
    """Valida access tokens JWT contra o JWKS do emissor configurado.

    ``buscar_chave`` existe para os testes injetarem a chave pública sem rede;
    em produção, a chave vem do JWKS (com cache) do provedor.
    """

    config: ConfigOAuth
    buscar_chave: Callable[[str], Any] | None = None
    _cliente_jwks: Any = field(default=None, repr=False)

    def _chave_do_token(self, token: str) -> Any:
        if self.buscar_chave is not None:
            return self.buscar_chave(token)
        if self._cliente_jwks is None:
            import jwt

            jwks_url = self.config.jwks_url or _descobrir_jwks(self.config.issuer)
            self._cliente_jwks = jwt.PyJWKClient(
                jwks_url, cache_keys=True, lifespan=3600, timeout=TIMEOUT_DESCOBERTA)
        return self._cliente_jwks.get_signing_key_from_jwt(token).key

    def _validar(self, token: str) -> dict[str, Any]:
        import jwt

        try:
            cabecalho = jwt.get_unverified_header(token)
        except jwt.InvalidTokenError:
            raise ErroOAuth(401, "invalid_token", "o token não é um JWT válido") from None
        if cabecalho.get("alg") not in self.config.algoritmos:
            raise ErroOAuth(401, "invalid_token",
                            "algoritmo de assinatura não aceito neste servidor")
        try:
            chave = self._chave_do_token(token)
        except ErroOAuth:
            raise
        except Exception:
            raise ErroOAuth(401, "invalid_token",
                            "não foi possível obter a chave do emissor para conferir o token") from None
        try:
            claims = jwt.decode(
                token, chave, algorithms=list(self.config.algoritmos),
                audience=self.config.audience, issuer=self.config.issuer,
                leeway=TOLERANCIA_SEGUNDOS,
                options={"require": ["exp", "iss", "aud"]})
        except jwt.ExpiredSignatureError:
            raise ErroOAuth(401, "invalid_token", "o token expirou") from None
        except jwt.InvalidTokenError:
            raise ErroOAuth(401, "invalid_token",
                            "o token não passou na conferência de assinatura, emissor, "
                            "audiência ou validade") from None
        if not (claims.get("sub") or claims.get("client_id") or claims.get("azp")):
            raise ErroOAuth(401, "invalid_token", "o token não identifica quem o apresenta")
        if self.config.escopos:
            presentes = set()
            bruto = claims.get("scope") or claims.get("scp") or ""
            if isinstance(bruto, str):
                presentes = set(bruto.split())
            elif isinstance(bruto, (list, tuple)):
                presentes = {str(item) for item in bruto}
            faltantes = tuple(e for e in self.config.escopos if e not in presentes)
            if faltantes:
                raise ErroOAuth(403, "insufficient_scope",
                                "o token não tem os escopos exigidos neste servidor",
                                escopos_faltantes=faltantes)
        return claims

    async def validar(self, token: str) -> dict[str, Any]:
        """Valida fora do laço de eventos: buscar o JWKS pode ir à rede."""
        return await asyncio.to_thread(self._validar, token)
