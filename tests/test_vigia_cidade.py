"""Vigia local de novidades da cidade (issue #139), tudo offline com API simulada."""

import csv
import datetime as dt
import io
import json
import types

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import server

from .conftest import chamar

CHAVE = "chave-de-teste"
TRANSFERENCIAS = {
    "202609": [("FPM", "10.000,00"), ("Saúde", "2.000,00"), ("Novo grupo", "0,00")],
    "202610": [("FPM", "15.000,00"), ("Saúde", "2.040,00"), ("Novo grupo", "3.000,00")],
    "202611": [("FPM", "15.000,00"), ("Saúde", "2.040,00"), ("Novo grupo", "3.000,00")],
}
PROGRAMAS = {
    "novo-bolsa-familia": {"202609": (2000.0, 10), "202610": (2200.0, 11),
                           "202611": (2200.0, 11)},
    "bpc": {"202609": (1500.0, 3), "202610": (1500.0, 3), "202611": (1600.0, 3)},
    "pe-de-meia": {"202609": (300.0, 5), "202610": (300.0, 5), "202611": (300.0, 5)},
    "gas-do-povo": {"202609": (100.0, 2), "202610": (100.0, 2), "202611": (100.0, 2)},
}


def _programar(gravador, falhar_bpc_em=None, vazio_em=None):
    def transf(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        mes = r.url.params["mesAno"]
        if vazio_em == mes or mes not in TRANSFERENCIAS:
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[
            {"valor": valor, "tipoTransferencia": {"nome": grupo}}
            for grupo, valor in TRANSFERENCIAS[mes]])

    gravador.respostas["/api-de-dados/despesas/transferencias"] = transf
    for programa, por_mes in PROGRAMAS.items():
        def responder(r, programa=programa, por_mes=por_mes):
            mes = r.url.params["mesAno"]
            if falhar_bpc_em == mes and programa == "bpc":
                return httpx.Response(500, text="falhou")
            if vazio_em == mes or mes not in por_mes:
                return httpx.Response(200, json=[])
            valor, quantidade = por_mes[mes]
            return httpx.Response(200, json=[{"tipo": programa.upper(), "valor": valor,
                                               "quantidadeBeneficiados": quantidade}])

        gravador.respostas[f"/api-de-dados/{programa}-por-municipio"] = responder


def _arquivo(tmp_path):
    return str(tmp_path / "vigias.json")


def _criar(tmp_path, **kwargs):
    res = chamar("criar_vigia_cidade", municipio="Vitória, ES",
                 arquivo_vigias=_arquivo(tmp_path), **kwargs)
    assert "vigia_criada" in res, res
    return res


def test_criar_listar_remover_e_validacoes(cliente, tmp_path):
    res = _criar(tmp_path, grupos_transferencia=["FPM"],
                 programas=["Novo Bolsa Família", "BPC"], limiar_percentual=10)
    vigia = res["vigia_criada"]
    assert vigia["municipio"] == {"nome": "Vitória", "uf": "ES", "codigo_ibge": "3205309"}
    assert vigia["recorte"]["programas"] == ["novo-bolsa-familia", "bpc"]
    assert vigia["ultima_leitura"] is None
    assert "10%" in res["criterio_novidade"] and "defasagem" in res["defasagem_fonte"]
    guardado = (tmp_path / "vigias.json").read_text(encoding="utf-8")
    assert CHAVE not in guardado and "3205309" in guardado

    lista = chamar("listar_vigias_cidade", arquivo_vigias=_arquivo(tmp_path))
    assert lista["total_vigias"] == 1 and lista["vigias"][0]["id"] == vigia["id"]
    assert lista["vigias_indisponiveis"] == []

    assert "Recorte vazio" in chamar(
        "criar_vigia_cidade", municipio="3205309", grupos_transferencia=[],
        programas=[], arquivo_vigias=_arquivo(tmp_path))["_erro"]
    assert "Programa desconhecido" in chamar(
        "criar_vigia_cidade", municipio="3205309", programas=["inventado"],
        arquivo_vigias=_arquivo(tmp_path))["_erro"]
    assert "fora da faixa" in chamar(
        "criar_vigia_cidade", municipio="3205309", limiar_reais=0,
        arquivo_vigias=_arquivo(tmp_path))["_erro"]
    assert "não encontrada" in chamar(
        "remover_vigia_cidade", vigia_id="nada", arquivo_vigias=_arquivo(tmp_path))["_erro"]

    removida = chamar("remover_vigia_cidade", vigia_id=vigia["id"],
                      arquivo_vigias=_arquivo(tmp_path))
    assert removida["total_vigias"] == 0
    assert chamar("listar_vigias_cidade",
                  arquivo_vigias=_arquivo(tmp_path))["total_vigias"] == 0


def test_linha_de_base_novidade_e_sem_novidade(cliente, gravador, tmp_path):
    _programar(gravador)
    _criar(tmp_path)

    base = chamar("conferir_vigias_cidade", mes_ano="202609",
                  arquivo_vigias=_arquivo(tmp_path))
    conf = base["conferencias"][0]
    assert conf["estado"] == "linha_de_base" and "linha de base" in conf["motivo"]
    assert conf["novidades"] == [] and conf["cartao_compartilhavel"] is None
    assert conf["cruzamento_sugerido"]["identificador"]["valor"] == "3205309"
    assert set(base["roteiro_acompanhamento_mensal"]) == {
        "cidadao", "auditor_independente", "sociedade_civil_organizada"}
    assert "defasagem" in base["defasagem_fonte"]
    assert base["fonte"]["consultas"] and CHAVE not in json.dumps(base, ensure_ascii=False)

    novidade = chamar("conferir_vigias_cidade", mes_ano="202610",
                      arquivo_vigias=_arquivo(tmp_path))
    conf = novidade["conferencias"][0]
    assert conf["estado"] == "novidade" and novidade["vigias_com_novidade"] == 1
    assert conf["mes_leitura_anterior"] == 202609 and conf["mes_conferido"] == 202610
    linhas = {linha["indicador"]: linha for linha in conf["linhas"]}
    fpm = linhas["Transferências — FPM"]
    assert (fpm["valor_anterior"], fpm["valor_atual"]) == (10000.0, 15000.0)
    assert fpm["variacao_percentual"] == 50.0 and fpm["novidade"] is True
    # base zero explícita: sem percentual, mas é novidade declarada
    novo = linhas["Transferências — Novo grupo"]
    assert novo["variacao_percentual"] is None and novo["novidade"] is True
    assert "zero" in novo["observacao"]
    # estabilidade não vira novidade nem some das linhas
    assert linhas["BPC (valor)"]["novidade"] is False
    assert linhas["Novo Bolsa Família (beneficiários somados)"]["variacao_absoluta"] == 1
    cartao = conf["cartao_compartilhavel"]
    assert len(cartao) <= conf["limite_caracteres_cartao"] == 700
    assert "Vitória-ES" in cartao and "outubro/2026" in cartao and "setembro/2026" in cartao
    assert "Fonte:" in cartao and "https://gersonfreire.github.io/" in cartao
    assert "não foram somados" in cartao
    for proibida in ("irregular", "fraude", "desvio", "recomendo"):
        assert proibida not in cartao.lower()

    sem = chamar("conferir_vigias_cidade", mes_ano="202611",
                 arquivo_vigias=_arquivo(tmp_path))
    conf = sem["conferencias"][0]
    # BPC subiu R$ 100 (6,67%): abaixo do critério padrão, sem novidade relevante
    assert conf["estado"] == "sem_novidade_relevante"
    assert conf["cartao_compartilhavel"] is None and conf["novidades"] == []
    assert "novembro/2026" in conf["motivo"] and sem["parcial"] is False


def test_limiar_percentual_e_em_reais(cliente, gravador, tmp_path):
    _programar(gravador)
    _criar(tmp_path, grupos_transferencia=["FPM"], programas=[], limiar_percentual=60)
    _criar(tmp_path, grupos_transferencia=["FPM"], programas=[], limiar_reais=4000)
    chamar("conferir_vigias_cidade", mes_ano="202609", arquivo_vigias=_arquivo(tmp_path))
    res = chamar("conferir_vigias_cidade", mes_ano="202610",
                 arquivo_vigias=_arquivo(tmp_path))
    estados = [conf["estado"] for conf in res["conferencias"]]
    # FPM variou 50% / R$ 5.000: abaixo do limiar de 60%, acima do de R$ 4.000
    assert estados == ["sem_novidade_relevante", "novidade"]
    assert "60%" in res["conferencias"][0]["criterio_novidade"]
    assert "4.000,00" in res["conferencias"][1]["criterio_novidade"]
    # recorte só de transferências não consulta programa nenhum
    assert not any("por-municipio" in c.url.path for c in gravador.chamadas)


def test_parcialidade_preserva_base_da_secao_que_falhou(cliente, gravador, tmp_path):
    _programar(gravador)
    _criar(tmp_path)
    chamar("conferir_vigias_cidade", mes_ano="202609", arquivo_vigias=_arquivo(tmp_path))

    _programar(gravador, falhar_bpc_em="202610")
    res = chamar("conferir_vigias_cidade", mes_ano="202610",
                 arquivo_vigias=_arquivo(tmp_path))
    conf = res["conferencias"][0]
    assert conf["estado"] == "novidade" and conf["parcial"] is True
    assert any("BPC" in item["categoria"] for item in conf["secoes_indisponiveis"])
    assert all("BPC" not in linha["indicador"] for linha in conf["linhas"])
    assert "parcial" in conf["cartao_compartilhavel"].lower()
    assert res["parcial"] is True and res["fonte"]["falhas"] >= 1

    # no mês seguinte o BPC volta e compara com a base guardada de 202609,
    # que a falha de 202610 não apagou
    _programar(gravador)
    res = chamar("conferir_vigias_cidade", mes_ano="202611",
                 arquivo_vigias=_arquivo(tmp_path))
    bpc = {linha["indicador"]: linha
           for linha in res["conferencias"][0]["linhas"]}["BPC (valor)"]
    assert bpc["mes_anterior"] == 202609 and bpc["valor_anterior"] == 1500.0
    assert bpc["valor_atual"] == 1600.0


def test_sem_novidade_com_secao_indisponivel_nao_declara_estabilidade(
        cliente, gravador, tmp_path):
    _programar(gravador)
    _criar(tmp_path, grupos_transferencia=["FPM"], programas=["bpc"])
    chamar("conferir_vigias_cidade", mes_ano="202610", arquivo_vigias=_arquivo(tmp_path))
    _programar(gravador, falhar_bpc_em="202611")
    res = chamar("conferir_vigias_cidade", mes_ano="202611",
                 arquivo_vigias=_arquivo(tmp_path))
    conf = res["conferencias"][0]
    assert conf["estado"] == "indisponivel_parcial"
    assert conf["cartao_compartilhavel"] is None
    assert "não dá para declarar que nada mudou" in conf["motivo"]


def test_primeira_conferencia_sem_dados_nao_cria_base(cliente, gravador, tmp_path):
    _programar(gravador, vazio_em="202609")
    _criar(tmp_path)
    res = chamar("conferir_vigias_cidade", mes_ano="202609",
                 arquivo_vigias=_arquivo(tmp_path))
    conf = res["conferencias"][0]
    assert conf["estado"] == "indisponivel_parcial"
    assert "linha de base não foi criada" in conf["motivo"]
    lista = chamar("listar_vigias_cidade", arquivo_vigias=_arquivo(tmp_path))
    assert lista["vigias"][0]["ultima_leitura"] is None


def test_vigia_corrompida_nao_derruba_as_demais(cliente, gravador, tmp_path):
    _programar(gravador)
    _criar(tmp_path)
    caminho = tmp_path / "vigias.json"
    conteudo = json.loads(caminho.read_text(encoding="utf-8"))
    conteudo["vigias"].append({"id": "quebrada", "municipio": {"codigo_ibge": "123"}})
    caminho.write_text(json.dumps(conteudo, ensure_ascii=False), encoding="utf-8")

    lista = chamar("listar_vigias_cidade", arquivo_vigias=_arquivo(tmp_path))
    assert lista["total_vigias"] == 1
    assert lista["vigias_indisponiveis"][0]["vigia_id"] == "quebrada"
    assert lista["vigias_indisponiveis"][0]["estado"] == "indisponivel"

    res = chamar("conferir_vigias_cidade", mes_ano="202609",
                 arquivo_vigias=_arquivo(tmp_path))
    assert res["conferencias"][0]["estado"] == "linha_de_base"
    assert res["vigias_indisponiveis"][0]["vigia_id"] == "quebrada"
    assert res["parcial"] is True
    # o registro corrompido é preservado na gravação, não apagado em silêncio
    depois = json.loads(caminho.read_text(encoding="utf-8"))
    assert [v.get("id") for v in depois["vigias"]][1] == "quebrada"


def test_arquivo_ilegivel_vira_bloco_indisponivel_sem_sobrescrever(
        cliente, gravador, tmp_path):
    caminho = tmp_path / "vigias.json"
    caminho.write_text("{isto não é json", encoding="utf-8")
    lista = chamar("listar_vigias_cidade", arquivo_vigias=_arquivo(tmp_path))
    assert lista["total_vigias"] == 0
    assert lista["vigias_indisponiveis"][0]["estado"] == "indisponivel"
    res = chamar("conferir_vigias_cidade", arquivo_vigias=_arquivo(tmp_path))
    assert res["conferencias"] == [] and res["parcial"] is True
    assert gravador.chamadas == []  # nem consulta a API
    assert "corrompido" in chamar(
        "criar_vigia_cidade", municipio="3205309",
        arquivo_vigias=_arquivo(tmp_path))["_erro"]
    assert caminho.read_text(encoding="utf-8") == "{isto não é json"


def test_sem_mes_procura_o_mais_recente_com_dados(cliente, gravador, tmp_path,
                                                  monkeypatch):
    _programar(gravador)
    _criar(tmp_path)

    class Agora(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 15, 12, 0, tzinfo=tz)

    monkeypatch.setattr(server, "dt", types.SimpleNamespace(
        datetime=Agora, date=dt.date, timedelta=dt.timedelta))
    res = chamar("conferir_vigias_cidade", arquivo_vigias=_arquivo(tmp_path))
    conf = res["conferencias"][0]
    # novembro/2026 tem dados no recorte simulado: é o mês conferido
    assert conf["meses_tentados"] == [202611]
    assert conf["mes_conferido"] == 202611 and conf["estado"] == "linha_de_base"


def test_exportacao_markdown_e_csv_com_fonte_e_parcialidade(cliente, gravador, tmp_path):
    _programar(gravador)
    _criar(tmp_path)
    chamar("conferir_vigias_cidade", mes_ano="202609", arquivo_vigias=_arquivo(tmp_path))
    _programar(gravador, falhar_bpc_em="202610")
    res = chamar("conferir_vigias_cidade", mes_ano="202610",
                 arquivo_vigias=_arquivo(tmp_path), formato="markdown")
    conteudo = res["conteudo"]
    assert conteudo.startswith("# Portal da Transparência — vigia local")
    assert "## Novidades desde a última conferência" in conteudo
    assert "## Cartão compartilhável" in conteudo
    assert "## Roteiro de acompanhamento mensal" in conteudo
    assert "## Fonte" in conteudo and "/api-de-dados/despesas/transferencias" in conteudo
    assert res["parcial"] is True and "BPC" in conteudo
    assert CHAVE not in conteudo

    _programar(gravador)
    chamar("conferir_vigias_cidade", mes_ano="202610", arquivo_vigias=_arquivo(tmp_path))
    res = chamar("conferir_vigias_cidade", mes_ano="202611",
                 arquivo_vigias=_arquivo(tmp_path), formato="csv")
    linhas = [linha for linha in res["conteudo"].splitlines()
              if not linha.startswith("#")]
    leitor = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {linha["secao"] for linha in leitor}
    assert "Conferências" in secoes and "Linhas comparadas" in secoes
    assert CHAVE not in res["conteudo"]


def test_modo_http_nao_aceita_caminho_por_parametro(cliente, tmp_path, monkeypatch):
    monkeypatch.setattr(server, "_modo_http", True)
    res = chamar("criar_vigia_cidade", municipio="3205309",
                 arquivo_vigias=_arquivo(tmp_path))
    assert "modo HTTP" in res["_erro"]
    assert not (tmp_path / "vigias.json").exists()
    # sem parâmetro, vale a configuração de quem opera (variável de ambiente)
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_VIGIAS_CIDADE", _arquivo(tmp_path))
    res = chamar("criar_vigia_cidade", municipio="3205309")
    assert res["total_vigias"] == 1
