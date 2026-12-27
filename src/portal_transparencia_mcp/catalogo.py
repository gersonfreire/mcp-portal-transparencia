"""Catálogo das consultas GET documentadas da API de Dados (gerado a partir do Swagger oficial)."""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Any

PREFIXO = "/api-de-dados"


@dataclass(frozen=True)
class Parametro:
    nome: str
    obrigatorio: bool
    local: str  # "query" ou "path"
    tipo: str  # "string" ou "integer"
    descricao: str


@dataclass(frozen=True)
class Endpoint:
    caminho: str
    grupo: str
    resumo: str
    descricao: str
    parametros: tuple[Parametro, ...]
    descontinuado: bool
    restrito: bool

    @property
    def paginado(self) -> bool:
        return any(p.nome == "pagina" for p in self.parametros)

    def parametro(self, nome: str) -> Parametro | None:
        return next((p for p in self.parametros if p.nome == nome), None)

    def como_dict(self) -> dict[str, Any]:
        return {
            "caminho": self.caminho,
            "grupo": self.grupo,
            "resumo": self.resumo,
            "descricao": self.descricao,
            "descontinuado": self.descontinuado,
            "restrito_180_por_minuto": self.restrito,
            "parametros": [
                {
                    "nome": p.nome,
                    "obrigatorio": p.obrigatorio,
                    "onde": "caminho" if p.local == "path" else "query",
                    "tipo": p.tipo,
                    "descricao": p.descricao,
                }
                for p in self.parametros
            ],
        }


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


@lru_cache(maxsize=1)
def carregar() -> dict[str, Endpoint]:
    bruto = json.loads(resources.files(__package__).joinpath("catalog.json").read_text(encoding="utf-8"))
    out: dict[str, Endpoint] = {}
    for e in bruto["endpoints"]:
        out[e["path"]] = Endpoint(
            caminho=e["path"],
            grupo=e["tag"],
            resumo=e["summary"],
            descricao=e.get("description", ""),
            parametros=tuple(
                Parametro(p["name"], p["required"], p["in"], p["type"], p.get("description", "")) for p in e["params"]
            ),
            descontinuado=e.get("deprecated", False),
            restrito=e.get("restricted", False),
        )
    return out


@lru_cache(maxsize=1)
def gerado_em() -> str | None:
    """Data em que o catálogo guardado no pacote foi gerado do Swagger oficial."""
    bruto = json.loads(resources.files(__package__).joinpath("catalog.json").read_text(encoding="utf-8"))
    return bruto.get("generated")


def normalizar_caminho(caminho: str) -> str:
    c = caminho.strip()
    c = re.sub(r"^https?://[^/]+", "", c)
    c = c.split("?", 1)[0].rstrip("/")
    if not c.startswith("/"):
        c = "/" + c
    if not c.startswith(PREFIXO):
        c = PREFIXO + c
    return c


def resolver(caminho: str) -> tuple[Endpoint, dict[str, str]]:
    """Encontra o endpoint de um caminho, aceitando o modelo ({id}) ou o valor já preenchido.

    Devolve o endpoint e os valores de caminho já presentes. Levanta KeyError se não existir.
    """
    c = normalizar_caminho(caminho)
    cat = carregar()
    if c in cat:
        return cat[c], {}
    for modelo, ep in cat.items():
        if "{" not in modelo:
            continue
        padrao = "^" + re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>[^/]+)", re.escape(modelo)) + "$"
        m = re.match(padrao, c)
        if m:
            return ep, m.groupdict()
    raise KeyError(c)


def buscar(termo: str | None = None, grupo: str | None = None) -> list[Endpoint]:
    eps = list(carregar().values())
    if grupo:
        g = _sem_acento(grupo)
        eps = [e for e in eps if g in _sem_acento(e.grupo)]
    if termo:
        palavras = _sem_acento(termo).split()
        def texto(e: Endpoint) -> str:
            return _sem_acento(" ".join([e.caminho, e.grupo, e.resumo, e.descricao, *[p.nome for p in e.parametros]]))
        eps = [e for e in eps if all(p in texto(e) for p in palavras)]
    return sorted(eps, key=lambda e: (e.grupo, e.caminho))


def grupos() -> dict[str, int]:
    out: dict[str, int] = {}
    for e in carregar().values():
        out[e.grupo] = out.get(e.grupo, 0) + 1
    return dict(sorted(out.items()))
