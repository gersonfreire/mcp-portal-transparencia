"""Cliente assíncrono da API de Dados do Portal da Transparência."""

from __future__ import annotations

import asyncio
import contextvars
import datetime as dt
import hashlib
import json
from typing import Any
from urllib.parse import quote, urlencode
from zoneinfo import ZoneInfo

try:  # o SDK mcp 2.x traz o httpx2; o httpx clássico também serve
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx  # type: ignore[no-redef]

from . import cache as modulo_cache
from . import catalogo
from .config import COMO_OBTER_CHAVE, Config
from .ratelimit import LimitadorRequisicoes

USER_AGENT = "mcp-portal-transparencia/0.1"

# Chave informada pelo próprio usuário para a requisição em andamento (veja chave_usuario.py).
# Quando vazia, vale a chave da variável de ambiente.
chave_da_sessao: contextvars.ContextVar[str | None] = contextvars.ContextVar("chave_da_sessao", default=None)
MAX_LIMITADORES = 1000

# Trilha de auditoria da chamada de ferramenta em andamento: cada consulta feita à API
# (endpoint, parâmetros sem a chave, hora e resultado) é anotada aqui para virar o bloco
# "fonte" da resposta. Fora de uma chamada de ferramenta fica None e nada é anotado.
trilha_da_consulta: contextvars.ContextVar[list[dict[str, Any]] | None] = contextvars.ContextVar(
    "trilha_da_consulta", default=None
)
FUSO = ZoneInfo("America/Sao_Paulo")
DOCUMENTACAO = "https://portaldatransparencia.gov.br/api-de-dados"


def _anotar(entrada: dict[str, Any]) -> None:
    trilha = trilha_da_consulta.get()
    if trilha is not None:
        trilha.append(entrada)


def montar_fonte(trilha: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Monta o bloco "fonte" da resposta a partir das consultas anotadas.

    Páginas seguidas da mesma consulta viram uma entrada só, com a página inicial,
    quantas páginas foram lidas e o total de registros delas. Consultas mensais
    idênticas que só variam o mesAno também são agrupadas (falhas, nunca).
    """
    if not trilha:
        return None
    consultas: list[dict[str, Any]] = []
    for entrada in trilha:
        anterior = consultas[-1] if consultas else None
        mesma = (
            anterior is not None
            and anterior["consulta"] == entrada["consulta"]
            and anterior["resultado"] == entrada["resultado"] == "ok"
            and {k: v for k, v in anterior["parametros"].items() if k != "pagina"}
            == {k: v for k, v in entrada["parametros"].items() if k != "pagina"}
            and "pagina" in entrada["parametros"]
        )
        if mesma:
            anterior.setdefault("pagina_inicial", anterior["parametros"].pop("pagina", 1))
            anterior["paginas_lidas"] = anterior.get("paginas_lidas", 1) + 1
            if "registros" in entrada:
                anterior["registros"] = anterior.get("registros", 0) + entrada["registros"]
            em_cache = anterior.pop("paginas_em_cache", 1 if anterior.get("cache") else 0)
            em_cache += 1 if entrada.get("cache") else 0
            if em_cache:
                anterior["cache"] = True
                anterior["paginas_em_cache"] = em_cache
                anterior["consultado_em"] = min(anterior["consultado_em"], entrada["consultado_em"])
                anterior.pop("idade_segundos", None)
            continue
        consultas.append(dict(entrada, parametros=dict(entrada["parametros"])))
    consultas = _agrupar_consultas_mensais(consultas)
    fonte: dict[str, Any] = {
        "api": "API de Dados do Portal da Transparência (CGU)",
        "documentacao": DOCUMENTACAO,
        "consultas": consultas,
    }
    falhas = sum(1 for c in consultas if c["resultado"] == "erro")
    if falhas:
        fonte["falhas"] = falhas
    return fonte


def _agrupar_consultas_mensais(consultas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Agrupa consultas mensais idênticas que só variam o mesAno.

    Ferramentas de série mensal (calendário de um ano, por exemplo) fazem a
    mesma consulta dezenas de vezes; sem agrupar, o bloco fonte sozinho
    estoura o limite de tamanho da resposta. A entrada agrupada guarda os
    meses consultados, o total de registros e a URL com {mesAno} para
    repetir cada consulta. Falha nunca é agrupada: continua individual.
    """
    grupos: dict[tuple[Any, ...], dict[str, Any]] = {}
    saida: list[dict[str, Any]] = []
    for entrada in consultas:
        parametros = entrada.get("parametros") or {}
        if entrada.get("resultado") != "ok" or "mesAno" not in parametros:
            saida.append(entrada)
            continue
        resto = tuple(sorted((k, str(v)) for k, v in parametros.items()
                             if k not in ("mesAno", "pagina")))
        chave = (entrada["consulta"], resto)
        grupo = grupos.get(chave)
        if grupo is None:
            grupo = dict(entrada)
            grupo["parametros"] = {k: v for k, v in parametros.items()
                                   if k not in ("mesAno", "pagina")}
            grupo["meses_consultados"] = []
            grupo["consultas_agrupadas"] = 0
            grupo["registros"] = 0
            grupo["paginas_lidas"] = 0
            grupo.pop("pagina_inicial", None)
            grupo.pop("cache", None)
            grupo.pop("paginas_em_cache", None)
            grupo["_original"] = entrada
            grupos[chave] = grupo
            saida.append(grupo)
        grupo["meses_consultados"].append(parametros["mesAno"])
        grupo["consultas_agrupadas"] += 1
        grupo["registros"] += entrada.get("registros") or 0
        grupo["paginas_lidas"] += entrada.get("paginas_lidas") or 1
        grupo["consultado_em"] = min(grupo["consultado_em"], entrada["consultado_em"])
        if entrada.get("cache"):
            grupo["cache"] = True
            grupo["paginas_em_cache"] = (grupo.get("paginas_em_cache") or 0) + (
                entrada.get("paginas_em_cache") or 1)
    for grupo in grupos.values():
        grupo["meses_consultados"] = sorted(set(grupo["meses_consultados"]))
        if grupo["consultas_agrupadas"] == 1:
            # Uma consulta só não é grupo: devolve a entrada original.
            saida[saida.index(grupo)] = grupo.pop("_original")
            continue
        grupo.pop("_original")
        url = grupo.get("url") or ""
        grupo["url"] = url.replace(f"mesAno={grupo['meses_consultados'][0]}",
                                   "mesAno={mesAno}")
        grupo["agrupamento"] = (
            "Consultas mensais idênticas agrupadas nesta entrada; para "
            "repetir cada uma, substitua {mesAno} na URL por cada mês de "
            "meses_consultados.")
    return saida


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
        cache: modulo_cache.CacheRespostas | None = None,
    ) -> None:
        self.config = config
        self.cache = cache or modulo_cache.CacheRespostas()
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

    def limpar_cache_da_chave(self, chave: str) -> int:
        """Apaga as respostas guardadas obtidas com uma chave de API."""
        return self.cache.limpar_da_chave(chave)

    async def get(self, caminho: str, parametros: dict[str, Any] | None = None,
                  usar_cache: bool = True) -> Any:
        """Faz uma chamada GET validada, respeitando os limites e tentando de novo em falhas passageiras.

        Anota a consulta na trilha de auditoria (sem a chave, que vai só no cabeçalho),
        tenha ela dado certo ou errado, para a resposta poder citar a fonte. Resposta
        repetida dentro do tempo de guarda vem do cache em memória, sem gastar o limite
        da chave, e a trilha marca isso com o horário da consulta original.
        """
        ep, url, query = self.preparar(caminho, parametros)
        _, valores_caminho = catalogo.resolver(caminho)
        parametros_fonte = {**valores_caminho, **query}
        entrada: dict[str, Any] = {
            "consulta": ep.caminho,
            "parametros": parametros_fonte,
            "url": self.config.base_url + url + (f"?{urlencode(query)}" if query else ""),
            "consultado_em": dt.datetime.now(FUSO).isoformat(timespec="seconds"),
        }
        chave_api = chave_da_sessao.get() or self.config.chave
        ttl = modulo_cache.ttl_da_consulta(ep, parametros_fonte, self.config.cache_segundos)
        chave_cache = None
        marca = None
        if usar_cache and chave_api and ttl > 0:
            marca = self.cache.marca_da_chave(chave_api)
            chave_cache = self.cache.chave_da_consulta(marca, ep.caminho, url, parametros_fonte)
            achado = self.cache.buscar(chave_cache)
            if achado is not None:
                dados, consultado_em, idade = achado
                entrada["consultado_em"] = consultado_em
                if isinstance(dados, list):
                    entrada["registros"] = len(dados)
                _anotar({**entrada, "resultado": "ok", "cache": True, "idade_segundos": idade})
                return dados
        try:
            dados = await self._executar(ep, url, query)
        except ErroPortal as exc:
            _anotar({**entrada, "resultado": "erro", "erro": str(exc)})
            raise
        if chave_cache is not None and marca is not None:
            self.cache.guardar(chave_cache, marca, dados, entrada["consultado_em"], ttl)
        if isinstance(dados, list):
            entrada["registros"] = len(dados)
        _anotar({**entrada, "resultado": "ok"})
        return dados

    async def _executar(self, ep: catalogo.Endpoint, url: str, query: dict[str, Any]) -> Any:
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
