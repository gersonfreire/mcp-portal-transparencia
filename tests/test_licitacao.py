import csv
import io

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

LICITACAO = {
    "id": 67890,
    "numero": "00048/2023",
    "numeroProcesso": "25000123456202311",
    "objeto": "Aquisição de material hospitalar",
    "valorEstimado": "10.000,00",
    "modalidadeCompra": {"codigo": "5", "descricao": "Pregão"},
    "unidadeGestora": {"codigo": "250057", "nome": "INSTITUTO EXEMPLO"},
}
ITENS = [
    {"descricao": "Fio de sutura", "quantidade": 10, "valorTotalEstimado": "6.000,00"},
    {"descricao": "Luva", "quantidade": 20, "valorTotalEstimado": "4.000,00"},
]
PARTICIPANTES = [
    {"nomeParticipante": "EMPRESA A", "cpfCnpjParticipante": "12345678000190"},
    {"nomeParticipante": "EMPRESA B", "cpfCnpjParticipante": "98765432000110"},
]
CONTRATOS = [
    {"id": 111, "numero": "00001/2024", "valorFinalCompra": "8.000,00",
     "fornecedor": {"nome": "EMPRESA A"}},
]
EMPENHOS = [
    {"numeroDocumento": "2024NE000001", "valor": "3.000,00"},
    {"numeroDocumento": "2024NE000002", "valor": "2.000,00"},
]


def _programar(gravador, falhar=None, participantes=None, empenhos=None, mais_paginas=False):
    gravador.respostas["/api-de-dados/licitacoes/67890"] = lambda r: httpx.Response(200, json=LICITACAO)
    gravador.respostas["/api-de-dados/licitacoes/por-processo"] = (
        lambda r: httpx.Response(200, json=[LICITACAO]))

    def lista(itens, caminho):
        def responder(r):
            if falhar == caminho:
                return httpx.Response(500, text="falhou")
            if r.url.params.get("pagina", "1") != "1":
                return httpx.Response(200, json=itens if mais_paginas else [])
            return httpx.Response(200, json=itens)
        return responder

    gravador.respostas["/api-de-dados/licitacoes/itens-licitados"] = lista(ITENS, "itens")
    gravador.respostas["/api-de-dados/licitacoes/participantes"] = lista(
        PARTICIPANTES if participantes is None else participantes, "participantes")
    gravador.respostas["/api-de-dados/licitacoes/contratos-relacionados-licitacao"] = lista(
        CONTRATOS, "contratos")
    gravador.respostas["/api-de-dados/licitacoes/empenhos"] = lista(
        EMPENHOS if empenhos is None else empenhos, "empenhos")


def test_dossie_licitacao_cinco_secoes_e_totais(cliente, gravador):
    _programar(gravador)
    res = chamar("dossie_licitacao", id=67890)
    assert res["licitacao"]["dados"]["objeto"] == "Aquisição de material hospitalar"
    assert res["licitacao"]["identificadores"] == {
        "id": 67890, "codigo_ug": "250057", "numero": "482023",
        "codigo_modalidade": "5", "processo": "25000123456202311"}
    assert res["itens"]["registros"] == 2
    assert res["itens"]["quantidade_total"] == 30.0
    assert res["itens"]["totais"] == {"valorTotalEstimado": 10000.0}
    assert res["participantes"]["registros"] == 2
    assert res["contratos"]["totais"] == {"valorFinalCompra": 8000.0}
    assert res["empenhos"]["totais"] == {"valor": 5000.0}
    assert res["resumo"]["valor_estimado"] == 10000.0
    assert res["resumo"]["valor_contratado"] == 8000.0
    assert res["resumo"]["diferenca_contratado_estimado"] == -2000.0
    assert any("diferença de -2000.00" in a for a in res["alertas"])
    assert res["parcial"] is False
    assert res["fonte"]["consultas"] and not res["fonte"].get("falhas")
    # as consultas relacionadas recebem UG, número e modalidade do registro
    for caminho in ("participantes", "contratos-relacionados-licitacao", "empenhos"):
        chamada = [c for c in gravador.chamadas if c.url.path.endswith(caminho)][0]
        assert chamada.url.params["codigoUG"] == "250057"
        assert chamada.url.params["numero"] == "482023"
        assert chamada.url.params["codigoModalidade"] == "5"
    assert res["requisicoes"]["maximo"] == 17  # 3 * 5 páginas + resolução e contratos


def test_dossie_licitacao_resolve_por_processo(cliente, gravador):
    _programar(gravador)
    res = chamar("dossie_licitacao", processo="25000.123456/2023-11")
    assert res["licitacao"]["dados"]["id"] == 67890
    chamada = [c for c in gravador.chamadas if c.url.path.endswith("por-processo")][0]
    assert chamada.url.params["processo"] == "25000123456202311"
    assert "Informe o id ou o processo" in chamar("dossie_licitacao")["_erro"]


def test_dossie_licitacao_alertas_descritivos(cliente, gravador):
    _programar(gravador, participantes=PARTICIPANTES[:1], empenhos=[])
    res = chamar("dossie_licitacao", id=67890)
    assert any("Participante único" in a and "EMPRESA A" in a for a in res["alertas"])
    assert any("sem empenho localizado" in a and "111" in a for a in res["alertas"])
    assert res["empenhos"]["motivo_vazio"]
    texto = " ".join(res["alertas"]).lower()
    for palavra in ("fraude", "favorecimento", "prejuízo", "irregular"):
        assert palavra not in texto


def test_dossie_licitacao_falha_parcial_e_mais_paginas(cliente, gravador):
    _programar(gravador, falhar="participantes", mais_paginas=True)
    res = chamar("dossie_licitacao", id=67890, paginas=1)
    assert "erro" in res["participantes"]  # uma seção falha, as outras vêm
    assert res["contratos"]["registros"] == 1
    assert res["parcial"] is True
    assert any("participantes" in a for a in res["alertas"])
    assert any("pode haver mais" in a for a in res["alertas"])
    assert res["fonte"]["falhas"] >= 1
    assert res["requisicoes"]["maximo"] == 5  # 3 * 1 página + resolução e contratos


def test_dossie_licitacao_sem_identificadores(cliente, gravador):
    gravador.respostas["/api-de-dados/licitacoes/67890"] = lambda r: httpx.Response(
        200, json={"id": 67890, "objeto": "Compra sem identificadores no registro"})
    _programar(gravador)
    gravador.respostas["/api-de-dados/licitacoes/67890"] = lambda r: httpx.Response(
        200, json={"id": 67890, "objeto": "Compra sem identificadores no registro"})
    res = chamar("dossie_licitacao", id=67890)
    assert res["itens"]["registros"] == 2  # itens vão pelo id
    assert res["participantes"]["nao_consultado"] is True
    assert "codigo_ug" in res["participantes"]["motivo"]
    assert res["parcial"] is True
    # informando os identificadores, as seções relacionadas são consultadas
    res = chamar("dossie_licitacao", id=67890, codigo_ug="250057", numero="48/2023",
                 codigo_modalidade="5")
    assert res["participantes"]["registros"] == 2
    assert res["contratos"]["registros"] == 1


def test_dossie_licitacao_processo_ambiguo(cliente, gravador):
    _programar(gravador)
    outra = {**LICITACAO, "id": 99999, "numero": "00049/2023"}
    gravador.respostas["/api-de-dados/licitacoes/por-processo"] = (
        lambda r: httpx.Response(200, json=[LICITACAO, outra]))
    res = chamar("dossie_licitacao", processo="25000123456202311")
    assert len(res["licitacao"]["candidatos"]) == 2
    assert res["itens"]["nao_consultado"] is True
    assert any("nenhuma foi escolhida" in a for a in res["alertas"])
    assert res["parcial"] is True


def test_dossie_licitacao_exportacao(cliente, gravador):
    _programar(gravador, falhar="empenhos")
    res = chamar("dossie_licitacao", id=67890, formato="markdown")
    assert res["formato"] == "markdown" and res["parcial"] is True
    conteudo = res["conteudo"]
    for secao in ("Licitação", "Itens licitados", "Participantes",
                  "Contratos relacionados", "Empenhos"):
        assert secao in conteudo
    assert "consulta a empenhos falhou" in conteudo
    assert "Fonte:" in conteudo
    res = chamar("dossie_licitacao", id=67890, formato="csv")
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    registros = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {r["secao"] for r in registros}
    assert {"Licitação", "Itens licitados", "Participantes", "Contratos relacionados",
            "Empenhos"} <= secoes
    assert any(r["secao"] == "Itens licitados" and r["descricao"] == "Luva" for r in registros)
