import csv
import datetime as dt
import io
import json
from zoneinfo import ZoneInfo

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

CHAVE = "chave-de-teste"
PROGRAMAS = {
    "novo-bolsa-familia": (2000.0, 10),
    "bpc": (1500.0, 3),
    "pe-de-meia": (300.0, 5),
    "gas-do-povo": (100.0, 2),
}


def _programar(gravador, vazio_transf_em=None, falhar_bpc_em=None, tudo_vazio=False):
    def transf(r):
        if r.url.params["pagina"] != "1" or tudo_vazio:
            return httpx.Response(200, json=[])
        mes = r.url.params["mesAno"]
        if vazio_transf_em == mes:
            return httpx.Response(200, json=[])
        if mes == "202512":
            itens = [("FPM", "2.000,00"), ("Saúde", "1.000,00")]
        else:
            itens = [("FPM", "1.000,00")]
        return httpx.Response(200, json=[
            {"valor": valor, "tipoTransferencia": {"nome": grupo}}
            for grupo, valor in itens])

    gravador.respostas["/api-de-dados/despesas/transferencias"] = transf
    for programa, (valor, quantidade) in PROGRAMAS.items():
        def responder(r, programa=programa, valor=valor, quantidade=quantidade):
            if tudo_vazio:
                return httpx.Response(200, json=[])
            if falhar_bpc_em == r.url.params["mesAno"] and programa == "bpc":
                return httpx.Response(500, text="falhou")
            return httpx.Response(200, json=[{"tipo": programa.upper(), "valor": valor,
                                               "quantidadeBeneficiados": quantidade}])

        gravador.respostas[f"/api-de-dados/{programa}-por-municipio"] = responder


def test_ano_completo_participacao_concentracao_e_ano_anterior(cliente, gravador):
    _programar(gravador)
    res = chamar("calendario_dinheiro_federal_cidade", municipio="Vitória, ES", ano=2025)
    assert res["municipio"]["codigo_ibge"] == "3205309"
    assert res["ano"] == 2025 and res["ano_anterior"] == 2024
    assert res["parcial"] is False and res["alertas"] == []
    assert "÷ total dos meses fechados comparáveis" in res["formula_participacao"]

    transf = res["transferencias"]
    assert transf["total_meses_comparaveis"] == 14000.0
    assert len(transf["meses"]) == 12 and transf["base_parcial"] is False
    dezembro = transf["meses"][11]
    assert dezembro["valor"] == 3000.0
    assert dezembro["participacao_percentual"] == 21.43
    concentracao = transf["concentracao"]
    assert concentracao["mes_maior"]["mes_ano"] == 202512
    assert concentracao["ultimo_trimestre"]["completo"] is True
    assert concentracao["ultimo_trimestre"]["participacao_percentual"] == 35.71
    assert concentracao["participacao_tres_maiores_percentual"] == 35.71
    composicao = {item["grupo"]: item for item in concentracao["composicao_mes_maior"]}
    assert composicao["FPM"]["participacao_no_mes_percentual"] == 66.67

    benef = res["beneficios"]
    # séries separadas: o total de benefícios não inclui transferências
    assert benef["total_meses_comparaveis"] == 46800.0
    assert benef["meses"][0]["valor"] == 3900.0
    assert benef["meses"][0]["participacao_percentual"] == 8.33
    assert benef["programas"]["bpc"]["total_meses_comparaveis"] == 18000.0
    assert "não somam pessoas únicas" in benef["observacao"]

    comp = res["comparacao_ano_anterior"]["transferencias"]
    assert comp["comparavel"] is True
    assert comp["total_ano_anterior_meses_comparados"] == 12000.0
    assert comp["variacao_absoluta"] == 2000.0
    assert comp["variacao_percentual"] == 16.67
    assert comp["participacao_ultimo_trimestre_ano_anterior_percentual"] == 25.0
    assert res["comparacao_ano_anterior"]["beneficios"]["variacao_percentual"] == 0.0
    assert res["cruzamento_sugerido"]["identificador"]["valor"] == "3205309"
    assert set(res["roteiro_perguntas"]) == {
        "cidadao", "auditor_independente", "sociedade_civil_organizada"}
    assert any("não prova" in item for item in res["limitacoes"])
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_cartao_compartilhavel_limite_e_linguagem(cliente, gravador):
    _programar(gravador)
    res = chamar("calendario_dinheiro_federal_cidade", municipio="3205309", ano=2025)
    cartao = res["cartao_compartilhavel"]
    assert len(cartao) <= res["limite_caracteres_cartao"] == 700
    assert "Vitória-ES" in cartao and "2025" in cartao
    assert "dezembro/2025" in cartao and "Fonte:" in cartao
    assert "https://gersonfreire.github.io/" in cartao
    assert "não foram somados" in cartao
    for proibida in ("irregular", "fraude", "desvio", "recomendo", "deve ser investigado"):
        assert proibida not in cartao.lower()


def test_mes_ausente_e_falha_nunca_viram_zero_e_omitem_percentual(cliente, gravador):
    _programar(gravador, vazio_transf_em="202503", falhar_bpc_em="202506")
    res = chamar("calendario_dinheiro_federal_cidade", municipio="3205309", ano=2025)
    transf = res["transferencias"]
    marco = transf["meses"][2]
    assert marco["estado"] == "vazio" and marco["valor"] is None
    assert transf["base_parcial"] is True
    assert transf["meses_fechados_sem_dado_comparavel"] == [202503]
    assert all(linha["participacao_percentual"] is None for linha in transf["meses"])
    assert transf["concentracao"]["mes_maior"]["participacao_percentual"] is None
    assert transf["concentracao"]["ultimo_trimestre"]["participacao_percentual"] is None

    benef = res["beneficios"]
    junho = benef["meses"][5]
    assert junho["estado"] == "erro" and junho["valor"] is None
    assert "bpc" in junho["observacao_participacao"]
    assert benef["programas"]["bpc"]["meses"][5]["estado"] == "erro"
    assert all(linha["participacao_percentual"] is None for linha in benef["meses"])

    comp = res["comparacao_ano_anterior"]["transferencias"]
    assert comp["comparavel"] is False and comp["variacao_percentual"] is None
    assert len(comp["meses_comparados"]) == 11
    assert "parcial" in comp["observacao"]
    assert res["parcial"] is True
    assert any("202503" in alerta and "nunca como zero" in alerta
               for alerta in res["alertas"])
    assert "parcial" in res["cartao_compartilhavel"].lower()
    assert res["fonte"]["falhas"] >= 1


def test_base_vazia_sem_total_nem_comparacao(cliente, gravador):
    _programar(gravador, tudo_vazio=True)
    res = chamar("calendario_dinheiro_federal_cidade", municipio="3205309", ano=2025)
    for serie in (res["transferencias"], res["beneficios"]):
        assert serie["total_meses_comparaveis"] is None
        assert serie["concentracao"]["mes_maior"] is None
        assert all(linha["valor"] is None for linha in serie["meses"])
    comp = res["comparacao_ano_anterior"]["transferencias"]
    assert comp["comparavel"] is False and comp["variacao_absoluta"] is None
    assert "indisponível" in comp["observacao"]
    assert res["parcial"] is True
    assert len(res["cartao_compartilhavel"]) <= 700


def test_ano_parcial_aberto_fora_do_total(cliente, gravador):
    _programar(gravador)
    hoje = dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    res = chamar("calendario_dinheiro_federal_cidade", municipio="3205309", ano=hoje.year)
    assert res["periodo"]["ano_aberto"] is True
    assert res["parcial"] is True
    mes_atual = hoje.year * 100 + hoje.month
    assert mes_atual not in res["periodo"]["meses_fechados"]
    linha_atual = res["transferencias"]["meses"][hoje.month - 1]
    assert linha_atual["estado"] == "aberto"
    assert linha_atual["participacao_percentual"] is None
    for linha in res["transferencias"]["meses"][hoje.month:]:
        assert linha["estado"] == "futuro" and linha["valor"] is None
    # meses futuros não são consultados
    consultados = {c.url.params["mesAno"] for c in gravador.chamadas}
    assert all(int(mes) <= mes_atual for mes in consultados)


def test_exportacao_markdown_e_csv_com_fonte_e_parcialidade(cliente, gravador):
    _programar(gravador, vazio_transf_em="202503")
    res = chamar("calendario_dinheiro_federal_cidade", municipio="3205309", ano=2025,
                 formato="markdown")
    conteudo = res["conteudo"]
    assert conteudo.startswith(
        "# Portal da Transparência — calendário do dinheiro federal na minha cidade")
    assert "## Transferências da União — mês a mês" in conteudo
    assert "## Benefícios sociais por programa — mês a mês" in conteudo
    assert "## Cartão compartilhável" in conteudo
    assert "## Fonte" in conteudo and "/api-de-dados/despesas/transferencias" in conteudo
    assert res["parcial"] is True and "202503" in conteudo
    assert CHAVE not in conteudo

    res = chamar("calendario_dinheiro_federal_cidade", municipio="3205309", ano=2025,
                 formato="csv")
    assert res["parcial"] is True and "# Aviso:" in res["conteudo"]
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {linha["secao"] for linha in leitor}
    assert "Transferências da União — mês a mês" in secoes
    assert "Cartão compartilhável" in secoes
    assert CHAVE not in res["conteudo"]
