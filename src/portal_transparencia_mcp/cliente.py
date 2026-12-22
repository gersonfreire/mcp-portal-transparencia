"""Cliente assíncrono da API de Dados do Portal da Transparência."""

from __future__ import annotations

import asyncio
import contextvars
import hashlib
import json
from typing import Any
from urllib.parse import quote

try:  # o SDK mcp 2.x traz o httpx2; o httpx clássico também serve
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx  # type: ignore[no-redef]

from . import catalogo
from .config import COMO_OBTER_CHAVE, Config
from .ratelimit import LimitadorRequisicoes

USER_AGENT = "mcp-portal-transparencia/0.1"

# Chave informada pelo próprio usuário para a requisição em andamento (veja chave_usuario.py).
# Quando vazia, vale a chave da variável de ambiente.
chave_da_sessao: contextvars.ContextVar[str | None] = contextvars.ContextVar("chave_da_sessao", default=None)
MAX_LIMITADORES = 1000


class ErroPortal(Exception):
    """Erro com mensagem pronta para mostrar ao usuário."""


class ChaveRecusada(ErroPortal):
    """A API respondeu 401 ou 403 para a chave usada."""


class ChaveAusente(ErroPortal):
    def __init__(self) -> None:
        super().__init__(COMO_OBTER_CHAVE)


def _mensagem_api(resp: Any, chave: str = "") -> str:
    """Mensagem de erro da API, sem deixar a chave vazar se o corpo a ecoar."""
    try:
        corpo = resp.json()
    except Exception:
        mensagem = (resp.text or "").strip()
    else:
        mensagem = ""
        if isinstance(corpo, dict):
            for k in ("Erro na API", "mensagem", "message", "erro", "error", "detail"):
                if k in corpo and corpo[k]:
                    mensagem = str(corpo[k])
                    break
        if not mensagem:
            mensagem = json.dumps(corpo, ensure_ascii=False)
    if chave:
        mensagem = mensagem.replace(chave, "***")
    return mensagem[:500]


class PortalCliente:
    def __init__(
        self,
        config: Config,
        transporte: Any | None = None,
        limitador: LimitadorRequisicoes | None = None,
        dormir: Any = asyncio.sleep,
    ) -> None:
        self.config = config
        self.limitador = limitador or LimitadorRequisicoes(fator=config.fator_limite)
        self._transporte = transporte
        self._cliente: Any | None = None
        self._dormir = dormir
        # Cada chave de usuário tem o próprio limite na API, então cada uma tem o próprio limitador.
        self._limitadores: dict[str, LimitadorRequisicoes] = {}

    def _limitador(self, chave: str) -> LimitadorRequisicoes:
        if chave == self.config.chave:
            return self.limitador
        marca = hashlib.sha256(chave.encode()).hexdigest()
        limitador = self._limitadores.get(marca)
        if limitador is None:
            if len(self._limitadores) >= MAX_LIMITADORES:
                self._limitadores.pop(next(iter(self._limitadores)))
            limitador = LimitadorRequisicoes(fator=self.config.fator_limite, dormir=self.limitador._dormir)
            self._limitadores[marca] = limitador
        return limitador

    def _http(self) -> Any:
        if self._cliente is None:
            kwargs: dict[str, Any] = {
                "base_url": self.config.base_url,
                "timeout": self.config.timeout,
                "headers": {"Accept": "application/json", "User-Agent": USER_AGENT},
            }
            if self._transporte is not None:
                kwargs["transport"] = self._transporte
            self._cliente = httpx.AsyncClient(**kwargs)
        return self._cliente

    async def fechar(self) -> None:
        if self._cliente is not None:
            await self._cliente.aclose()
            self._cliente = None

    def preparar(self, caminho: str, parametros: dict[str, Any] | None) -> tuple[catalogo.Endpoint, str, dict[str, Any]]:
        """Valida caminho e parâmetros contra o catálogo e monta a URL final."""
        try:
            ep, valores_caminho = catalogo.resolver(caminho)
        except KeyError:
            raise ErroPortal(
                f"O caminho '{caminho}' não está no catálogo da API de Dados. "
                "Use a ferramenta listar_endpoints para ver os caminhos disponíveis."
            ) from None
        params = {k: v for k, v in (parametros or {}).items() if v is not None and v != ""}
        params.update({k: v for k, v in valores_caminho.items() if k not in params})
        validos = {p.nome for p in ep.parametros}
        desconhecidos = sorted(set(params) - validos)
        if desconhecidos:
            raise ErroPortal(
                f"Parâmetros não aceitos por {ep.caminho}: {', '.join(desconhecidos)}. "
                f"Aceitos: {', '.join(p.nome for p in ep.parametros) or 'nenhum'}."
            )
        if ep.paginado and "pagina" not in params:
            params["pagina"] = 1
        faltando = [p.nome for p in ep.parametros if p.obrigatorio and p.nome not in params]
        if faltando:
            raise ErroPortal(f"Faltam parâmetros obrigatórios para {ep.caminho}: {', '.join(faltando)}.")
        url = ep.caminho
        query: dict[str, Any] = {}
        for p in ep.parametros:
            if p.nome not in params:
                continue
            valor = params[p.nome]
            if p.tipo == "integer":
                try:
                    valor = int(str(valor).strip())
                except ValueError:
                    raise ErroPortal(f"O parâmetro {p.nome} precisa ser um número inteiro (recebido: {valor!r}).") from None
            if p.local == "path":
                url = url.replace("{" + p.nome + "}", quote(str(valor), safe=""))
            else:
                query[p.nome] = valor
        return ep, url, query

    async def get(self, caminho: str, parametros: dict[str, Any] | None = None) -> Any:
        """Faz uma chamada GET validada, respeitando os limites e tentando de novo em falhas passageiras."""
        ep, url, query = self.preparar(caminho, parametros)
        chave_usuario = chave_da_sessao.get()
        chave = chave_usuario or self.config.chave
        if not chave:
            raise ChaveAusente()
        headers = {"chave-api-dados": chave}
        limitador = self._limitador(chave)
        tentativas = 3
        for tentativa in range(1, tentativas + 1):
            await limitador.aguardar(ep.caminho)
            try:
                resp = await self._http().get(url, params=query, headers=headers)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                if tentativa == tentativas:
                    raise ErroPortal(f"Não consegui falar com a API do Portal ({type(exc).__name__}). Tente de novo em instantes.") from None
                await self._dormir(2 * tentativa)
                continue
            st = resp.status_code
            if st == 200:
                if not resp.content or not resp.content.strip():
                    return []
                try:
                    return resp.json()
                except ValueError:
                    raise ErroPortal("A API respondeu algo que não é JSON. Verifique os parâmetros.") from None
            if st == 204:
                return []
            if st in (401, 403):
                onde = ("a chave informada com configurar_chave" if chave_usuario
                        else "a variável PORTAL_TRANSPARENCIA_API_KEY")
                raise ChaveRecusada(
                    f"A API recusou a chave (HTTP {st}): {_mensagem_api(resp, chave)}. "
                    f"Confira se {onde} tem a chave recebida por e-mail, "
                    "sem espaços, e se ela não foi suspensa por excesso de requisições."
                )
            if st == 429:
                if tentativa == tentativas:
                    raise ErroPortal("A API pediu para reduzir o ritmo (HTTP 429). Espere um minuto e tente de novo.")
                try:
                    espera = float(resp.headers.get("Retry-After", "30"))
                except ValueError:
                    espera = 30.0
                await self._dormir(min(max(espera, 1.0), 60.0))
                continue
            if st >= 500:
                if tentativa == tentativas:
                    raise ErroPortal(f"A API do Portal está com erro (HTTP {st}): {_mensagem_api(resp, chave)}")
                await self._dormir(2 * tentativa)
                continue
            raise ErroPortal(f"A API recusou a consulta (HTTP {st}): {_mensagem_api(resp, chave)}")
        raise ErroPortal("Falha inesperada ao consultar a API.")  # pragma: no cover

    async def get_paginas(
        self, caminho: str, parametros: dict[str, Any] | None = None, paginas: int = 1
    ) -> dict[str, Any]:
        """Busca uma ou mais páginas seguidas e devolve itens com informação de paginação."""
        params = dict(parametros or {})
        ep, _, _ = self.preparar(caminho, params)
        if not ep.paginado:
            dados = await self.get(caminho, params)
            return {"endpoint": ep.caminho, "dados": dados}
        paginas = max(1, min(int(paginas or 1), self.config.max_paginas))
        inicio = int(params.get("pagina") or 1)
        itens: list[Any] = []
        lidas = 0
        ultima_cheia = False
        tamanho_primeira = None
        for n in range(inicio, inicio + paginas):
            params["pagina"] = n
            dados = await self.get(caminho, params)
            lidas += 1
            if not isinstance(dados, list):
                return {"endpoint": ep.caminho, "pagina": n, "dados": dados}
            if tamanho_primeira is None:
                tamanho_primeira = len(dados)
            itens.extend(dados)
            ultima_cheia = bool(dados) and len(dados) >= (tamanho_primeira or 1)
            if not dados or len(dados) < (tamanho_primeira or 0):
                ultima_cheia = False
                break
        proxima = inicio + lidas if ultima_cheia else None
        return {
            "endpoint": ep.caminho,
            "pagina_inicial": inicio,
            "paginas_lidas": lidas,
            "quantidade": len(itens),
            "proxima_pagina": proxima,
            "itens": itens,
        }
