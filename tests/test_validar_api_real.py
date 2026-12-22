"""Testes do script de validação contra a API real, sempre com respostas simuladas."""

import asyncio
import importlib.util
import json
import sys
from pathlib import Path

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("validar_api_real", RAIZ / "scripts" / "validar_api_real.py")
validacao = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = validacao
_spec.loader.exec_module(validacao)


def _caso(**alteracoes):
    base = {
        "id": "teste",
        "grupo": "Teste",
        "descricao": "Caso de teste",
        "ferramenta": "consultar_endpoint",
        "argumentos": {"caminho": "/api-de-dados/orgaos-siafi", "parametros": {"pagina": 1}},
        "endpoint": "/api-de-dados/orgaos-siafi",
    }
    base.update(alteracoes)
    return validacao.Caso(**base)


def test_amostra_representativa_e_sem_dado_pessoal():
    casos = validacao.amostra()
    assert 20 <= len(casos) <= validacao.MAXIMO_CASOS_PLANEJADOS
    assert len({c.id for c in casos}) == len(casos)

    catalogo = validacao.catalogo.carregar()
    for caso in casos:
        assert caso.endpoint in catalogo
        assert caso.restrito == catalogo[caso.endpoint].restrito
        parametros = caso.parametros_publicos()
        assert not ({"cpf", "nis", "codigo"} & set(parametros))
        assert not any("cpf" in nome.lower() and nome != "cpf_cnpj" for nome in parametros)

    ferramentas = {c.ferramenta for c in casos}
    assert "consultar_endpoint" in ferramentas
    assert len(ferramentas) >= 10
    endpoints = {c.endpoint for c in casos}
    assert {
        "/api-de-dados/emendas/convenios",
        "/api-de-dados/emendas/parcerias",
        "/api-de-dados/auxilio-reconstrucao-por-municipio",
        "/api-de-dados/auxilio-brasil-disponibilizado-beneficiario-por-municipio",
        "/api-de-dados/despesas/documentos-por-favorecido",
    } <= endpoints
    assert sum(c.restrito for c in casos) == 1
    assert {c.id for c in casos if c.novo_no_catalogo} == {
        "emendas-convenios",
        "emendas-parcerias",
        "emendas-plano-trabalho",
        "auxilio-reconstrucao",
        "auxilio-brasil-disponibilizado",
    }


def test_transporte_grava_status_e_latencia_sem_cabecalhos():
    def responder(request):
        assert request.headers["chave-api-dados"] == "chave-de-teste"
        return httpx.Response(200, json=[{"codigo": "36000"}])

    tentativas = []
    transporte = validacao.TransporteGravador(httpx.MockTransport(responder), tentativas)
    pedido = httpx.Request(
        "GET",
        "https://api.portaldatransparencia.gov.br/api-de-dados/orgaos-siafi?pagina=1",
        headers={"chave-api-dados": "chave-de-teste"},
    )
    resposta = asyncio.run(transporte.handle_async_request(pedido))
    assert resposta.status_code == 200
    assert len(tentativas) == 1
    assert tentativas[0].caminho == "/api-de-dados/orgaos-siafi"
    assert tentativas[0].status == 200
    assert tentativas[0].latencia_ms >= 0
    assert "chave-de-teste" not in json.dumps(tentativas[0].como_dict())


def test_executar_amostra_classifica_e_gera_relatorio_sem_respostas():
    casos = (
        _caso(id="ok", campos_esperados=("codigo", "descricao")),
        _caso(
            id="valores",
            ferramenta="despesas_por_orgao",
            argumentos={"ano": 2026, "orgao_superior": "36000", "pagina": 1},
            endpoint="/api-de-dados/despesas/por-orgao",
            verificar_valores=True,
        ),
        _caso(id="vazio"),
        _caso(id="http"),
        _caso(id="formato", verificar_valores=True),
    )
    tentativas = []

    async def chamar(nome, argumentos):
        caminho = argumentos.get("caminho", "/api-de-dados/despesas/por-orgao")
        if nome == "despesas_por_orgao":
            tentativas.append(validacao.TentativaHttp(caminho, 200, 12.0))
            return {
                "endpoint": caminho,
                "pagina_inicial": 1,
                "paginas_lidas": 1,
                "quantidade": 1,
                "proxima_pagina": None,
                "itens": [{"orgao": "Exemplo", "empenhado": 1000.5, "pago": 500.0}],
                "totais": {"empenhado": 1000.5, "pago": 500.0},
            }
        pagina = argumentos["parametros"]["pagina"]
        if len(tentativas) == 0:
            tentativas.append(validacao.TentativaHttp(caminho, 200, 10.0))
            return {
                "endpoint": caminho,
                "pagina_inicial": pagina,
                "paginas_lidas": 1,
                "quantidade": 1,
                "proxima_pagina": 2,
                "itens": [{"codigo": "36000", "descricao": "Ministério da Saúde", "nome": "Não publicar"}],
            }
        if len(tentativas) == 2:
            tentativas.append(validacao.TentativaHttp(caminho, 200, 8.0))
            return {
                "endpoint": caminho,
                "pagina_inicial": pagina,
                "paginas_lidas": 1,
                "quantidade": 0,
                "proxima_pagina": None,
                "itens": [],
            }
        if len(tentativas) == 3:
            tentativas.append(validacao.TentativaHttp(caminho, 403, 9.0))
            raise RuntimeError("A API recusou a chave (HTTP 403): chave-secreta-de-teste")
        tentativas.append(validacao.TentativaHttp(caminho, 200, 11.0))
        return {
            "endpoint": caminho,
            "pagina_inicial": pagina,
            "paginas_lidas": 1,
            "quantidade": 1,
            "proxima_pagina": None,
            "itens": [{"valorTotal": "1.234,56"}],
        }

    dados = asyncio.run(validacao.executar_amostra(
        chamar, tentativas, pausa_segundos=0, segredo="chave-secreta-de-teste", casos=casos))

    assert [c["resultado"] for c in dados["casos"]] == [
        "sucesso", "sucesso", "sem_itens", "erro_http", "erro_formato",
    ]
    assert dados["casos_executados"] == 5
    assert dados["sucessos"] == 2
    assert dados["sem_itens_esperados"] == 1
    assert dados["erros"] == 2
    assert dados["taxa_erro_casos_percentual"] == 40.0
    assert dados["tentativas_http"] == 5
    assert dados["tentativas_http_com_erro"] == 1
    assert dados["verificacoes"]["valores_em_reais_numericos"] == 2
    assert dados["verificacoes"]["valores_em_reais_texto"] == 1

    relatorio = validacao.gerar_relatorio(dados, casos)
    assert "Taxa de erro por caso: 40,0%" in relatorio
    assert "Falhas e pontos de atenção conhecidos" in relatorio
    assert "Não publicar" not in relatorio
    assert "chave-secreta-de-teste" not in relatorio
    assert "[chave omitida]" in relatorio
    assert "chave-secreta-de-teste" not in json.dumps(dados, ensure_ascii=False)


def test_classifica_timeout_e_transporte():
    timeout = [validacao.TentativaHttp("/api-de-dados/ceis", None, 100.0, "ReadTimeout")]
    transporte = [validacao.TentativaHttp("/api-de-dados/ceis", None, 100.0, "ConnectError")]
    assert validacao.classificar_erro(RuntimeError("falhou"), timeout) == "timeout"
    assert validacao.classificar_erro(RuntimeError("falhou"), transporte) == "erro_transporte"


def test_relatorio_de_metodologia_nao_afirma_resultado():
    relatorio = validacao.gerar_relatorio(None)
    assert "Resultados aguardando a primeira rodada registrada" in relatorio
    assert "Aguardando a primeira rodada registrada." in relatorio
    assert "Taxa de erro por caso" not in relatorio
    assert "scripts/validar_api_real.py" in relatorio
    assert "Validação contra a API real" in relatorio


def test_paginas_distintas_sem_guardar_itens():
    def resultado(id_, itens):
        caso = _caso(id=id_)
        return validacao.ResultadoCaso(
            caso=caso,
            resultado="sucesso",
            latencia_ms=1.0,
            tentativas=[],
            quantidade_itens=len(itens),
            _assinaturas=validacao._assinaturas(itens),
        )

    resultados = {
        "p1": resultado("p1", [{"id": 1}, {"id": 2}]),
        "p2": resultado("p2", [{"id": 3}]),
    }
    verificacao = validacao._verificacao_paginas(resultados, "p1", "p2")
    assert verificacao == {"resultado": "paginas_distintas", "registros_comuns": 0}
    assert "_assinaturas" not in resultados["p1"].como_dict()
