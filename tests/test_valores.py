from portal_transparencia_mcp import valores


def test_texto_para_numero():
    assert valores.texto_para_numero("1.234,56") == 1234.56
    assert valores.texto_para_numero("-10,00") == -10.0
    assert valores.texto_para_numero("R$ 5,5") == 5.5
    assert valores.texto_para_numero("1.234.567,89") == 1234567.89
    for nao in ("01/01/2026", "12.345", "abc", "", "1,234.56", "***.456.789-**"):
        assert valores.texto_para_numero(nao) is None


def test_converter_so_campos_de_dinheiro():
    dado = {"empenhado": "1.000,00", "pago": "250,50", "codigoOrgao": "26000",
            "data": "01/02/2026", "nome": "10,00",
            "orgao": {"valorFinal": "3,00"}, "lista": [{"valor": "2,00"}], "valorJaNumero": 5}
    r = valores.converter(dado)
    assert r["empenhado"] == 1000.0 and r["pago"] == 250.5
    assert r["codigoOrgao"] == "26000" and r["data"] == "01/02/2026" and r["nome"] == "10,00"
    assert r["orgao"]["valorFinal"] == 3.0 and r["lista"][0]["valor"] == 2.0 and r["valorJaNumero"] == 5


def test_totais_e_agrupar():
    itens = [
        {"fornecedor": {"nome": "A"}, "valorInicialCompra": 10.0, "valorFinalCompra": 12.5},
        {"fornecedor": {"nome": "B"}, "valorInicialCompra": 100.0, "valorFinalCompra": 90.0},
        {"fornecedor": {"nome": "A"}, "valorInicialCompra": 5.0, "valorFinalCompra": 5.0},
        {"fornecedor": None, "valorInicialCompra": 1.0, "valorFinalCompra": 1.0},
    ]
    assert valores.totais(itens) == {"valorInicialCompra": 116.0, "valorFinalCompra": 108.5}
    g = valores.agrupar(itens, "fornecedor.nome")
    assert g["grupos"] == 3
    assert g["linhas"][0]["fornecedor.nome"] == "B"  # maior soma primeiro
    a = [x for x in g["linhas"] if x["fornecedor.nome"] == "A"][0]
    assert a["quantidade"] == 2 and a["valorFinalCompra"] == 17.5
    assert any(x["fornecedor.nome"] == "(sem valor)" for x in g["linhas"])
