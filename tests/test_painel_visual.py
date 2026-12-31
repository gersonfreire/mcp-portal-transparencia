"""Painel visual da cidade (MCP App), issue #145.

Respostas sintéticas sem internet, no padrão do cartão semanal do Preço
na Bomba: o painel lê exatamente os campos da resposta textual do
panorama e do que mudou (transferências por grupo, benefícios por
programa, meses comparados, denominador, parcialidade, fonte e cartão
copiável). Os testes cobrem o registro MCP Apps
(``_meta.ui.resourceUri`` + recurso ``ui://``), o fallback textual
completo sem suporte ao painel e a renderização do documento quando há
Node disponível: seção vazia/indisponível nunca vira zero,
transferências e benefícios nunca são somados e a chave nunca aparece.
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import painel, server

from .conftest import chamar

CHAVE = "chave-de-teste"
# referência 202610, mês anterior 202609, mesmo mês do ano anterior 202510
TRANSFERENCIAS = {
    "202510": [("FPM", "8.000,00"), ("Saúde", "2.000,00")],
    "202609": [("FPM", "10.000,00"), ("Saúde", "2.000,00")],
    "202610": [("FPM", "15.000,00"), ("Saúde", "2.040,00")],
}
PROGRAMAS = {
    "novo-bolsa-familia": {"202510": (1800.0, 9), "202609": (2000.0, 10),
                           "202610": (2200.0, 11)},
    "bpc": {"202510": (1500.0, 3), "202609": (1500.0, 3), "202610": (1500.0, 3)},
    "pe-de-meia": {"202510": (300.0, 5), "202609": (300.0, 5), "202610": (300.0, 5)},
    # Gás do Povo sem registros no mês de referência: seção vazia.
    "gas-do-povo": {"202510": (100.0, 2), "202609": (100.0, 2)},
}


def _programar(gravador, falhar_bpc_em=None):
    def transf(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        mes = r.url.params["mesAno"]
        return httpx.Response(200, json=[
            {"valor": valor, "tipoTransferencia": {"nome": grupo},
             "orgao": {"nome": "MINISTERIO A"}}
            for grupo, valor in TRANSFERENCIAS.get(mes, [])])

    gravador.respostas["/api-de-dados/despesas/transferencias"] = transf
    for programa, por_mes in PROGRAMAS.items():
        def responder(r, programa=programa, por_mes=por_mes):
            mes = r.url.params["mesAno"]
            if falhar_bpc_em == mes and programa == "bpc":
                return httpx.Response(500, text="falhou")
            if mes not in por_mes:
                return httpx.Response(200, json=[])
            valor, quantidade = por_mes[mes]
            return httpx.Response(200, json=[{"tipo": programa.upper(), "valor": valor,
                                               "quantidadeBeneficiados": quantidade}])

        gravador.respostas[f"/api-de-dados/{programa}-por-municipio"] = responder

    def recursos(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[
            {"nomePessoa": "PREFEITURA", "valor": "900,00"},
            {"nomePessoa": "EMPRESA X", "valor": "100,00"},
        ])

    gravador.respostas["/api-de-dados/despesas/recursos-recebidos"] = recursos


def test_registro_mcp_apps_nas_duas_ferramentas_e_no_recurso() -> None:
    ferramentas = {f.name: f for f in asyncio.run(server.mcp.list_tools())}
    for nome in ("panorama_municipio", "o_que_mudou_na_cidade"):
        assert ferramentas[nome].meta == {
            "ui": {"resourceUri": "ui://portal-transparencia/painel-cidade.html"}
        }
    # Só as duas ferramentas do painel declaram interface; nenhuma
    # ferramenta nova entra (a contagem segue a da versão publicada).
    com_painel = {nome for nome, f in ferramentas.items() if f.meta}
    assert com_painel == {"panorama_municipio", "o_que_mudou_na_cidade"}
    assert len(ferramentas) == 45

    recursos = asyncio.run(server.mcp.list_resources())
    assert len(recursos) == 1
    recurso = recursos[0]
    assert str(recurso.uri) == painel.URI_PAINEL
    assert recurso.mime_type == "text/html;profile=mcp-app"
    assert recurso.meta == painel.META_RECURSO_PAINEL

    conteudos = asyncio.run(server.mcp.read_resource(painel.URI_PAINEL))
    assert len(conteudos) == 1
    assert conteudos[0].mime_type == "text/html;profile=mcp-app"
    assert conteudos[0].content.startswith("<!DOCTYPE html>")
    assert CHAVE not in conteudos[0].content


def test_documento_do_painel_protocolo_seletores_e_acessibilidade() -> None:
    html = painel.html_painel("0.0.0-teste")
    # Protocolo MCP Apps: handshake, entrada, resultado e chamadas.
    for trecho in (
        '"ui/initialize"',
        '"ui/notifications/initialized"',
        '"ui/notifications/tool-input"',
        '"ui/notifications/tool-result"',
        '"tools/call"',
        '"panorama_municipio"',
        '"o_que_mudou_na_cidade"',
        "structuredContent",
        "cartao_compartilhavel",
        "transferencias_por_grupo",
        "beneficios_por_programa",
        "secoes_indisponiveis",
        "base_de_comparacao",
    ):
        assert trecho in html
    # Seletores rotulados e operáveis por teclado, copiar e estado vazio.
    for trecho in (
        '<label for="cidade">',
        '<label for="uf">',
        '<label for="mes">',
        'id="copiar"',
        "Copiar cartão textual",
        "Sem dado para mostrar",
        "não é zero nem estabilidade",
        "nunca são somados",
        "nunca é pedida nem",
        'aria-live="polite"',
        ":focus-visible",
        "prefers-color-scheme: dark",
        # Aumento/queda com palavra e sinal, nunca só por cor.
        '"aumento de "',
        '"queda de "',
        "Fonte: API de Dados do Portal da Transparência (CGU)",
        "não é tempo real",
        "não prova irregularidade",
    ):
        assert trecho in html
    # Documento autossuficiente: nenhum script/estilo/fonte externos,
    # nenhum campo para a chave e nenhum rastreamento.
    assert "<script src" not in html
    assert "<link" not in html
    assert "@import" not in html
    assert "url(" not in html
    assert 'type="password"' not in html
    texto = html.lower()
    for proibido in (
        "recomendamos", "recomendo", "deve ser investigado", "fraude",
        "desvio de", "vale a pena", "imperdível", "aproveite",
        "google-analytics", "gtag",
    ):
        assert proibido not in texto


def test_fallback_textual_completo_sem_suporte_ao_painel(cliente, gravador) -> None:
    _programar(gravador)
    # Sem cliente MCP Apps, as ferramentas devolvem tudo em texto/JSON.
    panorama = chamar("panorama_municipio", municipio="Vitória, ES", mes_ano="10/2026")
    for campo in ("municipio", "mes_ano", "alertas", "transferencias",
                  "beneficios", "maiores_favorecidos", "observacao", "fonte",
                  "cruzamento_sugerido"):
        assert campo in panorama
    assert panorama["transferencias"]["total"] == 17040.0
    assert panorama["beneficios"]["programas"]["gas-do-povo"]["detalhe"] == []
    markdown = chamar("panorama_municipio", municipio="3205309",
                      mes_ano="2026-10", formato="markdown")
    assert "Transferências da União" in markdown["conteudo"]

    mudou = chamar("o_que_mudou_na_cidade", municipio="Vitória, ES", mes_ano="10/2026")
    for campo in ("municipio", "meses_comparados", "comparacoes", "parcial",
                  "cartao_compartilhavel", "fonte", "limitacoes"):
        assert campo in mudou
    assert mudou["cartao_compartilhavel"]
    markdown = chamar("o_que_mudou_na_cidade", municipio="3205309",
                      mes_ano="2026-10", formato="markdown")
    assert "Maiores mudanças" in markdown["conteudo"]
    assert CHAVE not in json.dumps([panorama, mudou], ensure_ascii=False)


@pytest.mark.skipif(shutil.which("node") is None, reason="sem Node no ambiente")
def test_renderizacao_do_painel_com_node(cliente, gravador, tmp_path: Path) -> None:
    """Executa o script do painel com DOM mínimo: panorama, mudança e parcial."""
    _programar(gravador)
    panorama = chamar("panorama_municipio", municipio="Vitória, ES", mes_ano="10/2026")
    mudou = chamar("o_que_mudou_na_cidade", municipio="Vitória, ES", mes_ano="10/2026")
    _programar(gravador, falhar_bpc_em="202610")
    mudou_parcial = chamar("o_que_mudou_na_cidade", municipio="3205309",
                           mes_ano="202610")
    panorama_parcial = chamar("panorama_municipio", municipio="3205309",
                              mes_ano="2026-10")

    html = painel.html_painel("0.0.0-teste")
    script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    dados = {
        "panorama": panorama,
        "mudou": mudou,
        "mudou_parcial": mudou_parcial,
        "panorama_parcial": panorama_parcial,
        "erro": {"erro": "Município 'X' não encontrado."},
    }
    driver = r"""
var elementos = {};
function elemento(id) {
  if (!elementos[id]) {
    elementos[id] = {
      id: id, innerHTML: "", textContent: "", value: "", disabled: false,
      style: {}, addEventListener: function () {}, focus: function () {},
      select: function () {}, setAttribute: function () {}
    };
  }
  return elementos[id];
}
var document = {
  getElementById: elemento,
  createElement: function () { return elemento("criado" + Math.random()); },
  documentElement: { scrollWidth: 600, scrollHeight: 800,
                     setAttribute: function () {} },
  body: { appendChild: function () {}, removeChild: function () {} },
  execCommand: function () { return true; }
};
var mensagens = [];
var window = {
  parent: { postMessage: function (m) { mensagens.push(m); } },
  addEventListener: function () {}
};
var navigator = {};
"""
    driver += script
    driver += r"""
var DADOS = __DADOS__;
var saida = {};
["panorama", "mudou", "mudou_parcial", "panorama_parcial", "erro"]
  .forEach(function (chave) {
    comparacaoAtual = "mensal";
    renderizar(DADOS[chave]);
    saida[chave] = {
      html: elemento("resultado").innerHTML,
      copiarHabilitado: !elemento("copiar").disabled,
      cartao: cartaoTexto
    };
  });
renderizar(DADOS.mudou);
selecionarComparacao("interanual");
saida.interanual = elemento("resultado").innerHTML;
renderizar(extrairDados({ structuredContent: { result: DADOS.mudou } }));
saida.estruturado = elemento("resultado").innerHTML;
saida.handshake = mensagens.length && mensagens[0].method;
console.log(JSON.stringify(saida));
"""
    driver = driver.replace("__DADOS__", json.dumps(dados, ensure_ascii=False))
    arquivo = tmp_path / "painel.js"
    arquivo.write_text(driver, encoding="utf-8")
    resultado = subprocess.run(
        ["node", str(arquivo)], capture_output=True, text=True, timeout=30
    )
    assert resultado.returncode == 0, resultado.stderr
    saida = json.loads(resultado.stdout)

    assert saida["handshake"] == "ui/initialize"
    # structuredContent vem envolvido em {result: {...}} pelo servidor.
    assert "aumento de +R$" in saida["estruturado"]

    panorama_html = saida["panorama"]["html"]
    assert "Panorama de Vitória/ES" in panorama_html
    assert "outubro/2026" in panorama_html
    assert "Transferências da União" in panorama_html
    assert "FPM" in panorama_html
    assert "Novo Bolsa Família" in panorama_html
    assert "nunca somados" in panorama_html
    assert "Fonte:" in panorama_html
    # Gás do Povo sem registros: seção vazia declarada, nunca R$ 0,00.
    assert "Sem registros" in panorama_html
    assert "nunca como zero" in panorama_html
    assert "R$&nbsp;0,00" not in panorama_html
    assert "R$ 0,00" not in panorama_html
    # Panorama não traz cartão: copiar fica desligado, nada é inventado.
    assert saida["panorama"]["copiarHabilitado"] is False
    assert saida["panorama"]["cartao"] == ""

    mudou_html = saida["mudou"]["html"]
    assert "O que mudou em Vitória/ES" in mudou_html
    assert "Maiores mudanças" in mudou_html
    assert "Transferências — FPM" in mudou_html
    assert "aumento de +R$" in mudou_html
    assert "+50,0%" in mudou_html
    assert "denominador" in mudou_html
    assert "O que não mudou" in mudou_html
    # Copiar usa o cartão textual exatamente como veio.
    assert saida["mudou"]["copiarHabilitado"] is True
    assert saida["mudou"]["cartao"] == mudou["cartao_compartilhavel"]
    # Comparação interanual pelo seletor, com os meses dela.
    assert "mesmo mês do ano anterior" in saida["interanual"]
    assert "+87,5%" in saida["interanual"]

    # Parcial: BPC indisponível declarado, nunca zero nem estabilidade.
    parcial_html = saida["mudou_parcial"]["html"]
    assert "Resumo parcial" in parcial_html
    assert "Seções indisponíveis" in parcial_html
    assert "BPC" in parcial_html
    assert "Indisponível" in parcial_html
    panorama_parcial_html = saida["panorama_parcial"]["html"]
    assert "Indisponível" in panorama_parcial_html
    assert "Não foi possível consultar este programa" in panorama_parcial_html

    # Erro: estado vazio honesto, sem número e sem copiar.
    assert "Sem dado para mostrar" in saida["erro"]["html"]
    assert "não é zero nem estabilidade" in saida["erro"]["html"]
    assert saida["erro"]["copiarHabilitado"] is False
    assert CHAVE not in json.dumps(saida, ensure_ascii=False)
