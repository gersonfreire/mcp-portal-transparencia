"""Ferramenta e roteiro para obter e configurar a chave da API (issue #126)."""

import json

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import server
from portal_transparencia_mcp.cliente import PortalCliente
from portal_transparencia_mcp.config import URL_CADASTRO_CHAVE, Config

from .conftest import chamar, rodar

LINK = "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email"


def test_link_de_cadastro_e_o_correto():
    assert URL_CADASTRO_CHAVE == LINK


def test_como_obter_chave_sem_chave_nem_consulta(gravador):
    # Mesmo sem chave configurada, a orientação responde e não consulta a API.
    server.definir_cliente(
        PortalCliente(Config(chave=None), transporte=httpx.MockTransport(gravador)))
    try:
        res = chamar("como_obter_chave")
    finally:
        server.definir_cliente(None)
    assert gravador.chamadas == []
    texto = json.dumps(res, ensure_ascii=False)
    assert res["onde_obter"]["link"] == LINK
    assert "prata ou ouro" in texto
    assert "chega por e-mail" in texto
    assert "gratuita" in texto and "pessoal e intransferível" in texto
    # As duas formas de configuração.
    local = res["como_configurar"]["uso_local_stdio"]
    assert local["variavel_de_ambiente"] == "PORTAL_TRANSPARENCIA_API_KEY"
    http = res["como_configurar"]["uso_http_chave_por_usuario"]
    assert http["ferramentas"] == ["configurar_chave", "esquecer_chave"]
    assert "MCP_CHAVE_POR_USUARIO=1" in texto
    # O que funciona sem chave e o que exige chave.
    funciona = " ".join(res["sem_chave"]["funciona"])
    for nome in ("como_obter_chave", "buscar_municipio", "cobertura_e_metodologia",
                 "listar_endpoints", "descrever_endpoint"):
        assert nome in funciona
    assert "consultas de dados" in res["sem_chave"]["exige_chave"]
    # Cuidados, sem nenhuma chave real de exemplo.
    cuidados = " ".join(res["cuidados"])
    assert "como senha" in cuidados
    assert "repositórios, issues ou páginas públicas" in cuidados
    assert "Não cole a chave na conversa" in cuidados


def test_erro_sem_chave_aponta_para_o_caminho(gravador):
    server.definir_cliente(
        PortalCliente(Config(chave=None), transporte=httpx.MockTransport(gravador)))
    try:
        res = chamar("listar_orgaos", descricao="saude")
    finally:
        server.definir_cliente(None)
    erro = res["_erro"]
    assert LINK in erro
    assert "prata ou ouro" in erro
    assert "PORTAL_TRANSPARENCIA_API_KEY" in erro
    assert "configurar_chave" in erro and "esquecer_chave" in erro
    assert "como_obter_chave" in erro


def test_roteiro_obter_chave_api():
    prompts = {p.name: p for p in rodar(server.mcp.list_prompts())}
    assert "obter_chave_api" in prompts
    assert prompts["obter_chave_api"].title == "Obter a chave da API"
    assert not [a for a in prompts["obter_chave_api"].arguments if a.required]
    res = rodar(server.mcp.get_prompt("obter_chave_api", {}))
    texto = res.messages[0].content.text
    assert "como_obter_chave" in texto
    assert LINK in texto
    assert "prata ou ouro" in texto
    assert "PORTAL_TRANSPARENCIA_API_KEY" in texto
    assert "configurar_chave" in texto and "esquecer_chave" in texto
    assert "Nunca peça" in texto
