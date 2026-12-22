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


# Cobertura semanal ampliada (issue #14): recortes estáveis reaproveitados da
# amostra de validação publicada em docs/validacao-api-real.md, sem repetir a
# rodada inteira. Cada teste abaixo faz 1 requisição; somados aos 3 testes
# originais (o dossiê faz até 4), a rodada semanal fica em torno de 15
# requisições, bem abaixo do limite por minuto. Conferem formato e tipos,
# nunca valores.

def _itens(r):
    itens = r.get("itens") or r.get("dados") or []
    assert isinstance(itens, list)
    return itens


def _exigir_campos(item, campos):
    """Falha visivelmente se um campo esperado sumir ou mudar de natureza."""
    assert isinstance(item, dict), item
    for campo in campos:
        assert campo in item, f"campo esperado ausente: {campo} em {sorted(item)}"


def test_despesas_por_orgao_formato_e_valores():
    async def passos():
        return await _chamar("despesas_por_orgao", ano=2026, orgao_superior="36000", pagina=1)
    itens = _itens(_rodar(passos))
    assert itens
    _exigir_campos(itens[0], ("orgaoSuperior",))
    valores = [v for item in itens for v in item.values() if isinstance(v, (int, float))]
    assert valores, "nenhum valor numérico em reais na resposta"


def test_contratos_por_orgao_e_periodo_fechado():
    async def passos():
        return await _chamar("listar_contratos", codigo_orgao="36000",
                             data_inicial="01/01/2026", data_final="31/01/2026", pagina=1)
    itens = _itens(_rodar(passos))
    assert itens
    _exigir_campos(itens[0], ("id",))


def test_emendas_do_ano():
    async def passos():
        return await _chamar("listar_emendas", ano=2026, pagina=1)
    itens = _itens(_rodar(passos))
    assert itens
    _exigir_campos(itens[0], ("codigoEmenda", "ano"))


def test_beneficio_por_municipio_mes_fechado():
    async def passos():
        return await _chamar("beneficios_por_municipio", programa="novo-bolsa-familia",
                             mes_ano="202610", codigo_ibge="5300108")
    r = _rodar(passos)
    itens = _itens(r)
    assert itens
    _exigir_campos(itens[0], ("municipio",))


def test_transferencias_para_municipio():
    async def passos():
        return await _chamar("transferencias", mes_ano="202610", codigo_ibge="3205309", pagina=1)
    itens = _itens(_rodar(passos))
    assert itens


def test_sancoes_ceis():
    async def passos():
        return await _chamar("listar_sancoes", cadastro="ceis", pagina=1)
    itens = _itens(_rodar(passos))
    assert itens
    _exigir_campos(itens[0], ("id",))


def test_pessoa_juridica_publica():
    async def passos():
        return await _chamar("consultar_pessoa_juridica", cnpj=CNPJ_EXEMPLO)
    r = _rodar(passos)
    dados = r.get("dados") or r
    texto = str(dados).upper()
    assert "BANCO DO BRASIL" in texto


def test_convenios_uf_dia_fechado_pode_vir_vazio():
    async def passos():
        return await _chamar("listar_convenios", data_inicial="02/01/2026",
                             data_final="02/01/2026", uf="ES", pagina=1)
    itens = _itens(_rodar(passos))
    assert isinstance(itens, list)  # vazio é resposta válida neste recorte
