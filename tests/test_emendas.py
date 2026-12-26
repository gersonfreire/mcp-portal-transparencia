import csv
import io

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

EMENDAS = [
    {"ano": 2026, "codigoEmenda": "E1", "numeroEmenda": "1", "nomeAutor": "Dep. Exemplo",
     "tipoEmenda": "Individual", "localidadeDoGasto": "VITÓRIA - ES",
     "valorEmpenhado": "1.000,00", "valorLiquidado": "800,00", "valorPago": "500,00",
     "valorRestoInscrito": "100,00", "valorRestoPago": "50,00", "valorRestoCancelado": "0,00"},
    {"ano": 2026, "codigoEmenda": "E2", "numeroEmenda": "2", "nomeAutor": "Dep. Exemplo",
     "tipoEmenda": "Individual", "localidadeDoGasto": "SERRA - ES",
     "valorEmpenhado": "2.000,00", "valorLiquidado": "1.000,00", "valorPago": "1.500,00",
     "valorRestoInscrito": "0,00", "valorRestoPago": "0,00", "valorRestoCancelado": "10,00"},
    {"ano": 2026, "codigoEmenda": "E3", "numeroEmenda": "3", "nomeAutor": "Outra Bancada",
     "tipoEmenda": "Bancada", "localidadeDoGasto": "SÃO PAULO - SP",
     "valorEmpenhado": "4.000,00", "valorLiquidado": "4.000,00", "valorPago": "4.000,00",
     "valorRestoInscrito": "0,00", "valorRestoPago": "0,00", "valorRestoCancelado": "0,00"},
]


def _programar(gravador, falhar=None, mais_paginas=False, duplicar=False):
    def emendas(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=EMENDAS if mais_paginas else [])
        itens = EMENDAS + [EMENDAS[0]] if duplicar else EMENDAS
        return httpx.Response(200, json=itens)

    gravador.respostas["/api-de-dados/emendas"] = emendas

    def relacionados(caminho, itens):
        def responder(r):
            if falhar == caminho:
                return httpx.Response(500, text="falhou")
            return httpx.Response(200, json=itens)
        return responder

    gravador.respostas["/api-de-dados/emendas/convenios"] = relacionados(
        "convenios", [{"codigoEmenda": "E1", "numConvenio": "123", "valorConvenio": "900,00"}])
    gravador.respostas["/api-de-dados/emendas/parcerias"] = relacionados(
        "parcerias", [{"codigoEmenda": "E1", "codigoParceria": "P1", "valorParceriaEmenda": "700,00"}])

    def documentos(r):
        if falhar == "documentos":
            return httpx.Response(500, text="falhou")
        return httpx.Response(200, json=[{"id": 9, "valor": "500,00"}])

    # O caminho real traz o código da emenda; o gravador casa pelo caminho exato.
    for codigo in ("E1", "E2", "E3"):
        gravador.respostas[f"/api-de-dados/emendas/documentos/{codigo}"] = documentos


def test_panorama_emendas_totais_por_etapa_e_relacionados(cliente, gravador):
    _programar(gravador)
    res = chamar("panorama_emendas", ano=2026, nome_autor="Dep. Exemplo")
    totais = res["totais_por_etapa"]
    assert totais["quantidade_emendas"] == 3
    assert totais["valor_indicado"] is None  # a API não devolve o indicado
    assert totais["valor_empenhado"] == 7000.0
    assert totais["valor_liquidado"] == 5800.0
    assert totais["valor_pago"] == 6000.0
    assert totais["valor_resto_pago"] == 50.0
    assert "valor indicado" in res["observacao"]
    assert res["parcial"] is False
    # relacionados vêm, mas os valores deles não entram nos totais
    assert res["relacionados"]["convenios"]["registros"] == 3
    assert res["relacionados"]["parcerias"]["itens"][0]["valorParceriaEmenda"] == 700.0
    assert res["relacionados"]["documentos"]["itens"][0]["codigoEmenda"] == "E1"
    assert res["fonte"]["consultas"] and not res["fonte"].get("falhas")
    chamada = [c for c in gravador.chamadas if c.url.path == "/api-de-dados/emendas"][0]
    assert chamada.url.params["ano"] == "2026"
    assert chamada.url.params["nomeAutor"] == "Dep. Exemplo"


def test_panorama_emendas_ranking_por_autor_e_destino(cliente, gravador):
    _programar(gravador)
    res = chamar("panorama_emendas", ano=2026, incluir_relacionados=False)
    linhas = res["ranking"]["linhas"]
    assert linhas[0]["autor"] == "Outra Bancada" and linhas[0]["valor_pago"] == 4000.0
    assert linhas[1]["autor"] == "Dep. Exemplo" and linhas[1]["quantidade_emendas"] == 2
    assert linhas[1]["valor_empenhado"] == 3000.0 and linhas[1]["valor_pago"] == 2000.0
    res = chamar("panorama_emendas", ano=2026, agrupar_por="destino", incluir_relacionados=False)
    destinos = {linha["destino"] for linha in res["ranking"]["linhas"]}
    assert destinos == {"VITÓRIA - ES", "SERRA - ES", "SÃO PAULO - SP"}


def test_panorama_emendas_recorte_destino_e_deduplicacao(cliente, gravador):
    _programar(gravador, duplicar=True)
    res = chamar("panorama_emendas", ano=2026, uf_destino="es", incluir_relacionados=False)
    assert [e["codigoEmenda"] for e in res["emendas"]] == ["E1", "E2"]
    assert res["totais_por_etapa"]["valor_pago"] == 2000.0  # E1 repetida conta uma vez
    assert any("repetido" in a for a in res["alertas"])
    assert any("localidade do gasto" in a for a in res["alertas"])
    res = chamar("panorama_emendas", ano=2026, municipio_destino="vitoria",
                 incluir_relacionados=False)
    assert [e["codigoEmenda"] for e in res["emendas"]] == ["E1"]
    assert "sigla de 2 letras" in chamar("panorama_emendas", uf_destino="Espírito Santo")["_erro"]


def test_panorama_emendas_favorecido_intersecao(cliente, gravador):
    _programar(gravador)
    gravador.respostas["/api-de-dados/emendas/favorecido"] = lambda r: httpx.Response(
        200, json=[{"codigoEmenda": "E2"}, {"codigoEmenda": "E9"}])
    res = chamar("panorama_emendas", ano=2026, codigo_favorecido="12.345.678/0001-90",
                 incluir_relacionados=False)
    assert [e["codigoEmenda"] for e in res["emendas"]] == ["E2"]
    assert res["favorecido"]["emendas_do_favorecido"] == 2
    chamada = [c for c in gravador.chamadas if c.url.path.endswith("emendas/favorecido")][0]
    assert chamada.url.params["codigoFavorecido"] == "12345678000190"


def test_panorama_emendas_falha_parcial_e_mais_paginas(cliente, gravador):
    _programar(gravador, falhar="parcerias", mais_paginas=True)
    res = chamar("panorama_emendas", ano=2026, paginas=1)
    assert "erro" in res["relacionados"]["parcerias"]  # uma parte falha, as outras vêm
    assert res["relacionados"]["convenios"]["registros"] == 3
    assert res["parcial"] is True
    assert any("parcerias" in a for a in res["alertas"])
    assert any("pode haver mais" in a for a in res["alertas"])
    assert res["fonte"]["falhas"] >= 1
    # os totais cobrem só os registros lidos, e isso vem declarado
    assert res["registros_lidos"] == 3 and res["pode_haver_mais"] is True


def test_panorama_emendas_exportacao(cliente, gravador):
    _programar(gravador, falhar="documentos")
    res = chamar("panorama_emendas", ano=2026, formato="markdown")
    assert res["formato"] == "markdown" and res["parcial"] is True
    conteudo = res["conteudo"]
    assert "Totais por etapa" in conteudo and "valor_pago" in conteudo
    assert "Ranking por autor" in conteudo and "Convênios relacionados" in conteudo
    assert "documentos relacionados falhou" in conteudo
    assert "Fonte:" in conteudo
    res = chamar("panorama_emendas", ano=2026, formato="csv")
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    registros = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {r["secao"] for r in registros}
    assert "Emendas" in secoes and "Totais por etapa (registros lidos)" in secoes
    assert any(r["secao"] == "Emendas" and r["codigoEmenda"] == "E1" for r in registros)
