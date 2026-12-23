"""Lista de municípios do IBGE guardada no pacote, para achar o código pelo nome.

Gerada por scripts/gerar_municipios.py a partir da API de localidades do IBGE;
a fonte e a data da geração ficam no próprio arquivo municipios.json.
Em tempo de execução nada é buscado na rede.
"""

from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources
from typing import Any

from . import valores
from .cliente import ErroPortal

UFS = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG",
    "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
}


def normalizar(texto: str) -> str:
    return " ".join(valores.sem_acentos(texto).lower().replace(",", " ").replace("-", " ").split())


@lru_cache(maxsize=1)
def _dados() -> dict[str, Any]:
    texto = resources.files(__package__).joinpath("municipios.json").read_text(encoding="utf-8")
    return json.loads(texto)


def separar_uf(nome: str, uf: str | None) -> tuple[str, str | None]:
    """Aceita a UF no parâmetro ou no fim do nome: "Vitória, ES", "vitoria es"."""
    if uf:
        sigla = uf.strip().upper()
        if sigla not in UFS:
            raise ErroPortal(f"UF inválida: {uf!r}. Use a sigla de 2 letras, como ES ou SP.")
        return nome.strip(), sigla
    partes = normalizar(nome).split()
    if len(partes) > 1 and partes[-1].upper() in UFS:
        return " ".join(partes[:-1]), partes[-1].upper()
    return nome.strip(), None


def buscar(nome: str, uf: str | None = None, limite: int = 20) -> dict[str, Any]:
    procurado, sigla = separar_uf(nome, uf)
    alvo = normalizar(procurado)
    if len(alvo) < 2:
        raise ErroPortal("Informe o nome do município, por exemplo 'Vitória' com uf='ES'.")
    lista = _dados()["municipios"]
    if sigla:
        lista = [m for m in lista if m["uf"] == sigla]
    exatos = [m for m in lista if normalizar(m["nome"]) == alvo]
    if exatos:
        achados, criterio = exatos, "nome exato"
    else:
        palavras = alvo.split()
        achados = [m for m in lista if all(p in normalizar(m["nome"]) for p in palavras)]
        criterio = "parte do nome"
    return {
        "nome_procurado": procurado,
        "uf": sigla,
        "criterio": criterio,
        "quantidade": len(achados),
        "municipios": achados[:limite],
        **({"cortado_em": limite} if len(achados) > limite else {}),
        "como_usar": "use codigo_ibge em beneficios_por_municipio e nas consultas por município",
        "fonte_lista": f"{_dados()['fonte']}, gerada em {_dados()['gerado_em']}",
    }
