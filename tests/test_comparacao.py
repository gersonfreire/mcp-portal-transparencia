import csv
import datetime as dt
import io
import json

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

CHAVE = "chave-de-teste"


def _programar_orgao(gravador, falhar_ano=None, mais_paginas=False):
    dados = {
        "2024": [{"orgao": "MEC", "empenhado": "1.000,00", "liquidado": "800,00", "pago": "0,00"}],
        "2025": [{"orgao": "MEC", "empenhado": "1.250,00", "liquidado": "600,00", "pago": "500,00"}],
    }

    def por_orgao(r):
        ano = r.url.params["ano"]
        if ano == falhar_ano:
            return httpx.Response(500, text="falhou")
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=dados.get(ano, []) if mais_paginas else [])
        return httpx.Response(200, json=dados.get(ano, []))

    gravador.respostas["/api-de-dados/despesas/por-orgao"] = por_orgao


def test_comparar_gastos_orgao_variacao(cliente, gravador):
    _programar_orgao(gravador)
    res = chamar("comparar_gastos_orgao", ano_inicial=2024, ano_final=2025, orgao_superior="26000")
    assert res["periodos"]["inicial"]["totais"] == {"empenhado": 1000.0, "liquidado": 800.0, "pago": 0.0}
    assert res["periodos"]["final"]["totais"] == {"empenhado": 1250.0, "liquidado": 600.0, "pago": 500.0}
    linhas = {linha["indicador"]: linha for linha in res["comparacao"]}
    assert linhas["empenhado"]["variacao_absoluta"] == 250.0
    assert linhas["empenhado"]["variacao_percentual"] == 25.0
    assert linhas["liquidado"]["variacao_percentual"] == -25.0
    # base zero: percentual não é calculado, e o motivo vem na linha
    assert linhas["pago"]["variacao_absoluta"] == 500.0
    assert linhas["pago"]["variacao_percentual"] is None
    assert "zero" in linhas["pago"]["observacao"]
    assert res["parcial"] is False and res["alertas"] == []
    assert res["requisicoes"]["maximo"] == 10
    assert res["fonte"]["consultas"] and not res["fonte"].get("falhas")
    anos = [c.url.params["ano"] for c in gravador.chamadas]
    assert list(dict.fromkeys(anos)) == ["2024", "2025"]


def test_comparar_gastos_orgao_parcial_omite_percentual(cliente, gravador):
    _programar_orgao(gravador, mais_paginas=True)
    res = chamar("comparar_gastos_orgao", ano_inicial=2024, ano_final=2025,
                 orgao_superior="26000", paginas=1)
    assert res["parcial"] is True
    assert any("pode haver mais" in a for a in res["alertas"])
    assert all(linha["variacao_percentual"] is None for linha in res["comparacao"])
    assert all("parcial" in (linha["observacao"] or "") for linha in res["comparacao"])


def test_comparar_gastos_orgao_falha_de_um_ano(cliente, gravador):
    _programar_orgao(gravador, falhar_ano="2025")
    res = chamar("comparar_gastos_orgao", ano_inicial=2024, ano_final=2025, orgao="26101")
    assert "erro" in res["periodos"]["final"]  # um ano falha, o outro vem
    assert res["periodos"]["inicial"]["totais"]["empenhado"] == 1000.0
    assert all(linha["variacao_absoluta"] is None for linha in res["comparacao"])
    assert any("2025" in a for a in res["alertas"])
    assert res["fonte"]["falhas"] >= 1


def test_comparar_gastos_orgao_ano_aberto_e_erros(cliente, gravador):
    _programar_orgao(gravador)
    ano_atual = dt.date.today().year
    res = chamar("comparar_gastos_orgao", ano_inicial=2024, ano_final=ano_atual, orgao_superior="26000")
    assert any("ainda está aberto" in a for a in res["alertas"])
    assert res["parcial"] is True
    assert "dois anos diferentes" in chamar(
        "comparar_gastos_orgao", ano_inicial=2025, ano_final=2025, orgao_superior="26000")["_erro"]
    assert "buscar_orgao" in chamar(
        "comparar_gastos_orgao", ano_inicial=2024, ano_final=2025)["_erro"]


def _programar_municipio(gravador, falhar_bpc_em=None):
    transferencias = {
        "202510": [{"valor": "1.000,00", "tipoTransferencia": {"nome": "FPM"}}],
        "202610": [{"valor": "1.500,00", "tipoTransferencia": {"nome": "FPM"}}],
    }

    def transf(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=transferencias.get(r.url.params["mesAno"], []))

    gravador.respostas["/api-de-dados/despesas/transferencias"] = transf
    programas = {
        "novo-bolsa-familia": {"202510": (2000.0, 10), "202610": (2200.0, 11)},
        "bpc": {"202510": (1500.0, 3), "202610": (1500.0, 3)},
        "pe-de-meia": {"202510": (300.0, 5), "202610": (0.0, 0)},
        "gas-do-povo": {"202510": (0.0, 0), "202610": (100.0, 2)},
    }
    for programa, por_mes in programas.items():
        def responder(r, programa=programa, por_mes=por_mes):
            mes = r.url.params["mesAno"]
            if falhar_bpc_em == mes and programa == "bpc":
                return httpx.Response(500, text="falhou")
            valor, quantidade = por_mes.get(mes, (0.0, 0))
            if valor == 0:
                return httpx.Response(200, json=[])
            return httpx.Response(200, json=[{"tipo": programa.upper(), "valor": valor,
                                               "quantidadeBeneficiados": quantidade}])

        gravador.respostas[f"/api-de-dados/{programa}-por-municipio"] = responder


def test_comparar_periodos_municipio(cliente, gravador):
    _programar_municipio(gravador)
    res = chamar("comparar_periodos_municipio", municipio="Vitória, ES",
                 mes_inicial="10/2025", mes_final="2026-10")
    assert res["municipio"]["codigo_ibge"] == "3205309"
    assert res["periodos"]["inicial"]["transferencias"]["total"] == 1000.0
    assert res["periodos"]["final"]["beneficios"]["total"] == 3800.0
    linhas = {linha["indicador"]: linha for linha in res["comparacao"]}
    assert linhas["transferências da União (total)"]["variacao_percentual"] == 50.0
    assert linhas["novo-bolsa-familia (valor)"]["variacao_percentual"] == 10.0
    assert linhas["benefícios sociais (total)"]["periodo_inicial"] == 3800.0
    assert linhas["benefícios sociais (total)"]["variacao_absoluta"] == 0.0
    # programa que nasce de zero: sem percentual sobre base zero
    assert linhas["gas-do-povo (valor)"]["variacao_percentual"] is None
    assert "zero" in linhas["gas-do-povo (valor)"]["observacao"]
    assert res["parcial"] is False and res["alertas"] == []
    assert res["requisicoes"]["maximo"] == 18
    assert "sem listar beneficiários" in res["observacao"]


def test_comparar_periodos_municipio_falha_parcial(cliente, gravador):
    _programar_municipio(gravador, falhar_bpc_em="202610")
    res = chamar("comparar_periodos_municipio", municipio="3205309",
                 mes_inicial="202510", mes_final="202610")
    linhas = {linha["indicador"]: linha for linha in res["comparacao"]}
    assert linhas["bpc (valor)"]["periodo_final"] is None
    assert linhas["bpc (valor)"]["variacao_absoluta"] is None
    # o total de benefícios fica parcial e perde o percentual; transferências não
    assert linhas["benefícios sociais (total)"]["variacao_percentual"] is None
    assert linhas["transferências da União (total)"]["variacao_percentual"] == 50.0
    assert any("bpc" in a for a in res["alertas"])
    assert res["parcial"] is True
    assert res["fonte"]["falhas"] >= 1


def test_comparar_periodos_municipio_mes_aberto_e_erro(cliente, gravador):
    _programar_municipio(gravador)
    hoje = dt.date.today()
    mes_atual = f"{hoje.year}{hoje.month:02d}"
    res = chamar("comparar_periodos_municipio", municipio="3205309",
                 mes_inicial="202510", mes_final=mes_atual)
    assert any("ainda está aberto" in a for a in res["alertas"])
    assert all(linha["variacao_percentual"] is None for linha in res["comparacao"])
    assert "dois meses diferentes" in chamar(
        "comparar_periodos_municipio", municipio="3205309",
        mes_inicial="202610", mes_final="10/2026")["_erro"]


def test_comparacao_exportacao_markdown_e_csv(cliente, gravador):
    _programar_orgao(gravador)
    res = chamar("comparar_gastos_orgao", ano_inicial=2024, ano_final=2025,
                 orgao_superior="26000", formato="markdown")
    conteudo = res["conteudo"]
    assert conteudo.startswith("# Portal da Transparência — comparação de gastos do órgão")
    assert "## Comparação entre períodos" in conteudo and "empenhado" in conteudo
    assert "## Fonte" in conteudo and "/api-de-dados/despesas/por-orgao" in conteudo
    assert res["parcial"] is False
    assert CHAVE not in json.dumps(res, ensure_ascii=False)

    _programar_municipio(gravador, falhar_bpc_em="202610")
    res = chamar("comparar_periodos_municipio", municipio="3205309",
                 mes_inicial="202510", mes_final="202610", formato="csv")
    assert res["parcial"] is True
    assert "bpc" in res["aviso"]
    assert "# Aviso:" in res["conteudo"]
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {linha["secao"] for linha in leitor}
    assert "Comparação entre períodos" in secoes
    assert any(linha["indicador"] == "transferências da União (total)"
               and linha["variacao_percentual"] == "50.0" for linha in leitor)
    assert CHAVE not in res["conteudo"]
