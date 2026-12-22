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


async def _requisitar(protecao, metodo, caminho, cabecalhos=None):
    app, efetivo = servidor_http.criar_app(server.mcp, host="127.0.0.1", protecao=protecao)
    starlette_app = app.app if isinstance(app, servidor_http.ExigirToken) else app
    async with starlette_app.router.lifespan_context(starlette_app):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transporte, base_url="http://127.0.0.1:8000") as c:
            if metodo == "GET":
                resposta = await c.get(caminho, headers=cabecalhos or {})
            else:
                resposta = await c.post(caminho, json=INIT, headers={**CAB, **(cabecalhos or {})})
            return efetivo, resposta


def test_token_e_caminho_secreto_sao_cumulativos():
    protecao = Protecao(token=TOKEN, segredo=SEGREDO)
    # Caminho certo sem token, token certo no caminho errado e os dois certos.
    assert asyncio.run(_post(protecao, f"/mcp/{SEGREDO}"))[1] == 401
    assert asyncio.run(_post(protecao, "/mcp", {"authorization": f"Bearer {TOKEN}"}))[1] == 404
    assert asyncio.run(_post(protecao, f"/mcp/{SEGREDO}", {"authorization": f"Bearer {TOKEN}"}))[1] == 200


def test_resposta_401_nao_guarda_cache_nem_mostra_token():
    _, resposta = asyncio.run(_requisitar(Protecao(token=TOKEN), "POST", "/mcp"))
    assert resposta.status_code == 401
    assert resposta.headers["cache-control"] == "no-store"
    assert resposta.headers["x-content-type-options"] == "nosniff"
    assert TOKEN not in resposta.text


def test_health_aberto_sem_mostrar_segredos(monkeypatch):
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_API_KEY", "chave-que-nao-pode-aparecer")
    _, resposta = asyncio.run(_requisitar(
        Protecao(token=TOKEN, segredo=SEGREDO), "GET", "/health"))
    assert resposta.status_code == 200
    assert resposta.headers["cache-control"] == "no-store"
    dados = resposta.json()
    assert dados["status"] == "ok" and dados["chave_configurada"] is True
    assert "chave-que-nao-pode-aparecer" not in resposta.text
    assert TOKEN not in resposta.text and SEGREDO not in resposta.text


def test_avisos_de_configuracao_publica():
    assert Protecao(token="t" * 16).avisos_de_forca()
    assert Protecao(token=TOKEN, segredo="s" * 32).avisos_de_forca() == []
    assert servidor_http.aviso_hosts_permitidos("0.0.0.0", [])
    assert servidor_http.aviso_hosts_permitidos("0.0.0.0", ["mcp.exemplo.com.br"]) is None
    assert servidor_http.aviso_hosts_permitidos("127.0.0.1", []) is None


def test_filtro_de_log_mascara_credenciais_e_sessao():
    import logging

    filtro = servidor_http.FiltroSegredosLog()
    sessao = "123e4567-e89b-12d3-a456-426614174000"
    registro = logging.LogRecord(
        "teste", logging.WARNING, __file__, 1,
        "Authorization: Bearer segredo-token chave-api-dados: segredo-chave "
        f"mcp-session-id: {sessao} /chave/link-secreto", (), None)
    assert filtro.filter(registro)
    mensagem = registro.getMessage()
    for segredo in ("segredo-token", "segredo-chave", sessao, "link-secreto"):
        assert segredo not in mensagem
    assert "***" in mensagem

    try:
        raise RuntimeError(f"sessão {sessao} falhou")
    except RuntimeError:
        import sys
        registro = logging.LogRecord(
            "teste", logging.ERROR, __file__, 1, "falha", (), sys.exc_info())
    assert filtro.filter(registro)
    assert sessao not in (registro.exc_text or "")
