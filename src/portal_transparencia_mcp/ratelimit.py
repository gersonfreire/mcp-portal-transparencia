"""Limitador de requisições por minuto, seguindo as regras publicadas pelo Portal.

Regras (página oficial da API de Dados, consultada em 16/12/2026):
- 00:00 às 05:59 (horário de Brasília): 700 requisições por minuto;
- 06:00 às 23:59: 400 requisições por minuto;
- APIs restritas: 180 requisições por minuto.
Exceder os limites pode suspender a chave, então o servidor espera em vez de exceder.
"""

from __future__ import annotations

import asyncio
import math
import time
from collections import deque
from datetime import datetime
from typing import Callable
from zoneinfo import ZoneInfo

FUSO_BRASILIA = ZoneInfo("America/Sao_Paulo")
LIMITE_DIURNO = 400
LIMITE_NOTURNO = 700
LIMITE_RESTRITAS = 180

ENDPOINTS_RESTRITOS = frozenset(
    {
        "/api-de-dados/despesas/documentos-por-favorecido",
        "/api-de-dados/bolsa-familia-disponivel-por-cpf-ou-nis",
        "/api-de-dados/bolsa-familia-por-municipio",
        "/api-de-dados/bolsa-familia-sacado-por-nis",
        "/api-de-dados/auxilio-emergencial-beneficiario-por-municipio",
        "/api-de-dados/auxilio-emergencial-por-cpf-ou-nis",
        "/api-de-dados/auxilio-emergencial-por-municipio",
        "/api-de-dados/seguro-defeso-codigo",
    }
)


def limite_geral(agora: datetime) -> int:
    hora = agora.astimezone(FUSO_BRASILIA).hour
    return LIMITE_NOTURNO if hora < 6 else LIMITE_DIURNO


class _Janela:
    """Janela deslizante de 60 segundos."""

    def __init__(self) -> None:
        self.marcas: deque[float] = deque()

    def espera_necessaria(self, limite: int, agora: float) -> float:
        while self.marcas and agora - self.marcas[0] >= 60.0:
            self.marcas.popleft()
        if len(self.marcas) < limite:
            return 0.0
        return 60.0 - (agora - self.marcas[0]) + 0.01


class LimitadorRequisicoes:
    def __init__(
        self,
        fator: float = 0.9,
        relogio: Callable[[], float] = time.monotonic,
        agora: Callable[[], datetime] = lambda: datetime.now(FUSO_BRASILIA),
        dormir: Callable[[float], "asyncio.Future"] | None = None,
    ) -> None:
        self.fator = fator
        self._relogio = relogio
        self._agora = agora
        self._dormir = dormir or asyncio.sleep
        self._geral = _Janela()
        self._restritas = _Janela()
        self._trava = asyncio.Lock()

    def _limite(self, base: int) -> int:
        return max(1, math.floor(base * self.fator))

    async def aguardar(self, caminho: str) -> float:
        """Espera até haver espaço para mais uma requisição. Devolve os segundos esperados."""
        restrito = caminho in ENDPOINTS_RESTRITOS
        esperado = 0.0
        async with self._trava:
            while True:
                agora = self._relogio()
                espera = self._geral.espera_necessaria(self._limite(limite_geral(self._agora())), agora)
                if restrito:
                    espera = max(espera, self._restritas.espera_necessaria(self._limite(LIMITE_RESTRITAS), agora))
                if espera <= 0:
                    break
                esperado += espera
                await self._dormir(espera)
            marca = self._relogio()
            self._geral.marcas.append(marca)
            if restrito:
                self._restritas.marcas.append(marca)
        return esperado
