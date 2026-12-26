import datetime as dt

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

ORCAMENTO = [
    {"ano": 2025,
     "orgaoSuperior": {"codigo": "26000", "descricao": "Ministério da Educação"},
     "acao": {"codigo": "20RK", "descricao": "Funcionamento das instituições federais"},
     "programa": {"codigo": "5113", "descricao": "Educação superior"},
     "valLoa": 900.0, "valAtualizado": 1000.0, "valEmpenhado": 810.0, "valExecutado": 640.0},
    {"ano": 2025,
     "orgaoSuperior": {"codigo": "26000", "descricao": "Ministério da Educação"},
     "acao": {"codigo": "20RK", "descricao": "Funcionamento das instituições federais"},
     "programa": {"codigo": "5113", "descricao": "Educação superior"},
     "valLoa": "100,00", "valAtualizado": "200,00", "valEmpenhado": 90.0, "valExecutado": 60.0},
]
DESPESAS = [{"ano": 2025, "codigoOrgaoSuperior": "26000", "orgaoSuperior": "MEC",
             "empenhado": "900,00", "liquidado": "720,00", "pago": "600,00"}]
DESPESAS_FUNCIONAL = [{"ano": 2025, "codigoFuncao": "12", "funcao": "Educação",
                       "empenhado": "9.000,00", "liquidado": "8.000,00", "pago": "7.000,00"}]


def _programar(gravador, orcamento=None, despesas=None, funcional=None,
               falhar=None, mais_paginas=False):
    dados = {
        "/api-de-dados/orcamento-despesa": ORCAMENTO if orcamento is None else orcamento,
        "/api-de-dados/despesas/por-orgao": DESPESAS if despesas is None else despesas,
        "/api-de-dados/despesas/por-funcional-programatica":
            DESPESAS_FUNCIONAL if funcional is None else funcional,
    }
    for caminho, itens in dados.items():
        def responder(r, caminho=caminho, itens=itens):
            if caminho == falhar:
                return httpx.Response(500, text="falhou")
            if r.url.params["pagina"] != "1":
                return httpx.Response(200, json=itens if mais_paginas else [])
            return httpx.Response(200, json=itens)
        gravador.respostas[caminho] = responder


def test_execucao_comparavel_percentuais_e_saldo(cliente, gravador):
    _programar(gravador)
    res = chamar("execucao_orcamentaria", ano=2025, orgao_superior="26000")
    assert res["comparavel"] is True and res["motivos_nao_comparavel"] == []
    assert res["execucao_em_andamento"] is False
    assert res["orcamento"]["totais"] == {
        "orcamento_inicial_loa": 1000.0, "orcamento_atualizado": 1200.0,
        "empenhado": 900.0, "executado": 700.0}
    assert res["despesas"]["recorte"] == "orgao"
    assert res["despesas"]["totais"] == {"empenhado": 900.0, "liquidado": 720.0, "pago": 600.0}
    # denominador é o atualizado (1200), não a LOA (1000)
    assert res["percentuais_sobre_orcamento_atualizado"] == {
        "empenhado": 75.0, "liquidado": 60.0, "pago": 50.0}
    assert res["saldo_apos_empenho"] == 300.0
    assert res["orcamento"]["maiores_acoes"][0]["codigo"] == "20RK"
    assert res["orcamento"]["maiores_acoes"][0]["orcamento_atualizado"] == 1200.0
    assert res["orcamento"]["maiores_programas"][0]["codigo"] == "5113"
    assert res["requisicoes"]["maximo"] == 10
    assert res["fonte"]["consultas"] and not res["fonte"].get("falhas")
    orc = [c for c in gravador.chamadas if c.url.path.endswith("orcamento-despesa")][0]
    assert orc.url.params["codOrgaoMax"] == "26000" and orc.url.params["ano"] == "2025"


def test_recorte_funcional_nao_comparavel(cliente, gravador):
    _programar(gravador)
    res = chamar("execucao_orcamentaria", ano=2025, orgao_superior="26000", funcao="12")
    assert res["comparavel"] is False
    assert any("não filtra órgão" in m for m in res["motivos_nao_comparavel"])
    assert all(v is None for v in res["percentuais_sobre_orcamento_atualizado"].values())
    assert res["saldo_apos_empenho"] is None
    # valores absolutos lidos continuam, com o recorte declarado
    assert res["orcamento"]["totais"]["orcamento_atualizado"] == 1200.0
    assert res["despesas"]["recorte"] == "funcional_sem_orgao"
    assert res["despesas"]["totais"]["pago"] == 7000.0
    caminhos = {c.url.path for c in gravador.chamadas}
    assert "/api-de-dados/despesas/por-funcional-programatica" in caminhos
    orc = [c for c in gravador.chamadas if c.url.path.endswith("orcamento-despesa")][0]
    assert orc.url.params["codFuncao"] == "12"


def test_base_zero_sem_percentual(cliente, gravador):
    orcamento = [dict(ORCAMENTO[0], valLoa=0.0, valAtualizado=0.0)]
    _programar(gravador, orcamento=orcamento)
    res = chamar("execucao_orcamentaria", ano=2025, orgao="26101")
    assert res["comparavel"] is False
    assert any("zero ou negativo" in m for m in res["motivos_nao_comparavel"])
    assert all(v is None for v in res["percentuais_sobre_orcamento_atualizado"].values())
    assert res["saldo_apos_empenho"] is None
    assert res["despesas"]["totais"]["pago"] == 600.0  # absolutos mantidos


def test_falha_parcial_e_mais_paginas(cliente, gravador):
    _programar(gravador, falhar="/api-de-dados/despesas/por-orgao")
    res = chamar("execucao_orcamentaria", ano=2025, orgao_superior="26000")
    assert "erro" in res["despesas"]
    assert res["orcamento"]["totais"]["orcamento_atualizado"] == 1200.0
    assert res["comparavel"] is False
    assert all(v is None for v in res["percentuais_sobre_orcamento_atualizado"].values())
    assert res["fonte"]["falhas"] >= 1

    _programar(gravador, mais_paginas=True)
    res = chamar("execucao_orcamentaria", ano=2025, orgao_superior="26000", paginas=1)
    assert res["comparavel"] is False and res["parcial"] is True
    assert any("mais páginas" in m for m in res["motivos_nao_comparavel"])
    assert all(v is None for v in res["percentuais_sobre_orcamento_atualizado"].values())


def test_ano_corrente_em_andamento_e_erro_sem_orgao(cliente, gravador):
    _programar(gravador)
    ano_atual = dt.date.today().year
    res = chamar("execucao_orcamentaria", ano=ano_atual, orgao_superior="26000")
    assert res["execucao_em_andamento"] is True
    assert any("execução em andamento" in a for a in res["alertas"])
    assert res["comparavel"] is True  # percentual existe, marcado como parcial do ano
    assert res["percentuais_sobre_orcamento_atualizado"]["pago"] == 50.0
    assert "buscar_orgao" in chamar("execucao_orcamentaria", ano=2025)["_erro"]


def test_exportacao_markdown_e_csv(cliente, gravador):
    _programar(gravador)
    md = chamar("execucao_orcamentaria", ano=2025, orgao_superior="26000", formato="markdown")
    conteudo = md["conteudo"]
    assert "execução orçamentária" in conteudo
    assert "## Resumo" in conteudo and "percentual_pago" in conteudo
    assert "## Orçamento da despesa" in conteudo and "orcamento_atualizado" in conteudo
    assert "## Maiores ações do orçamento lido" in conteudo and "20RK" in conteudo
    assert md["fonte"]["consultas"]

    csv_res = chamar("execucao_orcamentaria", ano=2025, orgao_superior="26000", formato="csv")
    assert "secao" in csv_res["conteudo"]
    assert "Resumo" in csv_res["conteudo"] and "saldo_apos_empenho" in csv_res["conteudo"]

    # não comparável exporta parcial, com o motivo dentro do conteúdo
    md2 = chamar("execucao_orcamentaria", ano=2025, orgao_superior="26000",
                 funcao="12", formato="markdown")
    assert md2["parcial"] is True
    assert "não filtra órgão" in md2["conteudo"]
