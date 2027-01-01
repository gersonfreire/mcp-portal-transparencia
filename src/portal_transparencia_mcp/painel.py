"""Painel visual da cidade (MCP App) do panorama e do que mudou.

Padrão da extensão MCP Apps (``io.modelcontextprotocol/ui``, especificação
2026-01-26), o mesmo do cartão semanal do Preço na Bomba: as ferramentas
``panorama_municipio`` e ``o_que_mudou_na_cidade`` declaram
``_meta.ui.resourceUri`` apontando para o recurso ``ui://`` deste módulo,
servido como ``text/html;profile=mcp-app``. Cliente que suporta a extensão
mostra o painel na conversa; cliente sem suporte ignora o metadado e a
resposta textual continua completa — o painel lê exatamente os mesmos
campos da resposta da ferramenta (``structuredContent``), sem cálculo
paralelo e sem número novo.

O HTML é um documento único e autossuficiente: nenhum recurso externo,
nenhuma chamada de rede própria e nenhum rastreamento. A conversa com o
cliente é JSON-RPC 2.0 sobre ``postMessage`` (``ui/initialize``,
``ui/notifications/initialized``, ``ui/notifications/tool-input``,
``ui/notifications/tool-result``) e os seletores chamam as próprias
ferramentas do servidor via ``tools/call`` pelo cliente. Copiar usa o
campo ``cartao_compartilhavel`` como veio, quando a resposta o traz.

Honestidade da fonte também no visual: fonte, período, meses comparados,
denominador do percentual, registros lidos e parcialidade ficam visíveis;
transferências e benefícios aparecem em seções separadas e nunca são
somados no painel; seção vazia ou indisponível é declarada como tal,
nunca como zero nem como estabilidade; a chave da API nunca é exibida
nem pedida no painel; e nenhuma linguagem recomenda, acusa ou conclui
irregularidade — aumento/queda sempre com palavra e sinal, nunca só cor.
"""

from __future__ import annotations

URI_PAINEL = "ui://portal-transparencia/painel-cidade.html"
MIME_PAINEL = "text/html;profile=mcp-app"

# Metadado da ferramenta: o cliente lê o recurso e o mostra junto do
# resultado. Sem suporte à extensão, o metadado é ignorado.
META_FERRAMENTA_PAINEL = {"ui": {"resourceUri": URI_PAINEL}}

# Metadado do recurso: sem domínios externos (o documento é autossuficiente
# e não busca nada fora), com borda preferida do cliente.
META_RECURSO_PAINEL = {
    "ui": {
        "csp": {"connectDomains": [], "resourceDomains": []},
        "prefersBorder": True,
    }
}

_HTML = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Portal da Transparência — painel da cidade</title>
<style>
  :root {
    color-scheme: light dark;
    --fundo: #ffffff; --texto: #14202b; --suave: #42566b;
    --cartao: #f2f6fa; --borda: #b9c9d8; --destaque: #0b4f8a;
    --queda: #0c5c2e; --alta: #8a2b0b; --alerta-fundo: #fdf3d7;
    --alerta-texto: #5c4300; --foco: #0b4f8a;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --fundo: #10181f; --texto: #eef4f9; --suave: #b8c9d8;
      --cartao: #1a2631; --borda: #3d5468; --destaque: #7db9e8;
      --queda: #7fd6a4; --alta: #f2a583; --alerta-fundo: #3a2f10;
      --alerta-texto: #ffe9a8; --foco: #7db9e8;
    }
  }
  html[data-tema="dark"] {
    --fundo: #10181f; --texto: #eef4f9; --suave: #b8c9d8;
    --cartao: #1a2631; --borda: #3d5468; --destaque: #7db9e8;
    --queda: #7fd6a4; --alta: #f2a583; --alerta-fundo: #3a2f10;
    --alerta-texto: #ffe9a8; --foco: #7db9e8;
  }
  html[data-tema="light"] {
    --fundo: #ffffff; --texto: #14202b; --suave: #42566b;
    --cartao: #f2f6fa; --borda: #b9c9d8; --destaque: #0b4f8a;
    --queda: #0c5c2e; --alta: #8a2b0b; --alerta-fundo: #fdf3d7;
    --alerta-texto: #5c4300; --foco: #0b4f8a;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 16px; background: var(--fundo); color: var(--texto);
    font: 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif;
  }
  h1 { font-size: 19px; margin: 0 0 2px; }
  h2 { font-size: 16px; margin: 18px 0 6px; }
  h3 { font-size: 15px; margin: 14px 0 4px; }
  .sub { color: var(--suave); margin: 0 0 14px; }
  form {
    display: flex; flex-wrap: wrap; gap: 10px; align-items: end;
    padding: 12px; border: 1px solid var(--borda); border-radius: 12px;
    background: var(--cartao);
  }
  label { display: flex; flex-direction: column; gap: 4px; font-weight: 600; }
  input, button {
    font: inherit; color: var(--texto); background: var(--fundo);
    border: 1px solid var(--borda); border-radius: 8px; padding: 8px 10px;
  }
  input#cidade { min-width: 190px; }
  input#uf { width: 72px; text-transform: uppercase; }
  button { cursor: pointer; font-weight: 700; }
  button.primario { background: var(--destaque); color: var(--fundo); border-color: var(--destaque); }
  button[disabled] { opacity: .55; cursor: wait; }
  button[aria-pressed="true"] { background: var(--destaque); color: var(--fundo); }
  :focus-visible { outline: 3px solid var(--foco); outline-offset: 2px; }
  .grade {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 10px; margin-top: 12px;
  }
  .metrica {
    border: 1px solid var(--borda); border-radius: 12px;
    background: var(--cartao); padding: 12px;
  }
  .metrica .rotulo { color: var(--suave); font-size: 13px; font-weight: 700;
    text-transform: uppercase; letter-spacing: .04em; }
  .metrica .valor { font-size: 21px; font-weight: 800; margin: 2px 0; }
  .metrica .detalhe { color: var(--suave); font-size: 13px; }
  .queda { color: var(--queda); }
  .alta { color: var(--alta); }
  .alerta {
    margin-top: 12px; padding: 10px 12px; border-radius: 10px;
    background: var(--alerta-fundo); color: var(--alerta-texto);
    border: 1px solid var(--borda); font-weight: 600;
  }
  .vazio {
    margin-top: 14px; padding: 14px; border: 1px dashed var(--borda);
    border-radius: 12px; background: var(--cartao);
  }
  ul.linhas { list-style: none; margin: 0; padding: 0; }
  ul.linhas li {
    display: flex; justify-content: space-between; gap: 12px;
    padding: 8px 10px; border-bottom: 1px solid var(--borda);
  }
  ul.linhas .detalhe { color: var(--suave); font-size: 13px; display: block; }
  .acoes { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 14px; }
  details { margin-top: 12px; }
  summary { cursor: pointer; font-weight: 700; }
  pre {
    white-space: pre-wrap; word-break: break-word; background: var(--cartao);
    border: 1px solid var(--borda); border-radius: 12px; padding: 12px;
  }
  footer { margin-top: 16px; color: var(--suave); font-size: 13px; }
  footer a { color: var(--destaque); }
  .sr-only {
    position: absolute; width: 1px; height: 1px; overflow: hidden;
    clip: rect(0 0 0 0); white-space: nowrap;
  }
</style>
</head>
<body>
<main>
  <h1>Portal da Transparência — painel da cidade</h1>
  <p class="sub">Dinheiro federal do município no mês (panorama) e o que
  mudou contra o mês anterior e o mesmo mês do ano anterior. Fonte mensal,
  com defasagem: não é tempo real. Transferências e benefícios são seções
  separadas e nunca são somados entre si.</p>

  <form id="seletores" aria-label="Escolher município e mês">
    <label for="cidade">Município (nome ou código IBGE)
      <input id="cidade" name="cidade" type="text" autocomplete="off"
             placeholder="Ex.: Vitória ou 3205309">
    </label>
    <label for="uf">UF
      <input id="uf" name="uf" type="text" maxlength="2" autocomplete="off"
             placeholder="ES">
    </label>
    <label for="mes">Mês de referência
      <input id="mes" name="mes" type="month">
    </label>
    <button type="submit" class="primario" id="ver-panorama">Ver panorama</button>
    <button type="button" id="ver-mudou">O que mudou na cidade</button>
  </form>

  <p id="status" class="sr-only" role="status" aria-live="polite"></p>
  <section id="resultado" aria-label="Resultado da consulta">
    <div class="vazio"><strong>Aguardando a consulta…</strong>
    <p>Escolha município e mês acima, ou peça o panorama ou o que mudou
    na conversa. Sem mês, vale o mês anterior.</p></div>
  </section>

  <div class="acoes">
    <button type="button" id="copiar" disabled>Copiar cartão textual</button>
  </div>

  <footer>
    <p>Fonte: API de Dados do Portal da Transparência (CGU). Totais são
    somas dos registros lidos; seção vazia ou indisponível é declarada
    como tal, nunca como zero nem como estabilidade. Variação mensal
    não prova irregularidade, causa nem tendência, e pode refletir calendário
    de pagamento ou revisão de valores. A chave da API nunca é pedida nem
    exibida neste painel.</p>
    <p><a href="https://gersonfreire.github.io/" target="_blank" rel="noopener">Vitrine do projeto</a>
    · <a href="https://github.com/gersonfreire/mcp-portal-transparencia" target="_blank" rel="noopener">Código e documentação</a></p>
  </footer>
</main>
<script>
"use strict";
var cartaoTexto = "";
var dadosMudancas = null;
var comparacaoAtual = "mensal";
var proximoId = 1;
var pendentes = {};
var inicializado = false;
var MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho",
             "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
var NOMES_PROGRAMAS = {
  "novo-bolsa-familia": "Novo Bolsa Família",
  "bpc": "BPC",
  "pe-de-meia": "Pé-de-Meia",
  "gas-do-povo": "Gás do Povo"
};
var ORDEM_PROGRAMAS = ["novo-bolsa-familia", "bpc", "pe-de-meia", "gas-do-povo"];

function escapar(texto) {
  return String(texto == null ? "" : texto)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function numero(valor) {
  if (typeof valor !== "number" || !isFinite(valor)) return "—";
  return valor.toLocaleString("pt-BR", { maximumFractionDigits: 0 });
}
function moeda(valor) {
  if (typeof valor !== "number" || !isFinite(valor)) return "—";
  return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}
function moedaComSinal(valor) {
  if (typeof valor !== "number" || !isFinite(valor)) return "—";
  return (valor > 0 ? "+" : "") + moeda(valor);
}
function pct(valor) {
  if (typeof valor !== "number" || !isFinite(valor)) return "—";
  var sinal = valor > 0 ? "+" : "";
  return sinal + valor.toFixed(1).replace(".", ",") + "%";
}
function rotuloMes(mes) {
  var texto = String(mes == null ? "" : mes).replace(/\D/g, "");
  if (texto.length !== 6) return String(mes == null ? "—" : mes);
  var indice = parseInt(texto.slice(4, 6), 10) - 1;
  if (indice < 0 || indice > 11) return texto;
  return MESES[indice] + "/" + texto.slice(0, 4);
}
function palavraVariacao(variacao) {
  if (typeof variacao !== "number" || !isFinite(variacao)) return "";
  if (variacao < 0) return "queda de ";
  if (variacao > 0) return "aumento de ";
  return "sem variação";
}
function classeVariacao(variacao) {
  if (variacao < 0) return "queda";
  if (variacao > 0) return "alta";
  return "";
}

function enviar(mensagem) { window.parent.postMessage(mensagem, "*"); }
function requisitar(metodo, params) {
  return new Promise(function (resolver, rejeitar) {
    var id = proximoId++;
    pendentes[id] = { resolver: resolver, rejeitar: rejeitar };
    enviar({ jsonrpc: "2.0", id: id, method: metodo, params: params || {} });
  });
}
function notificar(metodo, params) {
  enviar({ jsonrpc: "2.0", method: metodo, params: params || {} });
}
function avisarTamanho() {
  if (!inicializado) return;
  notificar("ui/notifications/size-changed", {
    width: document.documentElement.scrollWidth,
    height: document.documentElement.scrollHeight
  });
}
function status(texto) {
  document.getElementById("status").textContent = texto;
}

function extrairDados(resultado) {
  if (!resultado) return null;
  if (resultado.structuredContent) {
    var estruturado = resultado.structuredContent;
    /* O servidor envolve o retorno em { result: { ... } }. */
    if (estruturado.result && typeof estruturado.result === "object") {
      return estruturado.result;
    }
    return estruturado;
  }
  var conteudo = resultado.content || [];
  for (var i = 0; i < conteudo.length; i++) {
    if (conteudo[i] && conteudo[i].type === "text") {
      try { return JSON.parse(conteudo[i].text); } catch (e) { /* segue */ }
    }
  }
  if (resultado.isError && conteudo.length && conteudo[0].text) {
    return { erro: conteudo[0].text };
  }
  return resultado;
}

function definirCartao(dados) {
  cartaoTexto = (dados && dados.cartao_compartilhavel) || "";
  document.getElementById("copiar").disabled = !cartaoTexto;
}

function alertasHtml(dados) {
  var html = "";
  (dados.alertas || []).forEach(function (alerta) {
    html += '<p class="alerta" role="note">⚠ ' + escapar(alerta) + "</p>";
  });
  return html;
}

function fonteHtml(dados) {
  var fonte = dados.fonte || {};
  var partes = ["Fonte: " + escapar(fonte.api ||
    "API de Dados do Portal da Transparência (CGU)")];
  if (dados.consultado_em) partes.push("consultado em " + escapar(dados.consultado_em));
  if (fonte.consultas) {
    var totalConsultas = fonte.consultas.reduce(function (soma, consulta) {
      return soma + (consulta.consultas_agrupadas || 1);
    }, 0);
    partes.push(escapar(totalConsultas) + " consulta(s) à API oficial");
  }
  if (fonte.falhas) {
    partes.push(escapar(fonte.falhas) + " consulta(s) com falha, declarada(s) nas seções");
  }
  return '<p class="sub">' + partes.join(" · ") + "</p>";
}

function renderizarErro(dados) {
  definirCartao(null);
  dadosMudancas = null;
  var mensagem = dados.erro || dados._erro || "A consulta não devolveu dados.";
  var html = '<div class="vazio" role="note"><strong>Sem dado para mostrar.</strong><p>' +
    escapar(mensagem) + "</p>" +
    "<p>Seção vazia ou indisponível não é zero nem estabilidade, e nenhum " +
    "número é estimado. A resposta textual da ferramenta continua valendo.</p></div>";
  document.getElementById("resultado").innerHTML = html;
  status("Sem dado para mostrar. " + mensagem);
}

function listaValores(titulo, itens, campoRotulo) {
  if (!itens || !itens.length) return "";
  var html = "<h3>" + escapar(titulo) + '</h3><ul class="linhas">';
  itens.forEach(function (item) {
    html += "<li><span>" + escapar(item[campoRotulo]) +
      '<span class="detalhe">' + escapar(numero(item.quantidade)) +
      " registro(s) lido(s)</span></span><strong>" +
      escapar(moeda(item.valor)) + "</strong></li>";
  });
  return html + "</ul>";
}

function secaoIndisponivel(titulo, motivo) {
  return "<h3>" + escapar(titulo) + '</h3><div class="vazio" role="note">' +
    "<strong>Seção indisponível ou vazia.</strong><p>" + escapar(motivo) +
    "</p><p>Ausência declarada: não é zero nem estabilidade.</p></div>";
}

function renderizarPanorama(dados) {
  definirCartao(dados);
  dadosMudancas = null;
  var mun = dados.municipio || {};
  var transf = dados.transferencias || {};
  var benef = dados.beneficios || {};
  var fav = dados.maiores_favorecidos || {};
  var html = "<h2>Panorama de " + escapar(mun.nome || "") + "/" +
    escapar(mun.uf || "") + " — " + escapar(rotuloMes(dados.mes_ano)) + "</h2>";
  html += '<p class="sub">Código IBGE ' + escapar(mun.codigo_ibge || "—") +
    " · mês de referência " + escapar(rotuloMes(dados.mes_ano)) +
    " · transferências e benefícios em seções separadas, nunca somados</p>";
  html += fonteHtml(dados);
  html += alertasHtml(dados);

  html += "<h3>Transferências da União</h3>";
  if (transf.erro) {
    html += secaoIndisponivel("Transferências da União",
      "Não foi possível consultar as transferências: " + transf.erro);
  } else if (!transf.registros) {
    html += secaoIndisponivel("Transferências da União",
      "Nenhum registro de transferências neste mês; o mês pode ainda " +
      "não estar publicado.");
  } else {
    html += '<div class="grade"><div class="metrica">' +
      '<div class="rotulo">Total dos registros lidos</div>' +
      '<div class="valor">' + escapar(moeda(transf.total)) + "</div>" +
      '<div class="detalhe">' + escapar(numero(transf.registros)) +
      " transferência(s) lida(s)" +
      (transf.pode_haver_mais
        ? " · parcial: pode haver mais registros (aumente paginas)"
        : "") + "</div></div></div>";
    html += listaValores("Por tipo de transferência", transf.por_tipo,
                         "tipoTransferencia");
    html += listaValores("Por órgão", transf.por_orgao, "orgao");
  }

  html += "<h3>Benefícios sociais por programa</h3>";
  if (benef.erro) {
    html += secaoIndisponivel("Benefícios sociais",
      "Não foi possível consultar os benefícios: " + benef.erro);
  } else {
    html += '<div class="grade">';
    ORDEM_PROGRAMAS.forEach(function (programa) {
      var parte = (benef.programas || {})[programa];
      var nome = NOMES_PROGRAMAS[programa] || programa;
      html += '<div class="metrica"><div class="rotulo">' + escapar(nome) + "</div>";
      if (!parte || parte.erro) {
        html += '<div class="valor">Indisponível</div>' +
          '<div class="detalhe">' +
          escapar(parte && parte.erro
            ? "Não foi possível consultar este programa: " + parte.erro
            : "Programa sem seção nesta resposta.") +
          " Ausência declarada, nunca zero.</div>";
      } else if (!parte.detalhe || !parte.detalhe.length) {
        html += '<div class="valor">Sem registros</div>' +
          '<div class="detalhe">Seção vazia neste mês, declarada como ' +
          "indisponível para comparação, nunca como zero.</div>";
      } else {
        html += '<div class="valor">' + escapar(moeda(parte.valor)) + "</div>" +
          '<div class="detalhe">' +
          escapar(numero(parte.quantidade_beneficiados)) +
          " beneficiário(s) somado(s) dentro do programa</div>";
      }
      html += "</div>";
    });
    html += "</div>";
    if (benef.observacao) {
      html += '<p class="sub">' + escapar(benef.observacao) + "</p>";
    }
  }

  html += "<h3>Maiores favorecidos (recursos recebidos)</h3>";
  if (fav.erro) {
    html += secaoIndisponivel("Maiores favorecidos",
      "Não foi possível consultar os recursos recebidos: " + fav.erro);
  } else if (!fav.registros) {
    html += secaoIndisponivel("Maiores favorecidos",
      "Nenhum registro de recursos recebidos neste mês; o mês pode " +
      "ainda não estar publicado.");
  } else {
    html += '<p class="sub">' + escapar(numero(fav.registros)) +
      " registro(s) lido(s)" +
      (fav.pode_haver_mais
        ? " · parcial: pode haver mais registros do que os somados aqui"
        : "") +
      ". Esta parte pode se sobrepor às anteriores: não some os totais.</p>";
    html += listaValores("Maiores favorecidos", fav.maiores, "nomePessoa");
  }

  if (dados.observacao) {
    html += '<p class="alerta" role="note">' + escapar(dados.observacao) + "</p>";
  }
  document.getElementById("resultado").innerHTML = html;
  status("Panorama de " + (mun.nome || "") + " atualizado.");
}

function valorLinha(linha, valor) {
  if (typeof valor !== "number" || !isFinite(valor)) return "—";
  if (linha.unidade === "R$") return moeda(valor);
  return numero(valor) + " " + (linha.unidade || "");
}

function linhaMudancaHtml(linha) {
  var variacao = linha.variacao_absoluta;
  var detalhe = escapar(rotuloMes(linha.mes_base)) + ": " +
    escapar(valorLinha(linha, linha.valor_base)) + " → " +
    escapar(rotuloMes(linha.mes_referencia)) + ": " +
    escapar(valorLinha(linha, linha.valor_referencia));
  if (linha.parcial) detalhe += " · comparação parcial";
  if (linha.observacao) detalhe += " · " + escapar(linha.observacao);
  var direita;
  if (typeof variacao !== "number" || !isFinite(variacao)) {
    direita = "sem comparação";
  } else if (variacao === 0) {
    direita = "sem variação";
  } else {
    var absoluto = linha.unidade === "R$"
      ? moedaComSinal(variacao)
      : (variacao > 0 ? "+" : "") + numero(variacao) + " " + (linha.unidade || "");
    direita = palavraVariacao(variacao) + absoluto;
    if (typeof linha.variacao_percentual === "number") {
      direita += " (" + pct(linha.variacao_percentual) + ")";
    }
  }
  return "<li><span>" + escapar(linha.indicador) +
    '<span class="detalhe">' + detalhe + '</span></span><strong class="' +
    classeVariacao(variacao) + '">' + escapar(direita) + "</strong></li>";
}

function listaMudancas(titulo, linhas) {
  if (!linhas || !linhas.length) return "";
  var html = "<h3>" + escapar(titulo) + '</h3><ul class="linhas">';
  linhas.forEach(function (linha) { html += linhaMudancaHtml(linha); });
  return html + "</ul>";
}

function renderizarMudancas(dados) {
  definirCartao(dados);
  dadosMudancas = dados;
  var mun = dados.municipio || {};
  var meses = dados.meses_comparados || {};
  var comp = (dados.comparacoes || {})[comparacaoAtual] || {};
  var rotuloComparacao = comparacaoAtual === "interanual"
    ? "mesmo mês do ano anterior" : "mês anterior";
  var html = "<h2>O que mudou em " + escapar(mun.nome || "") + "/" +
    escapar(mun.uf || "") + " — " +
    escapar(rotuloMes(dados.mes_referencia)) + "</h2>";
  html += '<p class="sub">Código IBGE ' + escapar(mun.codigo_ibge || "—") +
    " · comparado a " + escapar(rotuloMes(meses.mes_anterior)) + " e a " +
    escapar(rotuloMes(meses.mesmo_mes_ano_anterior)) +
    " · transferências e benefícios nunca somados entre si</p>";
  html += fonteHtml(dados);
  html += '<div class="acoes" role="group" aria-label="Escolher a comparação">' +
    '<button type="button" id="comp-mensal" aria-pressed="' +
    (comparacaoAtual === "mensal") + '">Contra o mês anterior</button>' +
    '<button type="button" id="comp-interanual" aria-pressed="' +
    (comparacaoAtual === "interanual") +
    '">Contra o mesmo mês do ano anterior</button></div>';
  if (dados.parcial) {
    html += '<p class="alerta" role="note">⚠ Resumo parcial: ' +
      escapar((dados.parcial_motivos || []).join("; ") ||
        "alguma seção falhou, veio vazia ou tem mais páginas") +
      ". Ausência não foi tratada como zero.</p>";
  }
  html += alertasHtml(dados);
  if (comp.base_de_comparacao) {
    html += '<p class="sub">' + escapar(comp.base_de_comparacao) + ".</p>";
  }
  if (comp.maiores_mudancas && comp.maiores_mudancas.length) {
    html += listaMudancas("Maiores mudanças — " + rotuloComparacao,
                          comp.maiores_mudancas);
  } else {
    html += '<div class="vazio" role="note"><strong>Nenhuma mudança ' +
      "relevante foi localizada nas seções comparáveis (" +
      escapar(rotuloComparacao) + ").</strong>" +
      (dados.criterio_relevancia
        ? "<p>" + escapar(dados.criterio_relevancia) + "</p>" : "") +
      "</div>";
  }
  html += listaMudancas("Transferências da União por grupo",
                        comp.transferencias_por_grupo);
  html += listaMudancas("Benefícios sociais por programa",
                        comp.beneficios_por_programa);
  if (comp.secoes_indisponiveis && comp.secoes_indisponiveis.length) {
    html += "<h3>Seções indisponíveis — " + escapar(rotuloComparacao) +
      '</h3><ul class="linhas">';
    comp.secoes_indisponiveis.forEach(function (item) {
      html += "<li><span>" + escapar(item.categoria) +
        '<span class="detalhe">' + escapar(item.motivo) +
        "</span></span><strong>Indisponível</strong></li>";
    });
    html += "</ul>";
  }
  if (comp.o_que_nao_mudou && comp.o_que_nao_mudou.length) {
    html += "<details><summary>O que não mudou de forma relevante (" +
      escapar(comp.o_que_nao_mudou.length) + " linha(s))</summary>" +
      '<ul class="linhas">';
    comp.o_que_nao_mudou.forEach(function (linha) {
      html += linhaMudancaHtml(linha);
    });
    html += "</ul></details>";
  }
  if (dados.criterio_relevancia) {
    html += '<p class="sub">' + escapar(dados.criterio_relevancia) + "</p>";
  }
  (dados.limitacoes || []).forEach(function (limitacao) {
    html += '<p class="sub">' + escapar(limitacao) + "</p>";
  });
  document.getElementById("resultado").innerHTML = html;
  var mensal = document.getElementById("comp-mensal");
  var interanual = document.getElementById("comp-interanual");
  if (mensal && mensal.addEventListener) {
    mensal.addEventListener("click", function () {
      selecionarComparacao("mensal");
    });
  }
  if (interanual && interanual.addEventListener) {
    interanual.addEventListener("click", function () {
      selecionarComparacao("interanual");
    });
  }
  status("O que mudou em " + (mun.nome || "") + " atualizado.");
}

function selecionarComparacao(qual) {
  comparacaoAtual = qual === "interanual" ? "interanual" : "mensal";
  if (dadosMudancas) {
    renderizarMudancas(dadosMudancas);
    avisarTamanho();
  }
}

function renderizar(dados) {
  if (!dados) return;
  if (dados.erro || dados._erro) { renderizarErro(dados); }
  else if (dados.conteudo && dados.formato) {
    definirCartao(null);
    dadosMudancas = null;
    document.getElementById("resultado").innerHTML =
      "<pre>" + escapar(dados.conteudo) + "</pre>";
    status("Exportação recebida.");
  }
  else if (dados.comparacoes) { renderizarMudancas(dados); }
  else if (dados.transferencias && dados.beneficios) {
    renderizarPanorama(dados);
  } else { renderizarErro(dados); }
  avisarTamanho();
}

function preencherSeletores(argumentos) {
  if (!argumentos) return;
  if (argumentos.municipio) {
    document.getElementById("cidade").value = argumentos.municipio;
  }
  if (argumentos.uf) document.getElementById("uf").value = argumentos.uf;
  if (argumentos.mes_ano) {
    var texto = String(argumentos.mes_ano).trim();
    var valor = "";
    if (/^\d{4}-\d{2}$/.test(texto)) valor = texto;
    else if (/^\d{6}$/.test(texto)) valor = texto.slice(0, 4) + "-" + texto.slice(4);
    else if (/^\d{2}\/\d{4}$/.test(texto)) {
      valor = texto.slice(3) + "-" + texto.slice(0, 2);
    }
    if (valor) document.getElementById("mes").value = valor;
  }
}

function chamarFerramenta(nome) {
  var cidade = document.getElementById("cidade").value.trim();
  var uf = document.getElementById("uf").value.trim().toUpperCase();
  var mes = document.getElementById("mes").value.trim();
  if (!cidade) {
    renderizarErro({ erro: "Informe o município (nome ou código IBGE) " +
      "para ver o painel da cidade." });
    document.getElementById("cidade").focus();
    return;
  }
  var argumentos = { municipio: cidade };
  if (uf) argumentos.uf = uf;
  if (mes) argumentos.mes_ano = mes;
  var botoes = [document.getElementById("ver-panorama"),
                document.getElementById("ver-mudou")];
  botoes.forEach(function (b) { b.disabled = true; });
  status("Consultando a API de Dados do Portal da Transparência…");
  requisitar("tools/call", { name: nome, arguments: argumentos })
    .then(function (resultado) { renderizar(extrairDados(resultado)); })
    .catch(function (erro) {
      renderizarErro({ erro: "A consulta pelo painel falhou (" +
        ((erro && erro.message) || erro) +
        "). A resposta textual da ferramenta continua valendo." });
    })
    .then(function () { botoes.forEach(function (b) { b.disabled = false; }); });
}

document.getElementById("seletores").addEventListener("submit", function (evento) {
  evento.preventDefault();
  chamarFerramenta("panorama_municipio");
});
document.getElementById("ver-mudou").addEventListener("click", function () {
  chamarFerramenta("o_que_mudou_na_cidade");
});
document.getElementById("copiar").addEventListener("click", function () {
  if (!cartaoTexto) return;
  function feito() { status("Cartão textual copiado, com fonte e meses comparados."); }
  function manual() {
    var area = document.createElement("textarea");
    area.value = cartaoTexto;
    area.setAttribute("readonly", "");
    area.style.position = "absolute"; area.style.left = "-9999px";
    document.body.appendChild(area);
    area.select();
    try { document.execCommand("copy"); feito(); }
    catch (e) { status("Não deu para copiar automaticamente; o cartão textual está na resposta da ferramenta."); }
    document.body.removeChild(area);
  }
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(cartaoTexto).then(feito, manual);
  } else { manual(); }
});

window.addEventListener("message", function (evento) {
  var mensagem = evento.data;
  if (!mensagem || mensagem.jsonrpc !== "2.0") return;
  if (mensagem.id != null && pendentes[mensagem.id]) {
    var pendente = pendentes[mensagem.id];
    delete pendentes[mensagem.id];
    if (mensagem.error) pendente.rejeitar(mensagem.error);
    else pendente.resolver(mensagem.result);
    return;
  }
  if (mensagem.method === "ui/notifications/tool-input") {
    preencherSeletores(mensagem.params && mensagem.params.arguments);
  } else if (mensagem.method === "ui/notifications/tool-result") {
    var params = mensagem.params || {};
    renderizar(extrairDados(params.result || params));
  } else if (mensagem.method === "ui/notifications/host-context-changed") {
    aplicarTema(mensagem.params && mensagem.params.hostContext);
  }
});

function aplicarTema(contexto) {
  if (contexto && (contexto.theme === "dark" || contexto.theme === "light")) {
    document.documentElement.setAttribute("data-tema", contexto.theme);
  }
}

requisitar("ui/initialize", {
  protocolVersion: "2026-01-26",
  appInfo: { name: "portal-transparencia-painel-cidade", version: "__VERSAO__" },
  appCapabilities: {}
}).then(function (resultado) {
  aplicarTema(resultado && resultado.hostContext);
  inicializado = true;
  notificar("ui/notifications/initialized", {});
  avisarTamanho();
}).catch(function () {
  /* Sem cliente MCP Apps, o documento aberto sozinho só mostra os
     seletores; a resposta textual da ferramenta é o caminho completo. */
  status("Painel sem cliente compatível: use a resposta textual da ferramenta.");
});
</script>
</body>
</html>
"""


def html_painel(versao: str) -> str:
    """Documento do painel com a versão do servidor no ``ui/initialize``."""
    return _HTML.replace("__VERSAO__", versao)
