import asyncio

import pytest

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import server, servidor_http
from portal_transparencia_mcp.servidor_http import ConfiguracaoInvalida, Protecao

TOKEN = "t" * 32
SEGREDO = "s" * 24
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "teste", "version": "1"}}}
CAB = {"accept": "application/json, text/event-stream", "content-type": "application/json"}


async def _post(protecao, caminho, cabecalhos=None):
    app, efetivo = servidor_http.criar_app(server.mcp, host="127.0.0.1", protecao=protecao)
    starlette_app = app.app if isinstance(app, servidor_http.ExigirToken) else app
    async with starlette_app.router.lifespan_context(starlette_app):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transporte, base_url="http://127.0.0.1:8000") as c:
            r = await c.post(caminho, json=INIT, headers={**CAB, **(cabecalhos or {})})
            return efetivo, r.status_code


def test_token_obrigatorio():
    p = Protecao(token=TOKEN)
    assert asyncio.run(_post(p, "/mcp"))[1] == 401
    assert asyncio.run(_post(p, "/mcp", {"authorization": "Bearer errado"}))[1] == 401
    assert asyncio.run(_post(p, "/mcp", {"authorization": f"Bearer {TOKEN}"}))[1] == 200


def test_caminho_secreto():
    p = Protecao(segredo=SEGREDO)
    efetivo, status = asyncio.run(_post(p, f"/mcp/{SEGREDO}"))
    assert efetivo == f"/mcp/{SEGREDO}" and status == 200
    assert asyncio.run(_post(p, "/mcp"))[1] == 404


def test_recusa_expor_sem_protecao(monkeypatch):
    monkeypatch.delenv(servidor_http.ENV_SEM_AUTENTICACAO, raising=False)
    servidor_http.verificar_exposicao("127.0.0.1", Protecao())  # local: tudo bem
    with pytest.raises(ConfiguracaoInvalida):
        servidor_http.verificar_exposicao("0.0.0.0", Protecao())
    servidor_http.verificar_exposicao("0.0.0.0", Protecao(token=TOKEN))
    monkeypatch.setenv(servidor_http.ENV_SEM_AUTENTICACAO, "1")
    servidor_http.verificar_exposicao("0.0.0.0", Protecao())


def test_valores_curtos_sao_recusados(monkeypatch):
    monkeypatch.setenv(servidor_http.ENV_TOKEN, "curto")
    with pytest.raises(ConfiguracaoInvalida):
        Protecao.do_ambiente()
    monkeypatch.setenv(servidor_http.ENV_TOKEN, TOKEN)
    monkeypatch.setenv(servidor_http.ENV_SEGREDO, "com espaco e /barra/ invalido")
    with pytest.raises(ConfiguracaoInvalida):
        Protecao.do_ambiente()
