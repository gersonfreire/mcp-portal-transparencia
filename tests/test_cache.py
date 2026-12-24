import pytest

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import cache as modulo_cache
from portal_transparencia_mcp.cache import CacheRespostas
from portal_transparencia_mcp.cliente import (
    ErroPortal, PortalCliente, chave_da_sessao, montar_fonte, trilha_da_consulta,
)
from portal_transparencia_mcp.config import Config
from portal_transparencia_mcp.exportacao import para_csv, para_markdown
from portal_transparencia_mcp.ratelimit import LimitadorRequisicoes

from .conftest import Gravador, rodar


async def _sem_espera(_segundos):
    return None


class Relogio:
    def __init__(self):
        self.agora = 1000.0

    def __call__(self):
        return self.agora


def montar(gravador, relogio=None, **config):
    cfg = Config(chave="chave-de-teste", **config)
    return PortalCliente(
        cfg, transporte=httpx.MockTransport(gravador),
        limitador=LimitadorRequisicoes(fator=1.0, dormir=_sem_espera), dormir=_sem_espera,
        cache=CacheRespostas(relogio=relogio or Relogio()),
    )


def test_duas_chamadas_iguais_uma_requisicao():
    gravador = Gravador()
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    c = montar(gravador)
    assert rodar(c.get("/api-de-dados/contratos", {"codigoOrgao": "26000"})) == [{"id": 1}]
    # Página omitida e pagina=1, e ordem de parâmetros, caem na mesma entrada.
    assert rodar(c.get("/api-de-dados/contratos", {"pagina": 1, "codigoOrgao": "26000"})) == [{"id": 1}]
    assert len(gravador.chamadas) == 1
    # Parâmetro ou página diferente é outra entrada.
    rodar(c.get("/api-de-dados/contratos", {"codigoOrgao": "26000", "pagina": 2}))
    rodar(c.get("/api-de-dados/contratos", {"codigoOrgao": "20000"}))
    assert len(gravador.chamadas) == 3


def test_chaves_diferentes_nao_compartilham():
    gravador = Gravador()
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    c = montar(gravador)
    rodar(c.get("/api-de-dados/contratos", {}))
    marca = chave_da_sessao.set("outra-chave")
    try:
        rodar(c.get("/api-de-dados/contratos", {}))
        rodar(c.get("/api-de-dados/contratos", {}))  # acerto no balde da outra chave
    finally:
        chave_da_sessao.reset(marca)
    assert len(gravador.chamadas) == 2
    rodar(c.get("/api-de-dados/contratos", {}))  # balde do servidor continua lá
    assert len(gravador.chamadas) == 2


def test_erro_nao_e_guardado_e_vazio_e():
    gravador = Gravador()
    estado = {"n": 0}

    def resp(r):
        estado["n"] += 1
        if estado["n"] <= 3:  # 500 nas três tentativas da primeira chamada
            return httpx.Response(500, json={"Erro na API": "fora do ar"})
        return httpx.Response(200, json=[])

    gravador.respostas["/api-de-dados/contratos"] = resp
    c = montar(gravador)
    with pytest.raises(ErroPortal):
        rodar(c.get("/api-de-dados/contratos", {}))
    assert rodar(c.get("/api-de-dados/contratos", {})) == []
    assert rodar(c.get("/api-de-dados/contratos", {})) == []  # vazio bem-sucedido fica guardado
    assert estado["n"] == 4


def test_ttl_por_classe_e_expiracao():
    relogio = Relogio()
    gravador = Gravador()
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    gravador.respostas["/api-de-dados/ceis"] = lambda r: httpx.Response(200, json=[])
    gravador.respostas["/api-de-dados/orgaos-siafi"] = lambda r: httpx.Response(200, json=[{"codigo": "1"}])
    c = montar(gravador, relogio)
    rodar(c.get("/api-de-dados/contratos", {}))
    rodar(c.get("/api-de-dados/ceis", {"codigoSancionado": "12345678000190"}))
    rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    relogio.agora += 121  # sanções vencem em 2 minutos; contratos e órgãos, não
    rodar(c.get("/api-de-dados/ceis", {"codigoSancionado": "12345678000190"}))
    rodar(c.get("/api-de-dados/contratos", {}))
    assert len(gravador.chamadas) == 4
    relogio.agora += 3600  # contratos vencem; órgãos valem por um dia
    rodar(c.get("/api-de-dados/contratos", {}))
    rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    assert len(gravador.chamadas) == 5


def test_desligado_e_ttl_configurado():
    relogio = Relogio()
    gravador = Gravador()
    gravador.respostas["/api-de-dados/orgaos-siafi"] = lambda r: httpx.Response(200, json=[{"codigo": "1"}])
    c = montar(gravador, relogio, cache_segundos=0)
    rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    assert len(gravador.chamadas) == 2
    c = montar(gravador, relogio, cache_segundos=60)
    rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    relogio.agora += 61  # o teto configurado vale até para órgãos
    rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    assert len(gravador.chamadas) == 4


def test_variavel_de_ambiente(monkeypatch):
    monkeypatch.delenv("PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS", raising=False)
    assert Config.do_ambiente().cache_segundos is None
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS", "0")
    assert Config.do_ambiente().cache_segundos == 0
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS", "120")
    assert Config.do_ambiente().cache_segundos == 120
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS", "-5")
    assert Config.do_ambiente().cache_segundos == 0
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS", "abc")
    assert Config.do_ambiente().cache_segundos is None


def test_lru_e_tetos():
    relogio = Relogio()
    cache = CacheRespostas(relogio=relogio, max_entradas=2, max_bytes=10_000)
    cache.guardar("a", "m", [1], "t", 600)
    cache.guardar("b", "m", [2], "t", 600)
    assert cache.buscar("a") is not None  # acerto renova a posição
    cache.guardar("c", "m", [3], "t", 600)
    assert cache.buscar("b") is None
    assert cache.buscar("a") is not None and cache.buscar("c") is not None
    # Entrada acima de 1 MiB não é guardada.
    cache.guardar("grande", "m", [{"x": "y" * (modulo_cache.MAX_BYTES_ENTRADA + 1)}], "t", 600)
    assert cache.buscar("grande") is None


def test_isolamento_contra_mutacao():
    gravador = Gravador()
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    c = montar(gravador)
    dados = rodar(c.get("/api-de-dados/contratos", {}))
    dados[0]["id"] = 999
    dados.append({"id": 2})
    assert rodar(c.get("/api-de-dados/contratos", {})) == [{"id": 1}]


def test_fonte_marca_cache_com_horario_original():
    relogio = Relogio()
    gravador = Gravador()
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    c = montar(gravador, relogio)
    trilha: list = []
    marca = trilha_da_consulta.set(trilha)
    try:
        rodar(c.get("/api-de-dados/contratos", {}))
        relogio.agora += 187
        rodar(c.get("/api-de-dados/contratos", {}))
    finally:
        trilha_da_consulta.reset(marca)
    assert "cache" not in trilha[0]
    assert trilha[1]["cache"] is True
    assert trilha[1]["idade_segundos"] == 187
    assert trilha[1]["consultado_em"] == trilha[0]["consultado_em"]


def test_fonte_paginas_mistas_agrupa():
    relogio = Relogio()
    gravador = Gravador()
    gravador.respostas["/api-de-dados/contratos"] = (
        lambda r: httpx.Response(200, json=[{"p": int(r.url.params["pagina"])}]))
    c = montar(gravador, relogio)
    rodar(c.get("/api-de-dados/contratos", {"pagina": 1}))
    trilha: list = []
    marca = trilha_da_consulta.set(trilha)
    try:
        rodar(c.get_paginas("/api-de-dados/contratos", {}, paginas=2))
    finally:
        trilha_da_consulta.reset(marca)
    fonte = montar_fonte(trilha)
    consulta = fonte["consultas"][0]
    assert consulta["cache"] is True
    assert consulta["paginas_em_cache"] == 1
    assert consulta["paginas_lidas"] == 2


def test_limpar_baldes_e_sem_cache_na_conferencia():
    gravador = Gravador()
    gravador.respostas["/api-de-dados/orgaos-siafi"] = lambda r: httpx.Response(200, json=[{"codigo": "1"}])
    c = montar(gravador)
    rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    rodar(c.get("/api-de-dados/orgaos-siafi", {}, usar_cache=False))  # conferência sempre vai à API
    assert len(gravador.chamadas) == 2
    assert c.limpar_cache_da_chave("chave-de-teste") == 1
    rodar(c.get("/api-de-dados/orgaos-siafi", {}))
    assert len(gravador.chamadas) == 3


def test_chave_de_cache_nao_revela_chave_nem_documento():
    gravador = Gravador()
    gravador.respostas["/api-de-dados/ceis"] = lambda r: httpx.Response(200, json=[])
    c = montar(gravador)
    rodar(c.get("/api-de-dados/ceis", {"codigoSancionado": "12345678901"}))
    internas = list(c.cache._entradas) + [e.marca for e in c.cache._entradas.values()]
    assert internas
    for texto in internas:
        assert "chave-de-teste" not in texto
        assert "12345678901" not in texto


def test_exportacao_marca_cache():
    fonte = {"api": "API", "consultas": [{
        "consulta": "/api-de-dados/contratos", "parametros": {"pagina": 1},
        "consultado_em": "2026-12-24T09:12:03-03:00", "resultado": "ok", "cache": True,
    }]}
    assert "resposta do cache" in para_markdown("Contratos", None, [{"id": 1}], fonte=fonte)
    assert "resposta do cache" in para_csv([{"id": 1}], fonte=fonte)
