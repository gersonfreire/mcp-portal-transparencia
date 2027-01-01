"""Exportação de listas em Markdown e CSV, com a fonte da consulta.

Funções puras, sem rede: recebem os itens já consultados (e o bloco ``fonte``
da trilha de auditoria) e devolvem o texto pronto para colar num documento ou
salvar como arquivo. Nenhum relatório é guardado no servidor.
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any


def achatar(item: Any, prefixo: str = "") -> dict[str, Any]:
    """Achata um registro: objetos aninhados viram colunas com ponto (``orgao.nome``).

    Listas dentro do registro viram JSON compacto numa célula só, para não
    perder o conteúdo nem quebrar a tabela.
    """
    if not isinstance(item, dict):
        return {prefixo or "valor": _celula(item)}
    plano: dict[str, Any] = {}
    for chave, valor in item.items():
        nome = f"{prefixo}.{chave}" if prefixo else str(chave)
        if isinstance(valor, dict) and valor:
            plano.update(achatar(valor, nome))
        else:
            plano[nome] = _celula(valor)
    return plano


def _celula(valor: Any) -> Any:
    if isinstance(valor, (list, dict)):
        return json.dumps(valor, ensure_ascii=False, separators=(",", ":"))
    return valor


def _colunas(planos: list[dict[str, Any]]) -> list[str]:
    """Cabeçalho estável: ordem da primeira aparição de cada coluna."""
    colunas: list[str] = []
    for plano in planos:
        for nome in plano:
            if nome not in colunas:
                colunas.append(nome)
    return colunas


def _texto(valor: Any) -> str:
    """Valor como texto da célula: número cru, sem formatação de moeda."""
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return str(valor)


def _linhas_fonte(fonte: dict[str, Any] | None) -> list[str]:
    """Resumo da fonte em linhas de texto, a partir do bloco da trilha de auditoria."""
    if not fonte:
        return []
    linhas = [f"Fonte: {fonte.get('api', 'API de Dados do Portal da Transparência (CGU)')}"]
    for consulta in fonte.get("consultas", []):
        partes = [f"Consulta: {consulta.get('consulta', '')}"]
        parametros = consulta.get("parametros") or {}
        if parametros:
            partes.append("parâmetros: " + ", ".join(f"{k}={v}" for k, v in parametros.items()))
        if consulta.get("meses_consultados"):
            partes.append("meses consultados: " + ", ".join(
                str(mes) for mes in consulta["meses_consultados"]))
        if consulta.get("consultas_agrupadas"):
            partes.append(f"consultas mensais agrupadas: {consulta['consultas_agrupadas']}")
        if consulta.get("pagina_inicial") is not None:
            partes.append(f"página inicial: {consulta['pagina_inicial']}")
        if consulta.get("paginas_lidas"):
            partes.append(f"páginas lidas: {consulta['paginas_lidas']}")
        if consulta.get("consultado_em"):
            partes.append(f"consultado em: {consulta['consultado_em']}")
        if consulta.get("cache"):
            paginas = consulta.get("paginas_em_cache")
            detalhe = f" ({paginas} página(s))" if paginas else ""
            partes.append(f"resposta do cache{detalhe}, da consulta original acima")
        if consulta.get("registros") is not None:
            partes.append(f"registros devolvidos: {consulta['registros']}")
        if consulta.get("resultado") == "erro":
            partes.append(f"resultado: erro ({consulta.get('erro', '')})")
        if consulta.get("url"):
            partes.append(f"URL: {consulta['url']}")
        linhas.append("; ".join(partes))
    if fonte.get("falhas"):
        linhas.append(f"Consultas que falharam: {fonte['falhas']}")
    if fonte.get("documentacao"):
        linhas.append(f"Documentação da API: {fonte['documentacao']}")
    return linhas


def _linhas_cruzamento(cruzamento: Any) -> list[str]:
    """Cruzamento sugerido em linhas de texto, para o topo do CSV."""
    if not cruzamento:
        return []
    blocos = cruzamento if isinstance(cruzamento, list) else [cruzamento]
    linhas = []
    for bloco in blocos:
        if isinstance(bloco, dict):
            linhas.append("Cruzamento sugerido: " + json.dumps(bloco, ensure_ascii=False))
    return linhas


def para_csv(itens: list[Any], fonte: dict[str, Any] | None = None, aviso: str | None = None,
             cruzamento: Any = None) -> str:
    """CSV com cabeçalho estável e números crus (separador vírgula, decimal em ponto).

    As linhas começadas por ``#`` no topo trazem a fonte e, quando a
    exportação é parcial, o aviso — dá para apagá-las ou ignorá-las na leitura
    (ex.: ``pandas.read_csv(..., comment='#')``).
    """
    saida = io.StringIO()
    for linha in _linhas_fonte(fonte):
        saida.write(f"# {linha}\n")
    for linha in _linhas_cruzamento(cruzamento):
        saida.write(f"# {linha}\n")
    if aviso:
        saida.write(f"# Aviso: {aviso}\n")
    planos = [achatar(item) for item in itens]
    colunas = _colunas(planos)
    if not colunas:
        saida.write("# Nenhum registro retornado nesta consulta.\n")
        return saida.getvalue()
    escritor = csv.writer(saida, lineterminator="\n")
    escritor.writerow(colunas)
    for plano in planos:
        escritor.writerow([_texto(plano.get(coluna)) for coluna in colunas])
    return saida.getvalue()


def _celula_markdown(valor: Any) -> str:
    return _texto(valor).replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>")


def para_markdown(
    titulo: str,
    parametros: dict[str, Any] | None,
    itens: list[Any],
    fonte: dict[str, Any] | None = None,
    aviso: str | None = None,
    totais: dict[str, Any] | None = None,
    cruzamento: Any = None,
) -> str:
    """Relatório em Markdown: título, parâmetros, fonte, aviso e tabela de registros."""
    partes = [f"# {titulo}", ""]
    if parametros:
        partes += ["## Parâmetros da consulta", "", "| Parâmetro | Valor |", "|---|---|"]
        partes += [f"| {_celula_markdown(k)} | {_celula_markdown(v)} |" for k, v in parametros.items()]
        partes.append("")
    linhas_fonte = _linhas_fonte(fonte)
    if linhas_fonte:
        partes += ["## Fonte", ""]
        partes += [f"- {linha}" for linha in linhas_fonte]
        partes.append("")
    if aviso:
        partes += [f"> **Aviso:** {aviso}", ""]
    if totais:
        partes += ["## Totais dos registros exportados", "", "| Campo | Total |", "|---|---|"]
        partes += [f"| {_celula_markdown(k)} | {_celula_markdown(v)} |" for k, v in totais.items()]
        partes.append("")
    if cruzamento:
        blocos = cruzamento if isinstance(cruzamento, list) else [cruzamento]
        partes += ["## Cruzamento sugerido", ""]
        partes += _tabela([b for b in blocos if isinstance(b, dict)])
        partes.append("")
    partes += [f"## Registros ({len(itens)})", ""]
    planos = [achatar(item) for item in itens]
    colunas = _colunas(planos)
    if not colunas:
        partes.append("Nenhum registro retornado nesta consulta.")
    else:
        partes.append("| " + " | ".join(_celula_markdown(c) for c in colunas) + " |")
        partes.append("|" + "---|" * len(colunas))
        for plano in planos:
            partes.append("| " + " | ".join(_celula_markdown(plano.get(c)) for c in colunas) + " |")
    return "\n".join(partes) + "\n"


def _tabela(itens: list[Any]) -> list[str]:
    planos = [achatar(item) for item in itens]
    colunas = _colunas(planos)
    if not colunas:
        return ["Nenhum registro retornado nesta consulta."]
    linhas = ["| " + " | ".join(_celula_markdown(c) for c in colunas) + " |",
              "|" + "---|" * len(colunas)]
    linhas += ["| " + " | ".join(_celula_markdown(plano.get(c)) for c in colunas) + " |"
               for plano in planos]
    return linhas


def para_markdown_secoes(
    titulo: str,
    parametros: dict[str, Any] | None,
    secoes: list[tuple[str, list[Any]]],
    fonte: dict[str, Any] | None = None,
    aviso: str | None = None,
    cruzamento: Any = None,
) -> str:
    """Relatório em Markdown de uma resposta combinada: uma tabela por seção.

    Serve às ferramentas que juntam várias consultas (dossiê, sanções,
    resumo agrupado): cada parte vira uma seção com a própria tabela, e a
    fonte — com as consultas que falharam — vai no topo, como nas listas.
    """
    partes = [f"# {titulo}", ""]
    if parametros:
        partes += ["## Parâmetros da consulta", "", "| Parâmetro | Valor |", "|---|---|"]
        partes += [f"| {_celula_markdown(k)} | {_celula_markdown(v)} |" for k, v in parametros.items()]
        partes.append("")
    linhas_fonte = _linhas_fonte(fonte)
    if linhas_fonte:
        partes += ["## Fonte", ""]
        partes += [f"- {linha}" for linha in linhas_fonte]
        partes.append("")
    if aviso:
        partes += [f"> **Aviso:** {aviso}", ""]
    for nome, itens in secoes:
        partes += [f"## {nome} ({len(itens)})", ""]
        partes += _tabela(itens)
        partes.append("")
    if cruzamento:
        blocos = cruzamento if isinstance(cruzamento, list) else [cruzamento]
        partes += ["## Cruzamento sugerido", ""]
        partes += _tabela([b for b in blocos if isinstance(b, dict)])
        partes.append("")
    return "\n".join(partes) + "\n"


def para_csv_secoes(
    secoes: list[tuple[str, list[Any]]],
    fonte: dict[str, Any] | None = None,
    aviso: str | None = None,
    cruzamento: Any = None,
) -> str:
    """CSV de uma resposta combinada: uma tabela só, com a coluna ``secao``.

    Cada registro carrega o nome da seção de onde veio; as colunas são a
    união das seções, na ordem da primeira aparição. Fonte e aviso vão nas
    linhas ``#`` do topo, como no CSV de lista.
    """
    saida = io.StringIO()
    for linha in _linhas_fonte(fonte):
        saida.write(f"# {linha}\n")
    for linha in _linhas_cruzamento(cruzamento):
        saida.write(f"# {linha}\n")
    if aviso:
        saida.write(f"# Aviso: {aviso}\n")
    planos: list[dict[str, Any]] = []
    for nome, itens in secoes:
        for item in itens:
            planos.append({"secao": nome, **achatar(item)})
    colunas = _colunas(planos)
    if not colunas:
        saida.write("# Nenhum registro retornado nesta consulta.\n")
        return saida.getvalue()
    escritor = csv.writer(saida, lineterminator="\n")
    escritor.writerow(colunas)
    for plano in planos:
        escritor.writerow([_texto(plano.get(coluna)) for coluna in colunas])
    return saida.getvalue()
