import csv
import io
import json

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

CHAVE = "chave-de-teste"
# referência 202610, mês anterior 202609, mesmo mês do ano anterior 202510
TRANSFERENCIAS = {
    "202510": [("FPM", "8.000,00"), ("Saúde", "2.000,00")],
    "202609": [("FPM", "10.000,00"), ("Saúde", "2.000,00"), ("Novo grupo", "0,00")],
    "202610": [("FPM", "15.000,00"), ("Saúde", "2.040,00"), ("Novo grupo", "3.000,00")],
}
PROGRAMAS = {
    "novo-bolsa-familia": {"202510": (1800.0, 9), "202609": (2000.0, 10), "202610": (2200.0, 11)},
    "bpc": {"202510": (1500.0, 3), "202609": (1500.0, 3), "202610": (1500.0, 3)},
    "pe-de-meia": {"202510": (300.0, 5), "202609": (300.0, 5), "202610": (300.0, 5)},
    "gas-do-povo": {"202510": (100.0, 2), "202609": (100.0, 2), "202610": (100.0, 2)},
}


def _programar(gravador, falhar_bpc_em=None, vazio_em=None):
    def transf(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        mes = r.url.params["mesAno"]
        if vazio_em == mes:
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[
            {"valor": valor, "tipoTransferencia": {"nome": grupo}}
            for grupo, valor in TRANSFERENCIAS.get(mes, [])])

    gravador.respostas["/api-de-dados/despesas/transferencias"] = transf
    for programa, por_mes in PROGRAMAS.items():
        def responder(r, programa=programa, por_mes=por_mes):
            mes = r.url.params["mesAno"]
            if falhar_bpc_em == mes and programa == "bpc":
                return httpx.Response(500, text="falhou")
            valor, quantidade = por_mes.get(mes, (0.0, 0))
            return httpx.Response(200, json=[{"tipo": programa.upper(), "valor": valor,
                                               "quantidadeBeneficiados": quantidade}])

        gravador.respostas[f"/api-de-dados/{programa}-por-municipio"] = responder


def test_o_que_mudou_mensal_e_interanual(cliente, gravador):
    _programar(gravador)
    res = chamar("o_que_mudou_na_cidade", municipio="Vitória, ES", mes_ano="10/2026")
    assert res["municipio"]["codigo_ibge"] == "3205309"
    assert res["meses_comparados"] == {"referencia": 202610, "mes_anterior": 202609,
                                       "mesmo_mes_ano_anterior": 202510}
    mensal = res["comparacoes"]["mensal"]
    linhas = {linha["indicador"]: linha for linha in mensal["transferencias_por_grupo"]}
    fpm = linhas["Transferências — FPM"]
    assert (fpm["mes_base"], fpm["valor_base"], fpm["valor_referencia"]) == (202609, 10000.0, 15000.0)
    assert fpm["variacao_absoluta"] == 5000.0 and fpm["variacao_percentual"] == 50.0
    assert fpm["relevante"] is True
    assert "202609" in mensal["base_de_comparacao"] or "setembro/2026" in mensal["base_de_comparacao"]
    # base zero explícita: sem percentual, mas entra nas maiores mudanças
    novo = linhas["Transferências — Novo grupo"]
    assert novo["valor_base"] == 0.0 and novo["variacao_percentual"] is None
    assert "zero" in novo["observacao"] and novo["relevante"] is True
    # estabilidade declarada, sem virar alarme
    estaveis = {linha["indicador"] for linha in mensal["o_que_nao_mudou"]}
    assert "Transferências — Saúde" in estaveis and "BPC (valor)" in estaveis
    assert mensal["maiores_mudancas"][0]["indicador"] == "Transferências — FPM"
    interanual = {linha["indicador"]: linha
                  for linha in res["comparacoes"]["interanual"]["transferencias_por_grupo"]}
    assert interanual["Transferências — FPM"]["variacao_percentual"] == 87.5
    benef = {linha["indicador"]: linha for linha in mensal["beneficios_por_programa"]}
    assert benef["Novo Bolsa Família (beneficiários somados)"]["variacao_absoluta"] == 1
    assert "mais de um programa" in benef["Novo Bolsa Família (beneficiários somados)"]["observacao"]
    assert res["parcial"] is False and res["alertas"] == []
    assert res["fonte"]["consultas"] and not res["fonte"].get("falhas")
    assert res["cruzamento_sugerido"]["identificador"]["valor"] == "3205309"
    assert set(res["roteiro_acompanhamento"]) == {
        "cidadao", "auditor_independente", "sociedade_civil_organizada"}
    assert any("não prova" in item for item in res["limitacoes"])
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_cartao_compartilhavel_limite_e_linguagem(cliente, gravador):
    _programar(gravador)
    res = chamar("o_que_mudou_na_cidade", municipio="3205309", mes_ano="2026-10")
    cartao = res["cartao_compartilhavel"]
    assert len(cartao) <= res["limite_caracteres_cartao"] == 700
    assert "Vitória-ES" in cartao and "outubro/2026" in cartao
    assert "setembro/2026" in cartao and "outubro/2025" in cartao
    assert "FPM" in cartao and "Fonte:" in cartao
    assert "https://gersonfreire.github.io/" in cartao
    assert "não foram somados" in cartao
    for proibida in ("irregular", "fraude", "desvio", "recomendo", "deve ser investigado"):
        assert proibida not in cartao.lower()


def test_secao_indisponivel_nunca_vira_zero_nem_estabilidade(cliente, gravador):
    _programar(gravador, falhar_bpc_em="202610")
    res = chamar("o_que_mudou_na_cidade", municipio="3205309", mes_ano="202610")
    mensal = res["comparacoes"]["mensal"]
    assert any("BPC" in item["categoria"] for item in mensal["secoes_indisponiveis"])
    assert all("BPC" not in linha["indicador"] for linha in mensal["o_que_nao_mudou"])
    assert all("BPC" not in linha["indicador"] for linha in mensal["beneficios_por_programa"])
    assert res["parcial"] is True
    assert any("bpc" in motivo for motivo in res["parcial_motivos"])
    assert "parcial" in res["cartao_compartilhavel"].lower()
    assert res["fonte"]["falhas"] >= 1

    _programar(gravador, vazio_em="202609")
    res = chamar("o_que_mudou_na_cidade", municipio="3205309", mes_ano="202610")
    mensal = res["comparacoes"]["mensal"]
    assert mensal["transferencias_por_grupo"] == []
    assert any("transferências" in item["categoria"] for item in mensal["secoes_indisponiveis"])
    assert any("nunca como zero" in alerta for alerta in res["alertas"])
    # a comparação interanual, com os dois meses presentes, continua de pé
    assert res["comparacoes"]["interanual"]["transferencias_por_grupo"]


def test_exportacao_markdown_e_csv_com_fonte_e_parcialidade(cliente, gravador):
    _programar(gravador, falhar_bpc_em="202610")
    res = chamar("o_que_mudou_na_cidade", municipio="3205309", mes_ano="202610",
                 formato="markdown")
    conteudo = res["conteudo"]
    assert conteudo.startswith("# Portal da Transparência — o que mudou na minha cidade")
    assert "## Maiores mudanças — mês anterior" in conteudo
    assert "## Cartão compartilhável" in conteudo
    assert "## Fonte" in conteudo and "/api-de-dados/despesas/transferencias" in conteudo
    assert res["parcial"] is True and "bpc" in conteudo
    assert CHAVE not in conteudo

    res = chamar("o_que_mudou_na_cidade", municipio="3205309", mes_ano="202610",
                 formato="csv")
    assert res["parcial"] is True and "# Aviso:" in res["conteudo"]
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {linha["secao"] for linha in leitor}
    assert "Maiores mudanças — mês anterior" in secoes
    assert "Cartão compartilhável" in secoes
    assert CHAVE not in res["conteudo"]
