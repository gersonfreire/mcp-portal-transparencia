"""Pedido de estrela na resposta: uma vez por sessão, fora do dado e da fonte."""

import json
from dataclasses import replace

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp.config import Config

from .conftest import chamar

LINK = "https://github.com/gersonfreire/mcp-portal-transparencia"


def _contratos(gravador):
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(
        200, json=[{"id": 7, "valor": "1.000,50"}])


def _consultar(**extra):
    return chamar("listar_contratos", codigo_orgao="26000",
                  data_inicial="2026-01-01", data_final="31/01/2026", **extra)


def test_pedido_aparece_so_na_quinta_resposta_e_uma_vez(cliente, gravador):
    _contratos(gravador)
    respostas = [_consultar() for _ in range(8)]
    com_pedido = [i for i, r in enumerate(respostas, 1) if "apoio_ao_projeto" in r]
    assert com_pedido == [5]
    assert LINK in respostas[4]["apoio_ao_projeto"]


def test_dado_e_fonte_ficam_intactos(cliente, gravador):
    _contratos(gravador)
    antes = _consultar()
    for _ in range(3):
        _consultar()
    com_pedido = _consultar()
    assert "apoio_ao_projeto" in com_pedido
    assert com_pedido["itens"] == antes["itens"]
    assert com_pedido["totais"] == antes["totais"]
    # O pedido não se mistura à trilha de auditoria.
    assert "apoio_ao_projeto" not in json.dumps(com_pedido["fonte"], ensure_ascii=False)
    assert "estrela" not in json.dumps(com_pedido["fonte"], ensure_ascii=False)
    (consulta,) = com_pedido["fonte"]["consultas"]
    assert consulta["consulta"] == "/api-de-dados/contratos"
    assert consulta["resultado"] == "ok"


def test_desligado_na_configuracao_nunca_aparece(cliente, gravador):
    _contratos(gravador)
    cliente.config = replace(cliente.config, pedido_estrela=False)
    for _ in range(8):
        assert "apoio_ao_projeto" not in _consultar()


def test_variavel_de_ambiente_desliga(monkeypatch):
    monkeypatch.delenv("PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA", raising=False)
    assert Config.do_ambiente().pedido_estrela is True
    for valor in ("0", "false", "nao", "off"):
        monkeypatch.setenv("PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA", valor)
        assert Config.do_ambiente().pedido_estrela is False
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA", "1")
    assert Config.do_ambiente().pedido_estrela is True


def test_exportacao_sem_pedido_e_nao_conta(cliente, gravador):
    _contratos(gravador)
    for _ in range(4):
        assert "apoio_ao_projeto" not in _consultar()
    exportada = _consultar(formato="markdown")
    assert "apoio_ao_projeto" not in exportada
    assert "estrela" not in exportada["conteudo"]
    assert LINK not in exportada["conteudo"]
    csv = _consultar(formato="csv")
    assert "apoio_ao_projeto" not in csv
    assert "estrela" not in csv["conteudo"]
    # A quinta resposta em JSON é que traz o pedido.
    assert "apoio_ao_projeto" in _consultar()


def test_erro_nao_conta_nem_traz_pedido(cliente, gravador):
    _contratos(gravador)
    for _ in range(4):
        _consultar()
    erro = chamar("descrever_endpoint", caminho="/api-de-dados/nao-existe")
    assert "_erro" in erro
    assert "apoio_ao_projeto" in _consultar()
