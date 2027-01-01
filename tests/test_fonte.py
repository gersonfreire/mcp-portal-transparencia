"""Bloco "fonte" (trilha de auditoria) nas respostas das ferramentas."""

import json

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

CHAVE = "chave-de-teste"


def test_fonte_em_consulta_dedicada(cliente, gravador):
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 7}])
    res = chamar("listar_contratos", codigo_orgao="26000", data_inicial="2026-01-01", data_final="31/01/2026")
    fonte = res["fonte"]
    assert fonte["documentacao"] == "https://portaldatransparencia.gov.br/api-de-dados"
    (consulta,) = fonte["consultas"]
    assert consulta["consulta"] == "/api-de-dados/contratos"
    assert consulta["parametros"]["codigoOrgao"] == "26000"
    assert consulta["parametros"]["dataInicial"] == "01/01/2026"
    assert consulta["url"].startswith("https://api.portaldatransparencia.gov.br/api-de-dados/contratos?")
    assert "codigoOrgao=26000" in consulta["url"]
    assert consulta["resultado"] == "ok" and consulta["registros"] == 1
    assert "T" in consulta["consultado_em"]
    assert "falhas" not in fonte
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_fonte_agrupa_paginas_da_mesma_consulta(cliente, gravador):
    paginas = {"1": [{"id": 1}, {"id": 2}], "2": [{"id": 3}]}
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(
        200, json=paginas.get(r.url.params["pagina"], []))
    res = chamar("consultar_endpoint", caminho="/api-de-dados/contratos",
                 parametros={"codigoOrgao": "26000", "dataInicial": "01/01/2026", "dataFinal": "31/01/2026"},
                 paginas=2)
    (consulta,) = res["fonte"]["consultas"]
    assert consulta["pagina_inicial"] == 1 and consulta["paginas_lidas"] == 2
    assert consulta["registros"] == 3
    assert "pagina" not in consulta["parametros"]


def test_fonte_com_parametro_no_caminho(cliente, gravador):
    gravador.respostas["/api-de-dados/emendas/documentos/ABC123"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    res = chamar("consultar_endpoint", caminho="emendas/documentos/ABC123", parametros={"pagina": 1})
    (consulta,) = res["fonte"]["consultas"]
    assert consulta["parametros"]["codigo"] == "ABC123"
    assert consulta["url"].endswith("/api-de-dados/emendas/documentos/ABC123?pagina=1")


def test_fonte_lista_falha_parcial_no_dossie(cliente, gravador):
    gravador.respostas["/api-de-dados/pessoa-juridica"] = lambda r: httpx.Response(
        200, json={"cnpj": "12345678000199", "razaoSocial": "EMPRESA X"})
    gravador.respostas["/api-de-dados/despesas/recursos-recebidos"] = lambda r: httpx.Response(500, text="falhou")
    res = chamar("dossie_fornecedor", cnpj="12.345.678/0001-99", ano=2025)
    fonte = res["fonte"]
    assert fonte["falhas"] == 1
    por_consulta = {c["consulta"]: c for c in fonte["consultas"]}
    assert por_consulta["/api-de-dados/despesas/recursos-recebidos"]["resultado"] == "erro"
    assert "500" in por_consulta["/api-de-dados/despesas/recursos-recebidos"]["erro"]
    assert por_consulta["/api-de-dados/pessoa-juridica"]["resultado"] == "ok"
    assert por_consulta["/api-de-dados/contratos/cpf-cnpj"]["resultado"] == "ok"
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_fonte_lista_falha_parcial_nas_sancoes(cliente, gravador):
    gravador.respostas["/api-de-dados/ceis"] = lambda r: httpx.Response(500, text="falhou")
    res = chamar("verificar_sancoes", cpf_cnpj="12.345.678/0001-90")
    assert "erro" in res["resultado"]["ceis"]
    falhas = [c for c in res["fonte"]["consultas"] if c["resultado"] == "erro"]
    assert [c["consulta"] for c in falhas] == ["/api-de-dados/ceis"]
    assert res["fonte"]["falhas"] == 1


def test_chave_nunca_aparece_na_fonte_nem_no_erro(cliente, gravador):
    # A API ecoa a chave no corpo do erro: ela tem de sair mascarada da fonte e da mensagem.
    gravador.respostas["/api-de-dados/pessoa-juridica"] = lambda r: httpx.Response(
        401, json={"mensagem": f"chave {CHAVE} inválida"})
    res = chamar("dossie_fornecedor", cnpj="12.345.678/0001-99", ano=2025)
    assert CHAVE not in json.dumps(res, ensure_ascii=False)
    erro = [c for c in res["fonte"]["consultas"] if c["resultado"] == "erro"]
    assert erro and "***" in erro[0]["erro"]

    res = chamar("consultar_pessoa_juridica", cnpj="12345678000199")
    assert CHAVE not in res["_erro"]


def test_sem_consulta_a_api_sem_fonte(cliente):
    res = chamar("listar_endpoints", termo="contrato")
    assert "fonte" not in res


def test_fonte_agrupa_consultas_mensais_identicas(cliente, gravador):
    gravador.respostas["/api-de-dados/novo-bolsa-familia-por-municipio"] = (
        lambda r: httpx.Response(200, json=[{"valor": 100.0}]))
    res = chamar("calendario_dinheiro_federal_cidade", municipio="3205309", ano=2025)
    consultas = res["fonte"]["consultas"]
    # 24 meses x (transferências + 4 programas) viram 5 entradas agrupadas
    assert len(consultas) == 5
    assert sum(c["consultas_agrupadas"] for c in consultas) == 120
    bolsa = next(c for c in consultas
                 if c["consulta"] == "/api-de-dados/novo-bolsa-familia-por-municipio")
    assert bolsa["meses_consultados"][0] == 202401
    assert bolsa["meses_consultados"][-1] == 202512
    assert "{mesAno}" in bolsa["url"] and "mesAno" not in bolsa["parametros"]
    assert len(json.dumps(res, ensure_ascii=False)) < 60_000
