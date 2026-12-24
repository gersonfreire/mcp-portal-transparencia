"""Exportação em Markdown e CSV (formato nas ferramentas de lista)."""

import csv
import io
import json
from dataclasses import replace

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import exportacao

from .conftest import chamar

CHAVE = "chave-de-teste"
FONTE = {
    "api": "API de Dados do Portal da Transparência (CGU)",
    "documentacao": "https://portaldatransparencia.gov.br/api-de-dados",
    "consultas": [{
        "consulta": "/api-de-dados/contratos",
        "parametros": {"codigoOrgao": "26000"},
        "url": "https://api.portaldatransparencia.gov.br/api-de-dados/contratos?codigoOrgao=26000&pagina=1",
        "consultado_em": "2026-12-22T21:00:00-03:00",
        "resultado": "ok",
        "registros": 2,
    }],
}
ITENS = [
    {"id": 1, "objeto": "Compra | venda", "valorInicial": 1234.56, "orgao": {"nome": "MEC", "codigo": "26000"}},
    {"id": 2, "objeto": "Serviço\ncontinuado", "valorInicial": 10.0, "orgao": {"nome": "MEC"}, "extra": [1, 2]},
]


def test_markdown_com_titulo_parametros_fonte_e_tabela():
    texto = exportacao.para_markdown("Contratos", {"codigoOrgao": "26000"}, ITENS, FONTE)
    assert texto.startswith("# Contratos\n")
    assert "## Parâmetros da consulta" in texto and "| codigoOrgao | 26000 |" in texto
    assert "## Fonte" in texto and "/api-de-dados/contratos" in texto
    assert "consultado em: 2026-12-22T21:00:00-03:00" in texto
    assert "## Registros (2)" in texto
    assert "Compra \\| venda" in texto  # pipe escapado não quebra a tabela
    assert "Serviço<br>continuado" in texto
    assert "| orgao.nome |" in texto or "orgao.nome" in texto.splitlines()[-3]
    assert "1234.56" in texto and "1.234,56" not in texto


def test_csv_cabecalho_estavel_aninhado_e_numero_cru():
    texto = exportacao.para_csv(ITENS, FONTE)
    linhas = [linha for linha in texto.splitlines() if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    assert list(leitor[0]) == ["id", "objeto", "valorInicial", "orgao.nome", "orgao.codigo", "extra"]
    assert leitor[0]["valorInicial"] == "1234.56"  # número cru, sem formatação de moeda
    assert leitor[0]["orgao.nome"] == "MEC"
    assert leitor[1]["extra"] == "[1,2]"
    assert texto.startswith("# Fonte: API de Dados do Portal da Transparência (CGU)\n")
    assert "# Consulta: /api-de-dados/contratos" in texto


def test_lista_vazia_exporta_sem_erro():
    md = exportacao.para_markdown("Contratos", {}, [], FONTE)
    assert "## Registros (0)" in md and "Nenhum registro retornado" in md
    texto_csv = exportacao.para_csv([], FONTE)
    assert "Nenhum registro retornado" in texto_csv


def test_formato_markdown_na_ferramenta(cliente, gravador):
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(
        200, json=[{"id": 7, "objeto": "Compra", "valorInicial": "1.234,56"}])
    res = chamar("listar_contratos", codigo_orgao="26000", formato="markdown")
    assert res["formato"] == "markdown" and res["registros"] == 1
    # Página não vazia: pode haver mais registros, e o aviso vai no conteúdo.
    assert res["parcial"] is True and "Pode haver mais registros" in res["conteudo"]
    conteudo = res["conteudo"]
    assert conteudo.startswith("# ")
    assert "## Fonte" in conteudo and "/api-de-dados/contratos" in conteudo
    assert "1234.56" in conteudo  # valor convertido para número antes de exportar
    assert res["fonte"]["consultas"][0]["consulta"] == "/api-de-dados/contratos"
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_formato_csv_na_ferramenta(cliente, gravador):
    gravador.respostas["/api-de-dados/despesas/transferencias"] = lambda r: httpx.Response(
        200, json=[{"municipio": "Vitória", "valor": "9.876,54"}])
    res = chamar("transferencias", mes_ano="202610", formato="csv")
    assert res["formato"] == "csv" and res["parcial"] is True
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    assert linhas[0] == "municipio,valor"
    assert linhas[1] == "Vitória,9876.54"
    assert CHAVE not in res["conteudo"]


def test_exportacao_parcial_quando_ha_proxima_pagina(cliente, gravador):
    # Página cheia (mesmo tamanho nas duas leituras) indica que pode haver mais.
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(
        200, json=[{"id": 1}, {"id": 2}])
    res = chamar("listar_contratos", codigo_orgao="26000", paginas=2, formato="markdown")
    assert res["parcial"] is True
    assert "Aviso" in res["conteudo"] and "próxima página" in res["conteudo"]
    assert "próxima página" in res["aviso"]


def test_exportacao_cortada_pelo_limite_sinaliza_no_conteudo(cliente, gravador):
    cliente.config = replace(cliente.config, max_caracteres=5_000)
    itens = [{"id": n, "objeto": "x" * 200} for n in range(50)]
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=itens)
    res = chamar("listar_contratos", codigo_orgao="26000", formato="csv")
    assert res["parcial"] is True
    assert 0 < res["registros"] < 50
    assert "# Aviso:" in res["conteudo"] and "Exportação parcial:" in res["conteudo"]
    assert f"{res['registros']} de 50 registros" in res["conteudo"]
    assert len(res["conteudo"]) <= 5_000


def test_formato_json_padrao_nao_muda_a_resposta(cliente, gravador):
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 7}])
    res = chamar("listar_contratos", codigo_orgao="26000")
    assert res["itens"] == [{"id": 7}]
    assert "conteudo" not in res and "formato" not in res and "parcial" not in res
    res = chamar("listar_contratos", codigo_orgao="26000", formato="json")
    assert res["itens"] == [{"id": 7}] and "conteudo" not in res


def test_consultar_endpoint_exporta_lista_e_item_unico(cliente, gravador):
    gravador.respostas["/api-de-dados/ceis"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    res = chamar("consultar_endpoint", caminho="/api-de-dados/ceis", formato="csv")
    assert res["registros"] == 1 and "id\n1" in res["conteudo"]

    gravador.respostas["/api-de-dados/pessoa-juridica"] = lambda r: httpx.Response(
        200, json={"cnpj": "12345678000199", "razaoSocial": "EMPRESA X"})
    res = chamar("consultar_endpoint", caminho="/api-de-dados/pessoa-juridica",
                 parametros={"cnpj": "12345678000199"}, formato="markdown")
    assert res["registros"] == 1 and "EMPRESA X" in res["conteudo"]
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def _so_primeira_pagina(itens):
    return lambda r: httpx.Response(200, json=itens if r.url.params.get("pagina") == "1" else [])


def test_verificar_sancoes_markdown_por_cadastro(cliente, gravador):
    gravador.respostas["/api-de-dados/ceis"] = _so_primeira_pagina(
        [{"id": 1, "nomeSancionado": "EMPRESA X"}])
    res = chamar("verificar_sancoes", cpf_cnpj="12.345.678/0001-90", formato="markdown")
    assert res["formato"] == "markdown"
    conteudo = res["conteudo"]
    assert conteudo.startswith("# Portal da Transparência — verificação de sanções")
    assert "| documento | 12345678000190 |" in conteudo
    assert "## Sanções — CEIS (1)" in conteudo and "EMPRESA X" in conteudo
    assert "## Sanções — CNEP (0)" in conteudo
    assert "## Fonte" in conteudo and "/api-de-dados/ceis" in conteudo
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_verificar_sancoes_csv_com_coluna_secao_e_falha_parcial(cliente, gravador):
    gravador.respostas["/api-de-dados/ceis"] = _so_primeira_pagina(
        [{"id": 1, "nomeSancionado": "EMPRESA X"}])
    gravador.respostas["/api-de-dados/cnep"] = lambda r: httpx.Response(500, json={})
    res = chamar("verificar_sancoes", cpf_cnpj="12345678000190", formato="csv")
    assert res["parcial"] is True
    assert "CNEP" in res["aviso"] and "falhou" in res["aviso"]
    assert "# Aviso:" in res["conteudo"] and "CNEP" in res["conteudo"]
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    assert leitor[0]["secao"] == "Sanções — CEIS" and leitor[0]["nomeSancionado"] == "EMPRESA X"
    assert any(linha["secao"] == "Sanções — CNEP" and linha["erro"] for linha in leitor)
    assert CHAVE not in res["conteudo"]


def test_resumir_consulta_markdown_e_csv(cliente, gravador):
    gravador.respostas["/api-de-dados/contratos"] = _so_primeira_pagina([
        {"fornecedor": {"nome": "A"}, "valorInicial": "1.000,00"},
        {"fornecedor": {"nome": "A"}, "valorInicial": "500,00"},
        {"fornecedor": {"nome": "B"}, "valorInicial": "10,00"},
    ])
    res = chamar("resumir_consulta", endpoint="/contratos", agrupar_por="fornecedor.nome",
                 formato="markdown")
    conteudo = res["conteudo"]
    assert conteudo.startswith("# Portal da Transparência — resumo agrupado")
    assert "## Grupos (2)" in conteudo and "1500.0" in conteudo
    assert "## Totais gerais dos registros lidos" in conteudo
    assert "## Fonte" in conteudo
    assert CHAVE not in json.dumps(res, ensure_ascii=False)

    res = chamar("resumir_consulta", endpoint="/contratos", agrupar_por="fornecedor.nome",
                 formato="csv")
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    assert leitor[0]["secao"] == "Grupos" and leitor[0]["fornecedor.nome"] == "A"


def _programar_dossie(gravador, falhar_contratos=False):
    gravador.respostas["/api-de-dados/pessoa-juridica"] = lambda r: httpx.Response(
        200, json={"cnpj": "12345678000199", "razaoSocial": "EMPRESA X"})
    gravador.respostas["/api-de-dados/ceis"] = _so_primeira_pagina(
        [{"id": 9, "nomeSancionado": "EMPRESA X"}])
    if falhar_contratos:
        gravador.respostas["/api-de-dados/contratos/cpf-cnpj"] = lambda r: httpx.Response(500, json={})
    else:
        gravador.respostas["/api-de-dados/contratos/cpf-cnpj"] = _so_primeira_pagina([{
            "id": 7, "numero": "1/2026", "objeto": "Compra", "dataAssinatura": "2026-01-10",
            "dataFimVigencia": "2099-01-10", "valorFinalCompra": "2.000,00",
            "unidadeGestora": {"orgaoMaximo": {"nome": "MEC"}},
        }])
    gravador.respostas["/api-de-dados/despesas/recursos-recebidos"] = _so_primeira_pagina(
        [{"nomeOrgaoSuperior": "MEC", "valor": "3.000,00"}])


def test_dossie_markdown_por_secoes(cliente, gravador):
    _programar_dossie(gravador)
    res = chamar("dossie_fornecedor", cnpj="12.345.678/0001-99", formato="markdown")
    conteudo = res["conteudo"]
    assert conteudo.startswith("# Portal da Transparência — dossiê do fornecedor")
    assert "## Alertas" in conteudo and "CEIS" in conteudo
    assert "## Cadastro (1)" in conteudo and "EMPRESA X" in conteudo
    assert "## Sanções — CEIS (1)" in conteudo
    assert "## Contratos — resumo" in conteudo and "## Contratos — mais recentes (1)" in conteudo
    assert "## Recursos recebidos — por órgão superior (1)" in conteudo
    assert "## Fonte" in conteudo and "/api-de-dados/pessoa-juridica" in conteudo
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_dossie_csv_com_falha_parcial_no_conteudo(cliente, gravador):
    _programar_dossie(gravador, falhar_contratos=True)
    res = chamar("dossie_fornecedor", cnpj="12345678000199", formato="csv")
    assert res["parcial"] is True
    assert "contratos" in res["aviso"] and "falhou" in res["aviso"]
    assert "# Aviso:" in res["conteudo"]
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {linha["secao"] for linha in leitor}
    assert "Cadastro" in secoes and "Contratos" in secoes
    assert any(linha["secao"] == "Contratos" and linha["erro"] for linha in leitor)
    assert CHAVE not in res["conteudo"]


def test_beneficios_por_municipio_exporta_totais(cliente, gravador):
    gravador.respostas["/api-de-dados/novo-bolsa-familia-por-municipio"] = lambda r: httpx.Response(
        200, json=[{"municipio": {"nomeIBGE": "Vitória"}, "valor": "9.876,54",
                    "quantidadeBeneficiados": 100}])
    res = chamar("beneficios_por_municipio", programa="novo-bolsa-familia", mes_ano="202610",
                 codigo_ibge="3205309", formato="csv")
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    assert linhas[0] == "municipio.nomeIBGE,valor,quantidadeBeneficiados"
    assert linhas[1] == "Vitória,9876.54,100"
    assert CHAVE not in res["conteudo"]


def _programar_panorama(gravador, falhar_bpc=False):
    gravador.respostas["/api-de-dados/despesas/transferencias"] = _so_primeira_pagina([
        {"valor": "1.000,00", "tipoTransferencia": {"nome": "FPM"}, "orgao": {"nome": "MINISTERIO A"}},
    ])
    for programa in ("novo-bolsa-familia", "bpc", "pe-de-meia", "gas-do-povo"):
        caminho = f"/api-de-dados/{programa}-por-municipio"
        if programa == "bpc" and falhar_bpc:
            gravador.respostas[caminho] = lambda r: httpx.Response(500, json={})
        else:
            gravador.respostas[caminho] = _so_primeira_pagina(
                [{"tipo": programa.upper(), "valor": "100,00", "quantidadeBeneficiados": 2}])
    gravador.respostas["/api-de-dados/despesas/recursos-recebidos"] = _so_primeira_pagina(
        [{"nomePessoa": "PREFEITURA", "valor": "900,00"}])


def test_panorama_markdown_por_secoes(cliente, gravador):
    _programar_panorama(gravador)
    res = chamar("panorama_municipio", municipio="Vitória, ES", mes_ano="2026-10", formato="markdown")
    conteudo = res["conteudo"]
    assert conteudo.startswith("# Portal da Transparência — panorama do município")
    assert "Vitória-ES (3205309)" in conteudo
    assert "## Transferências da União — por tipo (1)" in conteudo and "FPM" in conteudo
    assert "## Benefícios sociais — totais por programa (4)" in conteudo
    assert "novo-bolsa-familia" in conteudo and "gas-do-povo" in conteudo
    assert "## Maiores favorecidos (1)" in conteudo and "PREFEITURA" in conteudo
    assert "## Fonte" in conteudo and "/api-de-dados/despesas/transferencias" in conteudo
    assert res["parcial"] is False
    assert CHAVE not in json.dumps(res, ensure_ascii=False)


def test_panorama_csv_com_falha_parcial_no_conteudo(cliente, gravador):
    _programar_panorama(gravador, falhar_bpc=True)
    res = chamar("panorama_municipio", municipio="3205309", mes_ano="2026-10", formato="csv")
    assert res["parcial"] is True
    assert "bpc" in res["aviso"] and "falhou" in res["aviso"]
    assert "# Aviso:" in res["conteudo"]
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {linha["secao"] for linha in leitor}
    assert "Benefícios sociais — totais por programa" in secoes
    assert any(linha["programa"] == "bpc" and linha["erro"] for linha in leitor)
    assert CHAVE not in res["conteudo"]
