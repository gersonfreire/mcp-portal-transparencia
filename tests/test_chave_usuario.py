import asyncio
import json

import pytest

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import chave_usuario, server, servidor_http
from portal_transparencia_mcp.chave_usuario import Cofre, ConfiguracaoChaveInvalida

URL = "http://127.0.0.1:8000"
CHAVE_BOA = "chaveBoaDoUsuario123"
CHAVE_RUIM = "chaveQueAApiRecusa99"
CAB = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
SIAFI = "/api-de-dados/orgaos-siafi"


class Relogio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


# ---------------------------------------------------------------- cofre


def test_link_de_uso_unico_e_chave_por_sessao():
    cofre = Cofre()
    token = cofre.criar_link("sessao-a")
    assert cofre.link_valido(token)
    assert cofre.registrar_tentativa(token) == "sessao-a"
    assert cofre.concluir(token, CHAVE_BOA)
    assert not cofre.link_valido(token)
    assert not cofre.concluir(token, "outra")
    assert cofre.chave("sessao-a") == CHAVE_BOA
    assert cofre.chave("sessao-b") is None
    assert cofre.chave(None) is None
    assert cofre.esquecer("sessao-a") and cofre.chave("sessao-a") is None
    assert not cofre.esquecer("sessao-a")


def test_link_novo_invalida_o_anterior_e_tentativas_sao_limitadas():
    cofre = Cofre()
    primeiro = cofre.criar_link("s")
    segundo = cofre.criar_link("s")
    assert not cofre.link_valido(primeiro) and cofre.link_valido(segundo)
    for _ in range(chave_usuario.TENTATIVAS_POR_LINK):
        assert cofre.registrar_tentativa(segundo) == "s"
    assert cofre.registrar_tentativa(segundo) is None
    assert not cofre.link_valido(segundo)


def test_link_e_chave_expiram():
    relogio = Relogio()
    cofre = Cofre(horas=1, relogio=relogio)
    token = cofre.criar_link("s")
    relogio.t += chave_usuario.VALIDADE_LINK + 1
    assert not cofre.link_valido(token)
    token = cofre.criar_link("s")
    cofre.concluir(token, CHAVE_BOA)
    relogio.t += 3599
    assert cofre.chave("s") == CHAVE_BOA
    relogio.t += 2
    assert cofre.chave("s") is None


def test_numero_de_sessoes_e_limitado():
    cofre = Cofre(max_sessoes=2)
    for s in ("a", "b", "c"):
        cofre.concluir(cofre.criar_link(s), "chave-" + s)
    assert cofre.chave("a") is None and cofre.chave("c") == "chave-c"


def test_chave_plausivel():
    assert chave_usuario.chave_plausivel(CHAVE_BOA)
    for ruim in ("", "curta", "com espaço no meio", "<script>", "x" * 500):
        assert not chave_usuario.chave_plausivel(ruim)


def test_url_publica_exige_https(monkeypatch):
    monkeypatch.setenv(chave_usuario.ENV_URL_PUBLICA, "https://mcp.exemplo.com.br/")
    assert chave_usuario.url_publica_do_ambiente() == "https://mcp.exemplo.com.br"
    monkeypatch.setenv(chave_usuario.ENV_URL_PUBLICA, "http://127.0.0.1:8000")
    assert chave_usuario.url_publica_do_ambiente() == "http://127.0.0.1:8000"
    for ruim in ("", "http://mcp.exemplo.com.br", "https://mcp.exemplo.com.br/mcp", "mcp.exemplo.com.br",
                 "https://usuario:senha@mcp.exemplo.com.br"):
        monkeypatch.setenv(chave_usuario.ENV_URL_PUBLICA, ruim)
        with pytest.raises(ConfiguracaoChaveInvalida):
            chave_usuario.url_publica_do_ambiente()


def test_desligado_por_padrao():
    nomes = {t.name for t in asyncio.run(server.mcp.list_tools())}
    assert "configurar_chave" not in nomes and "esquecer_chave" not in nomes


# ---------------------------------------------------------------- fluxo completo pelo HTTP


@pytest.fixture
def ligado(cliente, gravador):
    def siafi(request):
        if request.headers.get("chave-api-dados") in (CHAVE_BOA, "chave-de-teste"):
            return httpx.Response(200, json=[{"codigo": "26000", "descricao": "MEC"}])
        return httpx.Response(401, json={"Erro na API": "chave inválida"})

    gravador.respostas[SIAFI] = siafi
    server.ativar_chave_por_usuario(URL, Cofre())
    yield
    server.desativar_chave_por_usuario()


def _dados(resp):
    """Lê a resposta JSON-RPC, venha como JSON ou como evento SSE."""
    texto = resp.text
    if resp.headers.get("content-type", "").startswith("text/event-stream"):
        linhas = [linha[5:].strip() for linha in texto.splitlines() if linha.startswith("data:")]
        texto = [linha for linha in linhas if linha][-1]
    return json.loads(texto)


class Sessao:
    def __init__(self, c):
        self.c = c
        self.id = None
        self.n = 0

    async def abrir(self):
        r = await self.c.post("/mcp", headers=CAB, json={
            "jsonrpc": "2.0", "id": 0, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "teste", "version": "1"}}})
        assert r.status_code == 200
        self.id = r.headers["mcp-session-id"]
        await self.c.post("/mcp", headers={**CAB, "mcp-session-id": self.id},
                          json={"jsonrpc": "2.0", "method": "notifications/initialized"})
        return self

    async def ferramenta(self, nome, **args):
        self.n += 1
        r = await self.c.post("/mcp", headers={**CAB, "mcp-session-id": self.id}, json={
            "jsonrpc": "2.0", "id": self.n, "method": "tools/call", "params": {"name": nome, "arguments": args}})
        assert r.status_code == 200, r.text
        return _dados(r)["result"]


def _chaves_usadas(gravador):
    return [r.headers.get("chave-api-dados") for r in gravador.chamadas if r.url.path == SIAFI]


async def _fluxo(gravador):
    app, _ = servidor_http.criar_app(server.mcp, host="127.0.0.1", com_sessao=True)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=URL) as c:
            minha = await Sessao(c).abrir()
            outra = await Sessao(c).abrir()

            res = await minha.ferramenta("configurar_chave")
            assert not res.get("isError"), res
            link = res["structuredContent"]["link"]
            assert link.startswith(URL + "/chave/")
            caminho = link[len(URL):]

            pagina = await c.get(caminho)
            assert pagina.status_code == 200 and 'type="password"' in pagina.text
            assert pagina.headers["cache-control"] == "no-store"
            assert pagina.headers["x-frame-options"] == "DENY"
            assert pagina.headers["x-content-type-options"] == "nosniff"
            assert "frame-ancestors 'none'" in pagina.headers["content-security-policy"]
            assert pagina.headers["referrer-policy"] == "same-origin"

            outro_site = await c.post(caminho, data={"chave": CHAVE_BOA}, headers={"origin": "https://malicioso.example"})
            assert outro_site.status_code == 403

            recusada = await c.post(caminho, data={"chave": CHAVE_RUIM}, headers={"origin": URL})
            assert recusada.status_code == 400 and "recusou" in recusada.text
            assert CHAVE_RUIM not in recusada.text

            salva = await c.post(caminho, data={"chave": CHAVE_BOA}, headers={"origin": URL})
            assert salva.status_code == 200 and "Chave salva" in salva.text
            assert CHAVE_BOA not in salva.text
            assert (await c.get(caminho)).status_code == 404  # link já usado

            gravador.chamadas.clear()
            r1 = await minha.ferramenta("consultar_endpoint", caminho=SIAFI)
            r2 = await outra.ferramenta("consultar_endpoint", caminho=SIAFI)
            assert _chaves_usadas(gravador) == [CHAVE_BOA, "chave-de-teste"]

            r3 = await minha.ferramenta("esquecer_chave")
            assert r3["structuredContent"]["apagada"] is True
            gravador.chamadas.clear()
            await minha.ferramenta("consultar_endpoint", caminho=SIAFI)
            assert _chaves_usadas(gravador) == ["chave-de-teste"]

            for resultado in (res, r1, r2, r3):
                assert CHAVE_BOA not in json.dumps(resultado)


def test_fluxo_completo(ligado, gravador):
    asyncio.run(_fluxo(gravador))


async def _sem_sessao():
    app, _ = servidor_http.criar_app(server.mcp, host="127.0.0.1")  # sem sessão (padrão)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=URL) as c:
            r = await c.post("/mcp", headers=CAB, json={
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "configurar_chave", "arguments": {}}})
            return _dados(r)


def test_sem_sessao_recusa_configurar(ligado):
    res = asyncio.run(_sem_sessao())
    assert res["result"]["isError"] is True
    assert "sessão" in res["result"]["content"][0]["text"]


def test_link_invalido(ligado):
    async def rodar():
        app, _ = servidor_http.criar_app(server.mcp, host="127.0.0.1", com_sessao=True)
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=URL) as c:
                return (await c.get("/chave/naoexiste")).status_code, \
                       (await c.post("/chave/naoexiste", data={"chave": CHAVE_BOA})).status_code
    assert asyncio.run(rodar()) == (404, 404)


def test_origem_aceita_somente_o_proprio_site():
    assert chave_usuario.origem_aceita({}, URL)
    assert chave_usuario.origem_aceita({"origin": URL}, URL)
    assert chave_usuario.origem_aceita({"origin": URL + "/"}, URL)
    assert not chave_usuario.origem_aceita({"origin": "http://127.0.0.1:8000.evil.example"}, URL)
    assert not chave_usuario.origem_aceita({"origin": "https://malicioso.example"}, URL)


def test_cofre_limita_links_e_esquecer_invalida_link():
    cofre = Cofre(max_sessoes=1)
    token = cofre.criar_link("sessao-a")
    with pytest.raises(RuntimeError):
        cofre.criar_link("sessao-b")
    assert cofre.esquecer("sessao-a") is False
    assert not cofre.link_valido(token)


def test_envio_grande_demais_na_pagina_da_chave(ligado):
    async def rodar():
        app, _ = servidor_http.criar_app(server.mcp, host="127.0.0.1", com_sessao=True)
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=URL) as c:
                sessao = await Sessao(c).abrir()
                resultado = await sessao.ferramenta("configurar_chave")
                caminho = resultado["structuredContent"]["link"][len(URL):]
                resposta = await c.post(
                    caminho,
                    content=b"chave=" + b"x" * 2048,
                    headers={"origin": URL, "content-type": "application/x-www-form-urlencoded"},
                )
                return resposta
    resposta = asyncio.run(rodar())
    assert resposta.status_code == 400
    assert "Envio grande demais" in resposta.text
