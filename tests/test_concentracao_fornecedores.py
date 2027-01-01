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
CAMPOS = {"municipio": "Vitória, ES", "mes_inicio": "01/2025",
          "mes_fim": "12/2025"}


def _item(nome, cnpj, valor, orgao="Ministério da Saúde"):
    return {"nomePessoa": nome, "codigoPessoa": cnpj, "valor": valor,
            "nomeOrgaoSuperior": orgao, "tipoPessoa": "JURÍDICA"}


def _programar(gravador, itens, falhar=False):
    def responder(r):
        if falhar:
            return httpx.Response(500, text="falhou")
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=itens)

    gravador.respostas["/api-de-dados/despesas/recursos-recebidos"] = responder


def test_concentracao_alta_denominador_hhi_e_cruzamento(cliente, gravador):
    _programar(gravador, [
        _item("EMPRESA A", "11111111000111", "500,00"),
        _item("EMPRESA A", "11111111000111", "300,00", "Ministério da Educação"),
        _item("EMPRESA B", "22222222000122", "100,00"),
        _item("EMPRESA C", "33333333000133", 100.0),
        # pessoa física e código SIAFI ficam fora do denominador
        {"nomePessoa": "PESSOA FISICA", "codigoPessoa": "12345678909",
         "valor": "999,00"},
        {"nomePessoa": "ENTE", "codigoPessoa": "123456", "valor": "888,00"},
    ])
    res = chamar("concentracao_fornecedores_cidade", **CAMPOS)
    assert res["municipio"]["codigo_ibge"] == "3205309"
    assert res["estado"] == "com_dados" and res["parcial"] is False
    assert res["denominador"]["valor"] == 1000.0
    assert res["denominador"]["registros_cnpj"] == 4
    fora = res["denominador"]["registros_fora_do_denominador"]
    assert fora == {"pessoa_fisica_cpf": 1, "outro_codigo": 1, "sem_codigo": 0}
    assert res["denominador"]["valor_fora_do_denominador"] == 1887.0
    assert "PESSOA FISICA" not in json.dumps(res, ensure_ascii=False)
    assert "12345678909" not in json.dumps(res, ensure_ascii=False)

    concentracao = res["concentracao"]
    assert concentracao["numero_fornecedores"] == 3
    assert concentracao["participacao_5_maiores_percentual"] == 100.0
    assert concentracao["participacao_10_maiores_percentual"] == 100.0
    assert concentracao["indice_hhi"] == 6600.0
    assert concentracao["numero_efetivo_fornecedores"] == 1.52
    assert "HHI" in res["formula_concentracao"]
    assert "denominador" in res["formula_concentracao"]

    maior = res["maiores_fornecedores"][0]
    assert maior["nome"] == "EMPRESA A" and maior["valor"] == 800.0
    assert maior["registros"] == 2
    assert maior["participacao_percentual"] == 80.0
    assert maior["cnpj"] == "11111111000111"
    cruz = maior["cruzamento_sugerido"]
    assert cruz["identificador"] == {"tipo": "cnpj", "valor": "11111111000111"}
    assert cruz["projeto_irmao"] == "preco-na-bomba-mcp"
    assert res["cruzamento_sugerido"]["identificador"]["valor"] == "3205309"
    assert set(res["roteiro_perguntas"]) == {
        "cidadao", "auditor_independente", "sociedade_civil_organizada"}
    assert any("não prova" in item for item in res["limitacoes"])
    params = gravador.chamadas[0].url.params
    assert params["codigoIBGE"] == "3205309"
    assert params["mesAnoInicio"] == "01/2025" and params["mesAnoFim"] == "12/2025"
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_concentracao_baixa(cliente, gravador):
    _programar(gravador, [
        _item(f"EMPRESA {i:02d}", f"{i:014d}", 50.0) for i in range(1, 21)])
    res = chamar("concentracao_fornecedores_cidade", **CAMPOS)
    concentracao = res["concentracao"]
    assert concentracao["numero_fornecedores"] == 20
    assert concentracao["participacao_5_maiores_percentual"] == 25.0
    assert concentracao["participacao_10_maiores_percentual"] == 50.0
    assert concentracao["indice_hhi"] == 500.0
    assert concentracao["numero_efetivo_fornecedores"] == 20.0
    assert len(res["maiores_fornecedores"]) == 10


def test_empate_no_corte_ordenacao_estavel(cliente, gravador):
    _programar(gravador, [
        _item(nome, f"{i:014d}", 100.0)
        for i, nome in enumerate(
            ["GAMA", "ALFA", "FOXTROT", "BRAVO", "ECHO", "CHARLIE", "DELTA"],
            start=1)])
    res = chamar("concentracao_fornecedores_cidade", **CAMPOS)
    assert [f["nome"] for f in res["maiores_fornecedores"]] == [
        "ALFA", "BRAVO", "CHARLIE", "DELTA", "ECHO", "FOXTROT", "GAMA"]
    assert res["concentracao"]["empate_no_corte_5"] is True
    assert res["concentracao"]["participacao_5_maiores_percentual"] == 71.43


def test_parcialidade_mais_paginas_omite_percentual_e_hhi(cliente, gravador):
    paginas = {
        "1": [_item("EMPRESA A", "11111111000111", 800.0),
              _item("EMPRESA B", "22222222000122", 100.0)],
        "2": [_item("EMPRESA C", "33333333000133", 100.0),
              _item("EMPRESA D", "44444444000144", 50.0)],
    }
    gravador.respostas["/api-de-dados/despesas/recursos-recebidos"] = (
        lambda r: httpx.Response(200, json=paginas[r.url.params["pagina"]]))
    res = chamar("concentracao_fornecedores_cidade", paginas=2, **CAMPOS)
    assert res["cobertura"]["pode_haver_mais"] is True
    assert res["parcial"] is True
    assert any("mais páginas" in motivo for motivo in res["parcial_motivos"])
    concentracao = res["concentracao"]
    assert concentracao["participacao_5_maiores_percentual"] is None
    assert concentracao["indice_hhi"] is None
    assert concentracao["numero_efetivo_fornecedores"] is None
    assert all(f["participacao_percentual"] is None
               for f in res["maiores_fornecedores"])
    # valores absolutos lidos continuam disponíveis, sem virar concentração
    assert res["denominador"]["valor"] == 1050.0
    assert "%" not in res["cartao_compartilhavel"]
    assert "parcial" in res["cartao_compartilhavel"].lower()


def test_base_vazia_e_erro_nunca_viram_zero(cliente, gravador):
    _programar(gravador, [])
    res = chamar("concentracao_fornecedores_cidade", **CAMPOS)
    assert res["estado"] == "vazio"
    assert res["denominador"]["valor"] is None
    assert res["concentracao"]["numero_fornecedores"] is None
    assert res["concentracao"]["indice_hhi"] is None
    assert res["maiores_fornecedores"] == []
    assert "sem concentração" in res["cartao_compartilhavel"]
    assert res["parcial"] is True

    _programar(gravador, [], falhar=True)
    res = chamar("concentracao_fornecedores_cidade", **CAMPOS)
    assert res["estado"] == "erro"
    assert res["denominador"]["valor"] is None
    assert res["concentracao"]["participacao_5_maiores_percentual"] is None
    assert res["fonte"]["falhas"] >= 1
    assert "indisponível" in res["cartao_compartilhavel"]


def test_valor_negativo_ou_sem_valor_omite_percentual(cliente, gravador):
    _programar(gravador, [
        _item("EMPRESA A", "11111111000111", 1000.0),
        _item("EMPRESA B", "22222222000122", -100.0),
    ])
    res = chamar("concentracao_fornecedores_cidade", **CAMPOS)
    assert res["concentracao"]["indice_hhi"] is None
    assert any("negativo" in motivo for motivo in res["parcial_motivos"])

    _programar(gravador, [
        _item("EMPRESA A", "11111111000111", 1000.0),
        {"nomePessoa": "EMPRESA B", "codigoPessoa": "22222222000122"},
    ])
    res = chamar("concentracao_fornecedores_cidade", **CAMPOS)
    assert res["denominador"]["registros_cnpj_sem_valor_numerico"] == 1
    assert res["concentracao"]["participacao_5_maiores_percentual"] is None


def test_cartao_limite_e_linguagem(cliente, gravador):
    _programar(gravador, [
        _item("EMPRESA " + "X" * 300, "11111111000111", 800.0),
        _item("EMPRESA B", "22222222000122", 200.0),
    ])
    res = chamar("concentracao_fornecedores_cidade", **CAMPOS)
    cartao = res["cartao_compartilhavel"]
    assert len(cartao) <= res["limite_caracteres_cartao"] == 700
    assert "Vitória-ES" in cartao and "Fonte:" in cartao
    assert "https://gersonfreire.github.io/" in cartao
    for proibida in ("irregularidade comprovada", "fraude", "desvio",
                     "suspeito", "deve ser investigado"):
        assert proibida not in cartao.lower()


def test_periodo_padrao_12_meses_fechados(cliente, gravador):
    _programar(gravador, [_item("EMPRESA A", "11111111000111", 10.0)])
    res = chamar("concentracao_fornecedores_cidade", municipio="3205309")
    hoje = dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    mes_atual = hoje.year * 100 + hoje.month
    assert res["periodo"]["meses"] == 12
    assert res["periodo"]["mes_fim"] < mes_atual
    assert res["periodo"]["periodo_aberto"] is False


def test_exportacao_markdown_e_csv_com_fonte_e_limites(cliente, gravador):
    _programar(gravador, [
        _item("EMPRESA A", "11111111000111", 800.0),
        _item("EMPRESA B", "22222222000122", 200.0),
    ])
    res = chamar("concentracao_fornecedores_cidade", formato="markdown", **CAMPOS)
    conteudo = res["conteudo"]
    assert conteudo.startswith(
        "# Portal da Transparência — concentração de fornecedores")
    assert "## Denominador" in conteudo
    assert "## Maiores fornecedores com CNPJ" in conteudo
    assert "11111111000111" in conteudo
    assert "## Limitações" in conteudo
    assert "## Fonte" in conteudo
    assert "/api-de-dados/despesas/recursos-recebidos" in conteudo
    assert CHAVE not in conteudo

    res = chamar("concentracao_fornecedores_cidade", formato="csv", **CAMPOS)
    linhas = [linha for linha in res["conteudo"].splitlines()
              if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {linha["secao"] for linha in leitor}
    assert "Maiores fornecedores com CNPJ" in secoes
    assert "Denominador" in secoes
    assert CHAVE not in res["conteudo"]
