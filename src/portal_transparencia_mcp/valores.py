"""Conversão de valores em reais ("1.234,56") para número e totais simples sobre listas."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

# Valor monetário no formato brasileiro, com centavos: "1.234,56", "-10,00", "R$ 5,00".
_MOEDA = re.compile(r"^\s*(-)?\s*(?:R\$\s*)?(\d{1,3}(?:\.\d{3})+|\d+),(\d{1,2})\s*$")

# Campos cujo nome indica dinheiro. Só esses são convertidos e somados.
_CAMPO_DINHEIRO = re.compile(
    r"valor|empenhad|liquidad|^pago$|pagament|saldo|remunera|multa|abate|jeton|honorario|"
    r"desconto|montante|gasto|repasse|contrapartida|outrasremuneracoes",
    re.IGNORECASE,
)


def eh_campo_dinheiro(nome: str) -> bool:
    return bool(_CAMPO_DINHEIRO.search(nome))


def texto_para_numero(texto: str) -> float | None:
    """Converte "1.234,56" em 1234.56. Devolve None se o texto não for um valor em reais."""
    m = _MOEDA.match(texto)
    if not m:
        return None
    sinal, inteiro, centavos = m.groups()
    numero = float(f"{inteiro.replace('.', '')}.{centavos}")
    return -numero if sinal else numero


def converter(obj: Any) -> Any:
    """Percorre dicionários e listas trocando valores em reais escritos como texto por números.

    Só converte campos cujo nome indica dinheiro (valor, empenhado, pago, saldo...). Códigos,
    datas e documentos ficam como estão.
    """
    if isinstance(obj, list):
        return [converter(x) for x in obj]
    if isinstance(obj, dict):
        novo = {}
        for k, v in obj.items():
            if isinstance(v, str) and eh_campo_dinheiro(str(k)):
                n = texto_para_numero(v)
                novo[k] = v if n is None else n
            else:
                novo[k] = converter(v)
        return novo
    return obj


def totais(itens: list[Any]) -> dict[str, float]:
    """Soma, item a item, os campos de dinheiro numéricos do primeiro nível de cada registro."""
    somas: dict[str, float] = {}
    for item in itens:
        if not isinstance(item, dict):
            continue
        for k, v in item.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and eh_campo_dinheiro(k):
                somas[k] = somas.get(k, 0.0) + float(v)
    return {k: round(v, 2) for k, v in somas.items()}


def pegar(item: Any, caminho: str) -> Any:
    """Lê um campo aninhado por pontos, por exemplo "fornecedor.nome"."""
    atual = item
    for parte in caminho.split("."):
        if isinstance(atual, dict) and parte in atual:
            atual = atual[parte]
        else:
            return None
    return atual


def agrupar(itens: list[Any], campo: str, limite: int = 50) -> dict[str, Any]:
    """Agrupa os registros pelo campo informado, com contagem e soma dos campos de dinheiro."""
    grupos: dict[str, dict[str, Any]] = {}
    for item in itens:
        chave = pegar(item, campo)
        if isinstance(chave, (dict, list)):
            chave = None
        rotulo = "(sem valor)" if chave in (None, "") else str(chave)
        g = grupos.setdefault(rotulo, {campo: rotulo, "quantidade": 0, "itens": []})
        g["quantidade"] += 1
        g["itens"].append(item)
    linhas = []
    for g in grupos.values():
        soma = totais(g.pop("itens"))
        linhas.append({**g, **soma})
    campos_valor = sorted({k for linha in linhas for k in linha if k not in (campo, "quantidade")})
    ordem = campos_valor[0] if campos_valor else "quantidade"
    linhas.sort(key=lambda linha: linha.get(ordem, 0), reverse=True)
    return {
        "agrupado_por": campo,
        "ordenado_por": ordem,
        "grupos": len(linhas),
        "linhas": linhas[:limite],
        "linhas_omitidas": max(0, len(linhas) - limite),
    }


def sem_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
