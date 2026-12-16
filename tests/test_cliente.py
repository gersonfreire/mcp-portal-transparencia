import pytest

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp.cliente import ChaveAusente, ErroPortal, PortalCliente
from portal_transparencia_mcp.config import Config

from .conftest import rodar


def test_envia_chave_no_cabecalho_e_pagina_padrao(cliente, gravador):
    gravador.respostas["/api-de-dados/ceis"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    dados = rodar(cliente.get("/api-de-dados/ceis", {"codigoSancionado": "12345678000190"}))
    assert dados == [{"id": 1}]
    req = gravador.chamadas[0]
    assert req.headers["chave-api-dados"] == "chave-de-teste"
    assert req.url.params["pagina"] == "1"
    assert req.url.params["codigoSancionado"] == "12345678000190"


def test_sem_chave_explica_como_obter(gravador):
    c = PortalCliente(Config(chave=None), transporte=httpx.MockTransport(gravador))
    with pytest.raises(ChaveAusente) as e:
        rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    assert "cadastrar-email" in str(e.value)
    assert gravador.chamadas == []


def test_valida_parametros(cliente):
    with pytest.raises(ErroPortal, match="obrigatórios"):
        rodar(cliente.get("/api-de-dados/licitacoes", {}))
    with pytest.raises(ErroPortal, match="não aceitos"):
        rodar(cliente.get("/api-de-dados/contratos", {"inexistente": 1}))
    with pytest.raises(ErroPortal, match="catálogo"):
        rodar(cliente.get("/api-de-dados/nao-existe", {}))
    with pytest.raises(ErroPortal, match="inteiro"):
        rodar(cliente.get("/api-de-dados/despesas/por-orgao", {"ano": "dois mil"}))


def test_parametro_de_caminho(cliente, gravador):
    rodar(cliente.get("/api-de-dados/ceis/{id}", {"id": 42}))
    assert gravador.chamadas[0].url.path == "/api-de-dados/ceis/42"


def test_erro_401_mensagem_clara(cliente, gravador):
    gravador.respostas["/api-de-dados/orgaos-siafi"] = lambda r: httpx.Response(401, json={"Erro na API": "Chave inválida"})
    with pytest.raises(ErroPortal, match="recusou a chave"):
        rodar(cliente.get("/api-de-dados/orgaos-siafi", {}))


def test_429_tenta_de_novo(cliente, gravador):
    estado = {"n": 0}

    def resp(r):
        estado["n"] += 1
        if estado["n"] == 1:
            return httpx.Response(429, headers={"Retry-After": "1"})
        return httpx.Response(200, json=[{"ok": True}])

    gravador.respostas["/api-de-dados/orgaos-siafi"] = resp
    assert rodar(cliente.get("/api-de-dados/orgaos-siafi", {})) == [{"ok": True}]
    assert estado["n"] == 2


def test_400_mostra_mensagem_da_api(cliente, gravador):
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(400, json={"Erro na API": "Filtro mínimo"})
    with pytest.raises(ErroPortal, match="Filtro mínimo"):
        rodar(cliente.get("/api-de-dados/contratos", {}))


def test_junta_paginas_e_para_na_vazia(cliente, gravador):
    def resp(r):
        p = int(r.url.params["pagina"])
        return httpx.Response(200, json=[{"p": p, "i": i} for i in range(15)] if p < 3 else [])

    gravador.respostas["/api-de-dados/orgaos-siafi"] = resp
    res = rodar(cliente.get_paginas("/api-de-dados/orgaos-siafi", {}, paginas=5))
    assert res["quantidade"] == 30
    assert res["paginas_lidas"] == 3
    assert res["proxima_pagina"] is None


def test_indica_proxima_pagina(cliente, gravador):
    gravador.respostas["/api-de-dados/orgaos-siafi"] = lambda r: httpx.Response(200, json=[{"i": i} for i in range(15)])
    res = rodar(cliente.get_paginas("/api-de-dados/orgaos-siafi", {"pagina": 2}, paginas=2))
    assert res["paginas_lidas"] == 2
    assert res["proxima_pagina"] == 4
