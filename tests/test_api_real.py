"""Testes contra a API real do Portal da Transparência.

Ficam fora da rodada normal (veja addopts em pyproject.toml) e só rodam com:

    pytest -m api_real

e com a chave em PORTAL_TRANSPARENCIA_API_KEY. Sem a chave, são pulados.
Conferem o formato das respostas, não os valores, que mudam com o tempo.
Fazem poucas requisições, bem abaixo do limite por minuto.
"""
import asyncio
import os

import pytest

from portal_transparencia_mcp import server
from portal_transparencia_mcp.cliente import PortalCliente
from portal_transparencia_mcp.config import Config

pytestmark = [
    pytest.mark.api_real,
    pytest.mark.skipif(not os.environ.get("PORTAL_TRANSPARENCIA_API_KEY"),
                       reason="sem PORTAL_TRANSPARENCIA_API_KEY"),
]

# CNPJ público do Banco do Brasil, usado só como exemplo de órgão com contratos.
CNPJ_EXEMPLO = "00000000000191"


async def _chamar(_ferramenta, /, **args):
    res = await server.mcp.call_tool(_ferramenta, args)
    assert not res.is_error, res.content[0].text
    return res.structured_content


def _rodar(passos):
    async def tudo():
        c = PortalCliente(Config.do_ambiente())
        server.definir_cliente(c)
        try:
            return await passos()
        finally:
            server.definir_cliente(None)
            await c.fechar()
    return asyncio.run(tudo())


def test_chave_aceita_e_orgaos_siafi():
    async def passos():
        return await _chamar("consultar_endpoint", caminho="/api-de-dados/orgaos-siafi", parametros={"pagina": 1})
    r = _rodar(passos)
    itens = r.get("itens") or r.get("dados") or []
    assert isinstance(itens, list) and itens, r
    assert "codigo" in itens[0] and "descricao" in itens[0]


def test_buscar_orgao():
    async def passos():
        return await _chamar("buscar_orgao", nome="saúde", sistema="siafi")
    r = _rodar(passos)
    assert r["quantidade"] >= 1
    assert all(o["sistema"] == "siafi" for o in r["orgaos"])


def test_dossie_fornecedor():
    async def passos():
        return await _chamar("dossie_fornecedor", cnpj=CNPJ_EXEMPLO, paginas_contratos=1)
    r = _rodar(passos)
    for secao in ("cadastro", "sancoes", "contratos", "recursos_recebidos"):
        assert secao in r
        assert "erro" not in (r[secao] or {}), (secao, r[secao])
    assert isinstance(r["alertas"], list)
