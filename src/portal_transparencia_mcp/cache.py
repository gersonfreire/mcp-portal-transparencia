"""Cache de respostas da API, só em memória, separado por chave de API.

Consultas repetidas na mesma conversa são comuns (dossiê e checagem de sanções leem os
mesmos cadastros, pergunta de acompanhamento refaz a consulta anterior). Guardar a
resposta crua por pouco tempo poupa o limite de requisições da chave e o tempo de espera.

Cuidados: nada vai para disco; a chave de cada entrada é um HMAC com segredo aleatório
do processo, então nem a chave de API nem documento consultado (CPF, NIS) aparecem em
texto legível; cada chave de API tem o próprio balde, para a resposta obtida com a chave
de um usuário nunca ser servida a outro.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Callable

from . import catalogo

MAX_ENTRADAS_CACHE = 256
MAX_BYTES_CACHE = 32 * 1024 * 1024
MAX_BYTES_ENTRADA = 1024 * 1024

TTL_ORGAOS = 24 * 3600
TTL_SENSIVEL = 2 * 60
TTL_PADRAO = 10 * 60
TTL_MAXIMO = 24 * 3600

CAMINHOS_ORGAOS = ("/api-de-dados/orgaos-siafi", "/api-de-dados/orgaos-siape")
GRUPOS_SENSIVEIS = ("Sanções", "Servidores do Poder Executivo Federal")
# Parâmetros que carregam documento de pessoa: a resposta merece guarda curta.
PARAMETROS_DOCUMENTO = frozenset({
    "cpf", "nis", "cpfCnpj", "cpfCnpjFavorecido", "cpfOcupante", "cpfPortador",
    "cpfSancionado", "codigoSancionado", "codigoFavorecido", "codigoBeneficiario",
})


def ttl_da_consulta(ep: catalogo.Endpoint, parametros: dict[str, Any],
                    configurado: int | None) -> int:
    """Tempo de guarda, em segundos, para uma consulta.

    Com a variável de ambiente definida, ela vale para todas as consultas (0 desliga).
    Sem ela, vale a tabela de classes: órgãos por um dia; consultas restritas, de
    sanções, de servidores ou com documento de pessoa por 2 minutos; demais por 10.
    """
    if configurado is not None:
        return min(max(configurado, 0), TTL_MAXIMO)
    if ep.caminho in CAMINHOS_ORGAOS:
        return TTL_ORGAOS
    if ep.restrito or ep.grupo in GRUPOS_SENSIVEIS or PARAMETROS_DOCUMENTO & parametros.keys():
        return TTL_SENSIVEL
    return TTL_PADRAO


@dataclass
class _Entrada:
    marca: str  # balde da chave de API que obteve a resposta
    texto: str  # resposta crua da API, em JSON
    consultado_em: str  # horário da consulta original, para a trilha de auditoria
    guardada_em: float  # relógio monotônico, para o vencimento
    ttl: int

    @property
    def tamanho(self) -> int:
        return len(self.texto.encode())


class CacheRespostas:
    """Respostas guardadas por página, com descarte das menos usadas recentemente."""

    def __init__(self, relogio: Callable[[], float] = time.monotonic,
                 max_entradas: int = MAX_ENTRADAS_CACHE,
                 max_bytes: int = MAX_BYTES_CACHE) -> None:
        self._relogio = relogio
        self._max_entradas = max_entradas
        self._max_bytes = max_bytes
        self._segredo = secrets.token_bytes(32)
        self._entradas: OrderedDict[str, _Entrada] = OrderedDict()
        self._bytes = 0

    def _resumo(self, material: str) -> str:
        return hmac.new(self._segredo, material.encode(), hashlib.sha256).hexdigest()

    def marca_da_chave(self, chave: str) -> str:
        """Identifica o balde de uma chave de API sem guardar a chave."""
        return self._resumo("chave:" + chave)

    def chave_da_consulta(self, marca: str, caminho: str, url: str,
                          parametros: dict[str, Any]) -> str:
        material = json.dumps(
            [marca, caminho, url, sorted(parametros.items())],
            ensure_ascii=False, separators=(",", ":"), default=str,
        )
        return self._resumo(material)

    def buscar(self, chave_cache: str) -> tuple[Any, str, int] | None:
        """Devolve (dados, consultado_em, idade_segundos) ou None se não há ou venceu."""
        entrada = self._entradas.get(chave_cache)
        if entrada is None:
            return None
        idade = self._relogio() - entrada.guardada_em
        if idade >= entrada.ttl:
            self._remover(chave_cache)
            return None
        self._entradas.move_to_end(chave_cache)
        return json.loads(entrada.texto), entrada.consultado_em, int(idade)

    def guardar(self, chave_cache: str, marca: str, dados: Any,
                consultado_em: str, ttl: int) -> None:
        if ttl <= 0:
            return
        texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
        if len(texto.encode()) > MAX_BYTES_ENTRADA:
            return
        self._limpar_vencidas()
        if chave_cache in self._entradas:
            self._remover(chave_cache)
        entrada = _Entrada(marca, texto, consultado_em, self._relogio(), ttl)
        self._entradas[chave_cache] = entrada
        self._bytes += entrada.tamanho
        while len(self._entradas) > self._max_entradas or self._bytes > self._max_bytes:
            self._remover(next(iter(self._entradas)))

    def limpar_da_chave(self, chave: str) -> int:
        """Apaga o balde de uma chave de API; devolve quantas entradas saíram."""
        marca = self.marca_da_chave(chave)
        apagadas = [k for k, e in self._entradas.items() if e.marca == marca]
        for k in apagadas:
            self._remover(k)
        return len(apagadas)

    def _remover(self, chave_cache: str) -> None:
        entrada = self._entradas.pop(chave_cache, None)
        if entrada is not None:
            self._bytes -= entrada.tamanho

    def _limpar_vencidas(self) -> None:
        agora = self._relogio()
        vencidas = [k for k, e in self._entradas.items() if agora - e.guardada_em >= e.ttl]
        for k in vencidas:
            self._remover(k)
