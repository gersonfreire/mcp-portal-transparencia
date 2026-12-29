import csv
import io

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

EMENDA = {"codigoEmenda": "E1", "numeroEmenda": "123", "ano": 2026,
          "nomeAutor": "PARLAMENTAR EXEMPLO", "tipoEmenda": "Individual",
          "localidadeDoGasto": "Vitória - ES", "valorEmpenhado": "900.000,00",
          "valorLiquidado": "600.000,00", "valorPago": "500.000,00"}
CONVENIO = {"id": 12345, "numero": "123456", "objeto": "Construção de unidade de saúde",
            "convenente": {"nome": "PREFEITURA EXEMPLO", "cnpj": "12.345.678/0001-90"},
            "municipio": {"nome": "Vitória", "uf": "ES", "codigoIBGE": "3205309"},
            "dataInicioVigencia": "2026-01-10", "valorTotal": "1.000.000,00"}
DOCUMENTOS = [
    {"codigoDocumento": "2026NE000001", "fase": 1, "data": "2026-02-01",
     "valor": "900.000,00", "nomeFavorecido": "PREFEITURA EXEMPLO"},
    {"codigoDocumento": "2026NS000002", "fase": 2, "data": "2026-03-01",
     "valor": "600.000,00", "nomeFavorecido": "PREFEITURA EXEMPLO"},
    {"codigoDocumento": "2026OB000003", "fase": 3, "data": "2026-04-01",
     "valor": "500.000,00", "nomeFavorecido": "PREFEITURA EXEMPLO"},
]
BENEFICIARIO = [{"codigoFavorecido": "12345678000190",
                 "nomeFavorecido": "PREFEITURA EXEMPLO", "valor": "500.000,00"}]


def _programar_trilha(gravador, emendas=None, convenios=None, documentos=None,
                      beneficiarios=None, falhar=None, mais_documentos=False):
    def lista(itens, caminho):
        def resposta(r):
            if falhar == caminho:
                return httpx.Response(500, text="falhou")
            if caminho == "documentos" and mais_documentos:
                return httpx.Response(200, json=itens)
            if r.url.params.get("pagina", "1") == "1":
                return httpx.Response(200, json=itens)
            return httpx.Response(200, json=[])
        return resposta

    gravador.respostas["/api-de-dados/emendas"] = lista(
        [EMENDA] if emendas is None else emendas, "emendas")
    gravador.respostas["/api-de-dados/emendas/convenios"] = lista(
        [CONVENIO] if convenios is None else convenios, "convenios")
    gravador.respostas["/api-de-dados/emendas/documentos/E1"] = lista(
        DOCUMENTOS if documentos is None else documentos, "documentos")
    gravador.respostas["/api-de-dados/convenios/numero"] = lista(
        [CONVENIO] if convenios is None else convenios, "convenios")
    gravador.respostas["/api-de-dados/convenios/numero/emendas"] = lista(
        [EMENDA] if emendas is None else emendas, "emendas")
    gravador.respostas["/api-de-dados/despesas/documentos-relacionados"] = \
        lambda r: httpx.Response(200, json=[{"codigoDocumento": "REL1"}])
    gravador.respostas["/api-de-dados/despesas/favorecidos-finais-por-documento"] = \
        lista(BENEFICIARIO if beneficiarios is None else beneficiarios, "beneficiarios")


def test_trilha_cadeia_completa(cliente, gravador):
    _programar_trilha(gravador)
    res = chamar("trilha_do_recurso", codigo_emenda="E1")
    assert res["resumo"]["codigo_emenda"] == "E1"
    valores = res["resumo"]["valores_por_etapa"]
    assert valores["valor_indicado"] is None  # nunca substituído pelo empenhado
    assert valores["empenho"]["valor"] == 900000.0
    assert valores["liquidacao"]["valor"] == 600000.0
    assert valores["pagamento"]["valor"] == 500000.0
    assert valores["sem_fase_declarada"]["documentos"] == 0
    etapas = [e["etapa"] for e in res["trilha"]]
    # evento sem data (a emenda) vai ao fim da linha do tempo, declarado
    assert "emenda" in etapas and etapas[0] == "convenio"
    assert etapas.index("empenho") < etapas.index("liquidacao") < etapas.index("pagamento")
    assert "beneficiario_final" in etapas
    for etapa in res["etapas"].values():
        assert "registros" in etapa and "paginas_lidas" in etapa
        assert "pode_haver_mais" in etapa
    assert res["parcial"] is False
    assert res["lacunas"] == []
    tipos = {c["identificador"]["tipo"]: c["identificador"]["valor"]
             for c in res["cruzamentos_sugeridos"]}
    assert tipos == {"codigo_ibge_municipio": "3205309", "cnpj": "12345678000190"}
    consultas = {c["consulta"] for c in res["fonte"]["consultas"]}
    assert "/api-de-dados/emendas/documentos/{codigo}" in consultas
    assert "/api-de-dados/despesas/favorecidos-finais-por-documento" in consultas
    texto = " ".join(res["alertas"] + res["lacunas"]).lower()
    for palavra in ("fraude", "favorecimento", "irregular", "desvio"):
        assert palavra not in texto


def test_trilha_por_convenio_resolve_emenda(cliente, gravador):
    _programar_trilha(gravador)
    res = chamar("trilha_do_recurso", numero_convenio="123456")
    assert res["resumo"]["codigo_emenda"] == "E1"
    assert res["resumo"]["valores_por_etapa"]["pagamento"]["valor"] == 500000.0


def test_trilha_ambiguidade_sem_escolha(cliente, gravador):
    outra = {**EMENDA, "codigoEmenda": "E2"}
    _programar_trilha(gravador, emendas=[EMENDA, outra])
    res = chamar("trilha_do_recurso", numero_convenio="123456")
    assert res["resumo"]["codigo_emenda"] is None
    assert any("nenhuma foi escolhida" in a for a in res["alertas"])
    assert res["etapas"]["documentos"]["nao_consultado"] is True
    assert res["parcial"] is True
    assert res["lacunas"]


def test_trilha_lacunas_declaradas(cliente, gravador):
    # sem convênio vinculado, sem pagamento e sem beneficiário final
    _programar_trilha(gravador, convenios=[], documentos=DOCUMENTOS[:2],
                      beneficiarios=[])
    res = chamar("trilha_do_recurso", codigo_emenda="E1")
    texto = " ".join(res["lacunas"])
    assert "Nenhum convênio ou contrato vinculado" in texto
    assert "não prova" in texto
    assert "Nenhum documento de pagamento" in texto
    assert "Nenhum beneficiário final" in texto
    assert res["resumo"]["valores_por_etapa"]["pagamento"]["valor"] is None
    assert "cruzamento_sugerido" not in res


def test_trilha_falha_parcial_e_documento_sem_fase(cliente, gravador):
    sem_fase = [{"codigoDocumento": "DOC9", "data": "2026-02-01", "valor": "10,00"}]
    _programar_trilha(gravador, documentos=sem_fase, falhar="convenios")
    res = chamar("trilha_do_recurso", codigo_emenda="E1")
    assert "erro" in res["etapas"]["instrumento"]  # uma etapa falha, as outras vêm
    assert res["resumo"]["valores_por_etapa"]["sem_fase_declarada"]["valor"] == 10.0
    assert any("sem fase declarada" in a for a in res["alertas"])
    assert res["parcial"] is True
    assert res["fonte"]["falhas"] >= 1

    _programar_trilha(gravador, mais_documentos=True)
    res = chamar("trilha_do_recurso", codigo_emenda="E1", paginas=1)
    assert res["etapas"]["documentos"]["pode_haver_mais"] is True
    assert res["parcial"] is True


def test_trilha_entrada_unica_e_contrato(cliente, gravador):
    assert "uma única entrada" in chamar("trilha_do_recurso")["_erro"]
    assert "uma única entrada" in chamar(
        "trilha_do_recurso", codigo_emenda="E1", id_contrato=7)["_erro"]
    contrato = {"id": 7, "numero": "10/2026", "objeto": "Serviço exemplo",
                "dataAssinatura": "2026-01-05", "valorFinalCompra": "40.000,00"}
    gravador.respostas["/api-de-dados/contratos/id"] = \
        lambda r: httpx.Response(200, json=contrato)
    gravador.respostas["/api-de-dados/contratos/documentos-relacionados"] = \
        lambda r: httpx.Response(200, json=DOCUMENTOS)
    gravador.respostas["/api-de-dados/despesas/documentos-relacionados"] = \
        lambda r: httpx.Response(200, json=[])
    gravador.respostas["/api-de-dados/despesas/favorecidos-finais-por-documento"] = \
        lambda r: httpx.Response(200, json=BENEFICIARIO
                                 if r.url.params.get("pagina", "1") == "1" else [])
    res = chamar("trilha_do_recurso", id_contrato=7)
    assert res["etapas"]["emenda"]["nao_consultado"] is True
    assert any("não prova" in lac for lac in res["lacunas"])
    assert res["resumo"]["valores_por_etapa"]["pagamento"]["valor"] == 500000.0
    assert "contrato" in [e["etapa"] for e in res["trilha"]]


def test_trilha_exportacao(cliente, gravador):
    _programar_trilha(gravador, convenios=[])
    res = chamar("trilha_do_recurso", codigo_emenda="E1", formato="markdown")
    assert res["formato"] == "markdown"
    for secao in ("Lacunas declaradas", "Linha do tempo", "Valores por etapa",
                  "Beneficiários finais"):
        assert secao in res["conteudo"]
    assert "Fonte:" in res["conteudo"]
    res = chamar("trilha_do_recurso", codigo_emenda="E1", formato="csv")
    linhas = [linha for linha in res["conteudo"].splitlines()
              if not linha.startswith("#")]
    registros = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {r["secao"] for r in registros}
    assert {"Linha do tempo", "Valores por etapa (documentos lidos)"} <= secoes


CONTRATOS = [
    {"id": 1, "numero": "1/2026", "numeroProcesso": "P1",
     "modalidadeCompra": {"descricao": "Dispensa de Licitação"},
     "objeto": "Aquisição de material de escritório papel",
     "fornecedor": {"nome": "EMPRESA EXEMPLO", "cpfCnpj": "12.345.678/0001-90"},
     "unidadeGestora": {"orgaoMaximo": {"nome": "ÓRGÃO EXEMPLO"}},
     "dataAssinatura": "2026-01-10", "valorFinalCompra": "60.000,00"},
    {"id": 2, "numero": "2/2026", "numeroProcesso": "P2",
     "modalidadeCompra": {"descricao": "Dispensa de Licitação"},
     "objeto": "Material de escritório papel aquisição",
     "fornecedor": {"nome": "EMPRESA EXEMPLO", "cpfCnpj": "12345678000190"},
     "unidadeGestora": {"orgaoMaximo": {"nome": "ÓRGÃO EXEMPLO"}},
     "dataAssinatura": "2026-02-09", "valorFinalCompra": "20.000,00"},
    {"id": 3, "numero": "3/2026", "numeroProcesso": "P3",
     "modalidadeCompra": {"descricao": "Inexigibilidade de Licitação"},
     "objeto": "Assinatura de periódico especializado",
     "fornecedor": {"nome": "EDITORA EXEMPLO", "cpfCnpj": "98.765.432/0001-10"},
     "dataAssinatura": "2026-03-01", "valorFinalCompra": "90.000,00"},
    {"id": 4, "numero": "4/2026", "modalidadeCompra": {"descricao": "Pregão"},
     "objeto": "Compra comum", "dataAssinatura": "2026-03-02",
     "valorFinalCompra": "10.000,00"},
    {"id": 5, "numero": "5/2026", "objeto": "Sem modalidade declarada",
     "dataAssinatura": "2026-03-03", "valorFinalCompra": "5.000,00"},
]


def _programar_contratos(gravador, contratos=None, mais=False):
    def resposta(r):
        if mais or r.url.params.get("pagina", "1") == "1":
            return httpx.Response(200, json=CONTRATOS if contratos is None else contratos)
        return httpx.Response(200, json=[])
    gravador.respostas["/api-de-dados/contratos"] = resposta


def test_dispensas_concentracao_distribuicao_e_objetos(cliente, gravador):
    _programar_contratos(gravador)
    res = chamar("dispensas_repetidas", codigo_orgao="26000",
                 data_inicial="01/01/2026", data_final="31/12/2026")
    assert res["resumo"]["contratos_lidos"] == 5
    assert res["resumo"]["sem_licitacao_reconhecidos"] == 3
    assert res["resumo"]["outras_modalidades"] == 1
    assert res["resumo"]["sem_modalidade_declarada"] == 1
    assert res["parcial"] is True  # sem modalidade fora da classificação
    dist = res["distribuicao_limite"]
    assert dist["faixa_proxima_ate_o_limite"] == 1  # 60 mil de 65.492,11
    assert dist["acima_do_limite"] == 1  # inexigibilidade de 90 mil
    assert dist["ate_50_por_cento"] == 1
    assert "Decreto 12.807/2025" in dist["referencia"]
    assert len(res["grupos"]) == 1
    grupo = res["grupos"][0]
    assert grupo["fornecedor"] == "EMPRESA EXEMPLO"
    assert grupo["contratacoes"] == 2
    assert grupo["valor_total"] == 80000.0
    assert grupo["intervalo_medio_dias"] == 30.0
    assert grupo["proximas_do_limite"] == 1
    assert grupo["objetos_semelhantes"] and grupo["objetos_semelhantes"][0]["contratos"] == 2
    assert [c["processo"] for c in grupo["casos"]] == ["P1", "P2"]  # trilha documental
    assert res["explicacoes_legitimas_possiveis"]
    texto = " ".join(res["alertas"]).lower()
    for palavra in ("fraude", "favorecimento", "irregularidade comprovada", "desvio"):
        assert palavra not in texto
    assert "não prova" in res["observacao"]


def test_dispensas_recorte_fornecedor_cruzamento_e_limite_informado(cliente, gravador):
    _programar_contratos(gravador)
    res = chamar("dispensas_repetidas", codigo_orgao="26000",
                 data_inicial="2026-01-01", data_final="2026-12-31",
                 cpf_cnpj="12.345.678/0001-90", limite_compras_servicos=100000.0)
    assert res["resumo"]["sem_licitacao_reconhecidos"] == 2
    assert res["distribuicao_limite"]["faixa_proxima_ate_o_limite"] == 0
    assert res["cruzamento_sugerido"]["identificador"] == {
        "tipo": "cnpj", "valor": "12345678000190"}


def test_dispensas_parcial_vazio_e_exportacao(cliente, gravador):
    _programar_contratos(gravador, mais=True)
    res = chamar("dispensas_repetidas", codigo_orgao="26000",
                 data_inicial="01/01/2026", data_final="31/12/2026", paginas=1)
    assert res["resumo"]["pode_haver_mais"] is True
    assert res["parcial"] is True
    assert any("pode haver mais" in a for a in res["alertas"])

    _programar_contratos(gravador, contratos=[])
    res = chamar("dispensas_repetidas", codigo_orgao="26000",
                 data_inicial="01/01/2026", data_final="31/12/2026")
    assert res["grupos"] == [] and res["casos"] == []
    assert any("Nenhuma contratação" in a for a in res["alertas"])

    _programar_contratos(gravador)
    res = chamar("dispensas_repetidas", codigo_orgao="26000",
                 data_inicial="01/01/2026", data_final="31/12/2026",
                 formato="markdown")
    for secao in ("Distribuição em relação ao limite", "Grupos por fornecedor",
                  "Objetos semelhantes", "Casos (trilha documental)",
                  "Explicações legítimas possíveis"):
        assert secao in res["conteudo"]
    assert "Fonte:" in res["conteudo"]
    res = chamar("dispensas_repetidas", codigo_orgao="26000",
                 data_inicial="01/01/2026", data_final="31/12/2026", formato="csv")
    linhas = [linha for linha in res["conteudo"].splitlines()
              if not linha.startswith("#")]
    registros = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {r["secao"] for r in registros}
    assert {"Grupos por fornecedor", "Casos (trilha documental)"} <= secoes
