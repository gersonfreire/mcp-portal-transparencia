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
