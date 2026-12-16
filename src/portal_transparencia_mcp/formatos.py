"""Conversões de formatos aceitos pelas ferramentas para os formatos que a API exige."""

from __future__ import annotations

import re
from datetime import date

from .cliente import ErroPortal


def so_digitos(valor: str | None) -> str | None:
    if valor is None or str(valor).strip() == "":
        return None
    return re.sub(r"\D", "", str(valor))


def documento(valor: str | None, nome: str = "documento") -> str | None:
    """CPF (11 dígitos) ou CNPJ (14 dígitos), sem pontuação."""
    d = so_digitos(valor)
    if d is None:
        return None
    if len(d) not in (11, 14):
        raise ErroPortal(f"{nome} deve ter 11 dígitos (CPF) ou 14 (CNPJ); recebido {len(d)} dígitos.")
    return d


def data(valor: str | None, nome: str = "data") -> str | None:
    """Aceita DD/MM/AAAA ou AAAA-MM-DD e devolve DD/MM/AAAA."""
    if valor is None or str(valor).strip() == "":
        return None
    v = str(valor).strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", v)
    if m:
        a, mes, d = (int(x) for x in m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", v)
        if not m:
            raise ErroPortal(f"{nome} deve estar no formato DD/MM/AAAA (recebido {v!r}).")
        d, mes, a = (int(x) for x in m.groups())
    try:
        date(a, mes, d)
    except ValueError:
        raise ErroPortal(f"{nome} não é uma data válida: {v!r}.") from None
    return f"{d:02d}/{mes:02d}/{a:04d}"


def _ano_mes(valor: str, nome: str) -> tuple[int, int]:
    v = str(valor).strip()
    for padrao, ordem in ((r"(\d{4})-?(\d{2})", "am"), (r"(\d{1,2})/(\d{4})", "ma")):
        m = re.fullmatch(padrao, v)
        if m:
            x, y = (int(g) for g in m.groups())
            a, mes = (x, y) if ordem == "am" else (y, x)
            if 1 <= mes <= 12 and 1900 <= a <= 2100:
                return a, mes
    raise ErroPortal(f"{nome} deve ser um mês no formato AAAAMM, AAAA-MM ou MM/AAAA (recebido {v!r}).")


def mes_ano_int(valor: str | int | None, nome: str = "mes_ano") -> int | None:
    """Formato AAAAMM (inteiro), usado por mesAno nos benefícios e transferências."""
    if valor is None or str(valor).strip() == "":
        return None
    a, m = _ano_mes(str(valor), nome)
    return a * 100 + m


def mes_barra_ano(valor: str | None, nome: str = "mes") -> str | None:
    """Formato MM/AAAA, usado por mesAnoInicio/mesAnoFim e mesExtrato*."""
    if valor is None or str(valor).strip() == "":
        return None
    a, m = _ano_mes(str(valor), nome)
    return f"{m:02d}/{a:04d}"
