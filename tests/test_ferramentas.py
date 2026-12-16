try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import server

from .conftest import chamar, rodar


def test_lista_ferramentas_somente_leitura():
    tools = rodar(server.mcp.list_tools())
    nomes = {t.name for t in tools}
    assert {"consultar_endpoint", "verificar_sancoes", "listar_contratos", "beneficios_por_municipio"} <= nomes
    assert all(t.annotations and t.annotations.read_only_hint for t in tools)


def test_listar_contratos_converte_datas(cliente, gravador):
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 7}])
    res = chamar("listar_contratos", codigo_orgao="26000", data_inicial="2026-01-01", data_final="31/01/2026")
    assert res["itens"] == [{"id": 7}]
    p = gravador.chamadas[0].url.params
    assert p["dataInicial"] == "01/01/2026" and p["dataFinal"] == "31/01/2026" and p["codigoOrgao"] == "26000"


def test_verificar_sancoes_cnpj(cliente, gravador):
    gravador.respostas["/api-de-dados/ceis"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    res = chamar("verificar_sancoes", cpf_cnpj="12.345.678/0001-90")
    assert res["tipo"] == "CNPJ"
    assert set(res["cadastros_consultados"]) == {"ceis", "cnep", "cepim", "acordos-leniencia"}
    assert res["encontrado_em"] == ["ceis"]
    caminhos = {c.url.path for c in gravador.chamadas}
    assert "/api-de-dados/ceaf" not in caminhos
    ceis = [c for c in gravador.chamadas if c.url.path == "/api-de-dados/ceis"][0]
    assert ceis.url.params["codigoSancionado"] == "12345678000190"


def test_beneficios_por_municipio(cliente, gravador):
    chamar("beneficios_por_municipio", programa="novo-bolsa-familia", mes_ano="2026-10", codigo_ibge="5300108")
    req = gravador.chamadas[0]
    assert req.url.path == "/api-de-dados/novo-bolsa-familia-por-municipio"
    assert req.url.params["mesAno"] == "202610" and req.url.params["codigoIbge"] == "5300108"


def test_consultar_endpoint_generico(cliente, gravador):
    res = chamar("consultar_endpoint", caminho="emendas/documentos/ABC123", parametros={"pagina": 1})
    assert gravador.chamadas[0].url.path == "/api-de-dados/emendas/documentos/ABC123"
    assert res["paginas_lidas"] == 1


def test_erros_viram_mensagem(cliente):
    res = chamar("consultar_pessoa_juridica", cnpj="123")
    assert "14 dígitos" in res["_erro"]
    res = chamar("consultar_endpoint", caminho="/api-de-dados/nao-existe")
    assert "listar_endpoints" in res["_erro"]


def test_sem_chave_pela_ferramenta(gravador):
    from portal_transparencia_mcp.cliente import PortalCliente
    from portal_transparencia_mcp.config import Config

    server.definir_cliente(PortalCliente(Config(chave=None), transporte=httpx.MockTransport(gravador)))
    try:
        res = chamar("listar_orgaos", descricao="saude")
        assert "PORTAL_TRANSPARENCIA_API_KEY" in res["_erro"]
    finally:
        server.definir_cliente(None)


def test_resposta_grande_e_cortada(cliente, gravador):
    object.__setattr__(cliente.config, "max_caracteres", 5_000)
    gravador.respostas["/api-de-dados/orgaos-siafi"] = lambda r: httpx.Response(
        200, json=[{"codigo": str(i), "descricao": "x" * 200} for i in range(100)])
    res = chamar("listar_orgaos")
    assert len(res["itens"]) < 100
    assert "aviso" in res


def test_descrever_e_listar(cliente):
    d = chamar("descrever_endpoint", caminho="/api-de-dados/viagens")
    obrig = {p["nome"] for p in d["parametros"] if p["obrigatorio"]}
    assert {"dataIdaDe", "codigoOrgao", "pagina"} <= obrig
    lst = chamar("listar_endpoints", termo="leniencia")
    assert lst["quantidade"] >= 1
