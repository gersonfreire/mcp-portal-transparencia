import asyncio
from datetime import datetime

from portal_transparencia_mcp.ratelimit import FUSO_BRASILIA, LimitadorRequisicoes, limite_geral


def test_limite_por_horario():
    assert limite_geral(datetime(2026, 12, 16, 3, 0, tzinfo=FUSO_BRASILIA)) == 700
    assert limite_geral(datetime(2026, 12, 16, 6, 0, tzinfo=FUSO_BRASILIA)) == 400
    assert limite_geral(datetime(2026, 12, 16, 23, 59, tzinfo=FUSO_BRASILIA)) == 400


def test_espera_quando_esgota_janela_restrita():
    relogio = {"t": 0.0}
    esperas = []

    async def dormir(s):
        esperas.append(s)
        relogio["t"] += s

    lim = LimitadorRequisicoes(fator=1.0, relogio=lambda: relogio["t"],
                               agora=lambda: datetime(2026, 12, 16, 12, 0, tzinfo=FUSO_BRASILIA), dormir=dormir)

    async def rodar():
        for _ in range(180):
            await lim.aguardar("/api-de-dados/despesas/documentos-por-favorecido")
        assert esperas == []
        await lim.aguardar("/api-de-dados/despesas/documentos-por-favorecido")
        assert esperas and 59 < esperas[0] <= 60.1

    asyncio.run(rodar())


def test_fator_reduz_limite():
    relogio = {"t": 0.0}
    esperas = []

    async def dormir(s):
        esperas.append(s)
        relogio["t"] += s

    lim = LimitadorRequisicoes(fator=0.5, relogio=lambda: relogio["t"],
                               agora=lambda: datetime(2026, 12, 16, 12, 0, tzinfo=FUSO_BRASILIA), dormir=dormir)

    async def rodar():
        for _ in range(200):
            await lim.aguardar("/api-de-dados/contratos")
        assert esperas == []
        await lim.aguardar("/api-de-dados/contratos")
        assert esperas

    asyncio.run(rodar())
