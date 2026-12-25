import asyncio
import json

import pytest

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import server
from portal_transparencia_mcp.cliente import PortalCliente
from portal_transparencia_mcp.config import Config
from portal_transparencia_mcp.ratelimit import LimitadorRequisicoes


class Gravador:
    """Transporte falso: registra as chamadas e devolve respostas programadas."""

    def __init__(self):
        self.chamadas = []
        self.respostas = {}  # caminho -> função(request) -> Response

    def __call__(self, request):
        self.chamadas.append(request)
        fn = self.respostas.get(request.url.path)
        if fn is None:
            return httpx.Response(200, json=[])
        return fn(request)


async def _sem_espera(_segundos):
    return None


@pytest.fixture
def gravador():
    return Gravador()


@pytest.fixture
def cliente(gravador):
    # Cache desligado na fixture geral: vários testes programam respostas diferentes
    # para o mesmo caminho em chamadas seguidas. Os testes de cache montam o próprio.
    cfg = Config(chave="chave-de-teste", max_caracteres=60_000, cache_segundos=0)
    c = PortalCliente(cfg, transporte=httpx.MockTransport(gravador),
                      limitador=LimitadorRequisicoes(fator=1.0, dormir=_sem_espera), dormir=_sem_espera)
    server.definir_cliente(c)
    server._listas_de_orgaos.clear()
    server._respostas_por_sessao.clear()
    yield c
    server.definir_cliente(None)
    server._listas_de_orgaos.clear()
    server._respostas_por_sessao.clear()


def rodar(coro):
    return asyncio.run(coro)


def chamar(_ferramenta, /, **args):
    """Chama uma ferramenta pelo servidor MCP e devolve o resultado estruturado (ou o texto do erro)."""
    from mcp.server.mcpserver.exceptions import ToolError

    try:
        res = rodar(server.mcp.call_tool(_ferramenta, args))
    except ToolError as exc:  # o servidor transforma isto em resultado com is_error=True
        return {"_erro": str(exc)}
    if res.is_error:
        return {"_erro": res.content[0].text}
    if res.structured_content is not None:
        return res.structured_content
    return json.loads(res.content[0].text)
