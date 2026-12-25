"""Configuração lida de variáveis de ambiente. A chave da API nunca é gravada em disco."""

from __future__ import annotations

import os
from dataclasses import dataclass

ENV_CHAVE = "PORTAL_TRANSPARENCIA_API_KEY"
BASE_URL_PADRAO = "https://api.portaldatransparencia.gov.br"

COMO_OBTER_CHAVE = (
    "A chave da API do Portal da Transparência não está configurada. "
    "Para obter uma chave gratuita: 1) entre em "
    "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email ; "
    "2) faça login com sua conta gov.br (nível prata ou ouro, ou CPF e senha com "
    "verificação em duas etapas ligada); 3) a chave chega no e-mail da sua conta gov.br. "
    f"Depois defina a variável de ambiente {ENV_CHAVE} com essa chave no ambiente "
    "onde o servidor roda e reinicie o servidor. Não cole a chave na conversa."
)


def _float(nome: str, padrao: float) -> float:
    try:
        return float(os.environ.get(nome, padrao))
    except ValueError:
        return padrao


def _int(nome: str, padrao: int) -> int:
    try:
        return int(os.environ.get(nome, padrao))
    except ValueError:
        return padrao


def _ligado(nome: str, padrao: bool = True) -> bool:
    bruto = os.environ.get(nome)
    if bruto is None:
        return padrao
    return bruto.strip().lower() not in ("0", "false", "nao", "não", "no", "off")


@dataclass(frozen=True)
class Config:
    chave: str | None
    base_url: str = BASE_URL_PADRAO
    timeout: float = 60.0
    # Fração dos limites oficiais que o servidor se permite usar (margem de segurança).
    fator_limite: float = 0.9
    max_caracteres: int = 60_000
    max_paginas: int = 20
    # Converte valores em reais escritos como texto ("1.234,56") para número.
    valores_numericos: bool = True
    # Tempo de guarda do cache de respostas, em segundos. None = variável não definida,
    # vale a tabela de classes de cache.py; 0 desliga o cache.
    cache_segundos: int | None = None
    # Pedido de estrela no GitHub, uma vez por sessão, fora do dado e do bloco fonte.
    # PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA=0 desliga.
    pedido_estrela: bool = True

    @classmethod
    def do_ambiente(cls) -> "Config":
        chave = (os.environ.get(ENV_CHAVE) or "").strip() or None
        cache_bruto = os.environ.get("PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS")
        try:
            cache_segundos = None if cache_bruto is None else max(int(cache_bruto), 0)
        except ValueError:
            cache_segundos = None
        return cls(
            chave=chave,
            base_url=os.environ.get("PORTAL_TRANSPARENCIA_BASE_URL", BASE_URL_PADRAO).rstrip("/"),
            timeout=_float("PORTAL_TRANSPARENCIA_TIMEOUT", 60.0),
            fator_limite=min(max(_float("PORTAL_TRANSPARENCIA_FATOR_LIMITE", 0.9), 0.1), 1.0),
            max_caracteres=max(_int("PORTAL_TRANSPARENCIA_MAX_CARACTERES", 60_000), 5_000),
            max_paginas=max(_int("PORTAL_TRANSPARENCIA_MAX_PAGINAS", 20), 1),
            valores_numericos=_ligado("PORTAL_TRANSPARENCIA_VALORES_NUMERICOS"),
            cache_segundos=cache_segundos,
            pedido_estrela=_ligado("PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA"),
        )
