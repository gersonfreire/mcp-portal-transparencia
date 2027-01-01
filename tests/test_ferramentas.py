try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import server

from .conftest import chamar, rodar


def test_lista_ferramentas_somente_leitura():
    tools = rodar(server.mcp.list_tools())
    nomes = {t.name for t in tools}
    assert {"consultar_endpoint", "verificar_sancoes", "listar_contratos", "beneficios_por_municipio"} <= nomes
    # Consulta é somente leitura; só o vigia local grava, e só o arquivo local dele.
    escrita = {t.name for t in tools if not (t.annotations and t.annotations.read_only_hint)}
    assert escrita == {"criar_vigia_cidade", "conferir_vigias_cidade", "remover_vigia_cidade"}
    remover = next(t for t in tools if t.name == "remover_vigia_cidade")
    assert remover.annotations.destructive_hint


def test_descricoes_das_ferramentas_enxutas_e_com_exemplo():
    tools = rodar(server.mcp.list_tools())
    descricoes = {t.name: " ".join((t.description or "").split()) for t in tools}
    # 47 ferramentas (concentração de fornecedores é a 47ª, aguardando release)
    assert len(descricoes) == 47
    assert all("Ex.:" in d for d in descricoes.values())
    assert all(len(d) <= 400 for d in descricoes.values())
    # teto subiu de 12_600 para 13_000 com o calendário do dinheiro federal
    # e para 13_400 com a concentração de fornecedores
    assert sum(len(d) for d in descricoes.values()) <= 13_400


def test_listar_contratos_converte_datas(cliente, gravador):
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 7}])
    res = chamar("listar_contratos", codigo_orgao="26000", data_inicial="2026-01-01", data_final="31/01/2026")
    assert res["itens"] == [{"id": 7}]
    p = gravador.chamadas[0].url.params
    assert p["dataInicial"] == "01/01/2026" and p["dataFinal"] == "31/01/2026" and p["codigoOrgao"] == "26000"


def test_verificar_sancoes_cnpj(cliente, gravador):
    gravador.respostas["/api-de-dados/ceis"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    res = chamar("verificar_sancoes", cpf_cnpj="12.345.678/0001-90")
    assert res["tipo"] == "CNPJ"
    assert set(res["cadastros_consultados"]) == {"ceis", "cnep", "cepim", "acordos-leniencia"}
    assert res["encontrado_em"] == ["ceis"]
    caminhos = {c.url.path for c in gravador.chamadas}
    assert "/api-de-dados/ceaf" not in caminhos
    ceis = [c for c in gravador.chamadas if c.url.path == "/api-de-dados/ceis"][0]
    assert ceis.url.params["codigoSancionado"] == "12345678000190"


def test_beneficios_por_municipio(cliente, gravador):
    chamar("beneficios_por_municipio", programa="novo-bolsa-familia", mes_ano="2026-10", codigo_ibge="5300108")
    req = gravador.chamadas[0]
    assert req.url.path == "/api-de-dados/novo-bolsa-familia-por-municipio"
    assert req.url.params["mesAno"] == "202610" and req.url.params["codigoIbge"] == "5300108"


def test_consultar_endpoint_generico(cliente, gravador):
    res = chamar("consultar_endpoint", caminho="emendas/documentos/ABC123", parametros={"pagina": 1})
    assert gravador.chamadas[0].url.path == "/api-de-dados/emendas/documentos/ABC123"
    assert res["paginas_lidas"] == 1


def test_erros_viram_mensagem(cliente):
    res = chamar("consultar_pessoa_juridica", cnpj="123")
    assert "14 dígitos" in res["_erro"]
    res = chamar("consultar_endpoint", caminho="/api-de-dados/nao-existe")
    assert "listar_endpoints" in res["_erro"]


def test_sem_chave_pela_ferramenta(gravador):
    from portal_transparencia_mcp.cliente import PortalCliente
    from portal_transparencia_mcp.config import Config

    server.definir_cliente(PortalCliente(Config(chave=None), transporte=httpx.MockTransport(gravador)))
    try:
        res = chamar("listar_orgaos", descricao="saude")
        assert "PORTAL_TRANSPARENCIA_API_KEY" in res["_erro"]
    finally:
        server.definir_cliente(None)


def test_resposta_grande_e_cortada(cliente, gravador):
    object.__setattr__(cliente.config, "max_caracteres", 5_000)
    gravador.respostas["/api-de-dados/orgaos-siafi"] = lambda r: httpx.Response(
        200, json=[{"codigo": str(i), "descricao": "x" * 200} for i in range(100)])
    res = chamar("listar_orgaos")
    assert len(res["itens"]) < 100
    assert "aviso" in res


def test_descrever_e_listar(cliente):
    d = chamar("descrever_endpoint", caminho="/api-de-dados/viagens")
    obrig = {p["nome"] for p in d["parametros"] if p["obrigatorio"]}
    assert {"dataIdaDe", "codigoOrgao", "pagina"} <= obrig
    lst = chamar("listar_endpoints", termo="leniencia")
    assert lst["quantidade"] >= 1


def test_valores_viram_numero_com_totais(cliente, gravador):
    gravador.respostas["/api-de-dados/despesas/por-orgao"] = lambda r: httpx.Response(
        200, json=[{"orgao": "X", "empenhado": "1.000,50", "pago": "500,00"},
                   {"orgao": "Y", "empenhado": "2.000,00", "pago": "0,00"}])
    res = chamar("despesas_por_orgao", ano=2026, orgao="26000")
    assert res["itens"][0]["empenhado"] == 1000.5
    assert res["totais"] == {"empenhado": 3000.5, "pago": 500.0}
    assert "totais_observacao" in res


def test_buscar_orgao_nos_dois_sistemas(cliente, gravador):
    def siafi(r):
        termo = r.url.params["descricao"]
        achou = termo == "saude" and r.url.params["pagina"] == "1"
        return httpx.Response(200, json=[{"codigo": "36000", "descricao": "Ministério da Saúde"}] if achou else [])
    gravador.respostas["/api-de-dados/orgaos-siafi"] = siafi
    # o SIAPE repete o mesmo órgão em todas as páginas: a ferramenta não deve duplicar
    gravador.respostas["/api-de-dados/orgaos-siape"] = lambda r: httpx.Response(
        200, json=[{"codigo": "36000", "descricao": "MINISTERIO DA SAUDE"}])
    res = chamar("buscar_orgao", nome="saúde")
    assert res["quantidade"] == 2
    assert {o["sistema"] for o in res["orgaos"]} == {"siafi", "siape"}
    # tentou com acento, depois sem acento no SIAFI
    termos = [c.url.params["descricao"] for c in gravador.chamadas if c.url.path.endswith("orgaos-siafi")]
    assert list(dict.fromkeys(termos)) == ["saúde", "saude"]



def test_buscar_orgao_tenta_maiusculas(cliente, gravador):
    def siafi(r):
        achou = r.url.params.get("descricao") == "SAUDE"
        return httpx.Response(200, json=[{"codigo": "36000", "descricao": "MINISTERIO DA SAUDE"}] if achou else [])
    gravador.respostas["/api-de-dados/orgaos-siafi"] = siafi
    res = chamar("buscar_orgao", nome="saúde", sistema="siafi")
    assert res["quantidade"] == 1
    assert "procurado_na_lista_completa" not in res
    termos = [c.url.params["descricao"] for c in gravador.chamadas]
    assert list(dict.fromkeys(termos)) == ["saúde", "saude", "SAÚDE", "SAUDE"]


def test_buscar_orgao_procura_na_lista_completa(cliente, gravador):
    paginas = {
        "1": [{"codigo": "36000", "descricao": "MINISTERIO DA SAUDE"},
              {"codigo": "30000", "descricao": "MINISTERIO DA JUSTICA E SEGURANCA PUBLICA"}],
        "2": [{"codigo": "30108", "descricao": "DEPARTAMENTO DE POLICIA FEDERAL"},
              {"codigo": "36201", "descricao": "FUNDACAO OSWALDO CRUZ"}],
        "3": [{"codigo": "26000", "descricao": "MINISTERIO DA EDUCACAO"}],
    }

    def siafi(r):
        if "descricao" in r.url.params:  # o filtro da API não acha nada
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=paginas.get(r.url.params["pagina"], []))
    gravador.respostas["/api-de-dados/orgaos-siafi"] = siafi
    res = chamar("buscar_orgao", nome="Polícia Federal", sistema="siafi")
    assert [o["codigo"] for o in res["orgaos"]] == ["30108"]
    assert res["procurado_na_lista_completa"] == ["siafi"]
    # a lista completa fica guardada: a segunda busca não lê as páginas de novo
    sem_filtro = sum(1 for c in gravador.chamadas if "descricao" not in c.url.params)
    res = chamar("buscar_orgao", nome="saude", sistema="siafi")
    assert [o["codigo"] for o in res["orgaos"]] == ["36000"]
    assert sum(1 for c in gravador.chamadas if "descricao" not in c.url.params) == sem_filtro == 3

def test_resumir_consulta_agrupa(cliente, gravador):
    def contratos(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[
            {"fornecedor": {"nome": "A"}, "valorFinalCompra": "1.000,00"},
            {"fornecedor": {"nome": "B"}, "valorFinalCompra": "3.000,00"},
            {"fornecedor": {"nome": "A"}, "valorFinalCompra": "500,00"},
        ])
    gravador.respostas["/api-de-dados/contratos"] = contratos
    res = chamar("resumir_consulta", endpoint="/contratos", agrupar_por="fornecedor.nome",
                 parametros={"codigoOrgao": "26000", "dataInicial": "01/01/2026", "dataFinal": "31/01/2026"})
    assert res["registros_lidos"] == 3
    assert res["linhas"][0] == {"fornecedor.nome": "B", "quantidade": 1, "valorFinalCompra": 3000.0}
    assert res["totais_gerais"] == {"valorFinalCompra": 4500.0}


def test_resumir_consulta_campo_inexistente(cliente, gravador):
    gravador.respostas["/api-de-dados/contratos"] = lambda r: httpx.Response(200, json=[{"id": 1}])
    res = chamar("resumir_consulta", endpoint="/contratos", agrupar_por="naoExiste", paginas=1,
                 parametros={"codigoOrgao": "26000", "dataInicial": "01/01/2026", "dataFinal": "31/01/2026"})
    assert "não existe" in res["_erro"] and "id" in res["_erro"]


def test_dossie_fornecedor(cliente, gravador):
    cnpj = "12345678000199"
    gravador.respostas["/api-de-dados/pessoa-juridica"] = lambda r: httpx.Response(
        200, json={"cnpj": cnpj, "razaoSocial": "EMPRESA X"})

    def ceis(r):
        return httpx.Response(200, json=[{"id": 1}] if r.url.params["pagina"] == "1" else [])
    gravador.respostas["/api-de-dados/ceis"] = ceis

    def contratos(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[
            {"id": 10, "dataAssinatura": "2025-01-10", "dataFimVigencia": "2099-12-31", "valorFinalCompra": "1.000,00",
             "unidadeGestora": {"orgaoMaximo": {"nome": "MINISTERIO A"}}},
            {"id": 11, "dataAssinatura": "2024-03-01", "dataFimVigencia": "2024-12-31", "valorFinalCompra": 500.0,
             "unidadeGestora": {"orgaoMaximo": {"nome": "MINISTERIO B"}}},
        ])
    gravador.respostas["/api-de-dados/contratos/cpf-cnpj"] = contratos
    gravador.respostas["/api-de-dados/despesas/recursos-recebidos"] = lambda r: httpx.Response(500, text="falhou")

    res = chamar("dossie_fornecedor", cnpj="12.345.678/0001-99", ano=2025, paginas_contratos=2)
    assert res["cadastro"]["dados"]["razaoSocial"] == "EMPRESA X"
    assert res["sancoes"]["encontrado_em"] == ["ceis"]
    assert res["contratos"]["lidos"] == 2 and res["contratos"]["vigentes"] == 1
    assert res["contratos"]["totais"] == {"valorFinalCompra": 1500.0}
    assert res["contratos"]["por_orgao"][0]["unidadeGestora.orgaoMaximo.nome"] == "MINISTERIO A"
    assert res["contratos"]["mais_recentes"][0]["id"] == 10
    assert "erro" in res["recursos_recebidos"]  # uma parte falha, as outras vêm
    assert any("CEIS" in a for a in res["alertas"])
    assert any("recursos_recebidos" in a for a in res["alertas"])
    params = [c.url.params for c in gravador.chamadas if c.url.path.endswith("recursos-recebidos")][0]
    assert params["mesAnoInicio"] == "01/2025" and params["mesAnoFim"] == "12/2025" and params["codigoFavorecido"] == cnpj


def test_dossie_cnpj_invalido(cliente):
    assert "14 dígitos" in chamar("dossie_fornecedor", cnpj="123")["_erro"]


def test_buscar_municipio_vitoria():
    for nome, uf in [("Vitória, ES", None), ("vitoria es", None), ("Vitória", "ES"), ("VITORIA", "es")]:
        res = chamar("buscar_municipio", nome=nome, uf=uf)
        assert res["quantidade"] == 1, (nome, uf, res)
        assert res["municipios"][0]["codigo_ibge"] == "3205309"
        assert res["municipios"][0]["uf"] == "ES"


def test_buscar_municipio_ambiguo_devolve_candidatos():
    res = chamar("buscar_municipio", nome="Santa Maria")
    assert res["quantidade"] > 1
    assert {m["uf"] for m in res["municipios"]} > {"RS"}
    assert all(m["nome"] == "Santa Maria" for m in res["municipios"])


def test_buscar_municipio_inexistente_e_uf_invalida():
    res = chamar("buscar_municipio", nome="Cidade Que Não Existe", uf="ES")
    assert res["quantidade"] == 0 and res["municipios"] == []
    res = chamar("buscar_municipio", nome="Vitória", uf="XX")
    assert "UF inválida" in res["_erro"]


def _programar_panorama(gravador, falhar_bpc=False, falhar_transferencias=False):
    def transf(r):
        if falhar_transferencias:
            return httpx.Response(500, text="falhou")
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[
            {"valor": "1.000,00", "tipoTransferencia": {"nome": "FPM"}, "orgao": {"nome": "MINISTERIO A"}},
            {"valor": "500,00", "tipoTransferencia": {"nome": "SUS"}, "orgao": {"nome": "MINISTERIO B"}},
            {"valor": 250.0, "tipoTransferencia": {"nome": "FPM"}, "orgao": {"nome": "MINISTERIO A"}},
        ])
    gravador.respostas["/api-de-dados/despesas/transferencias"] = transf
    programas = {
        "novo-bolsa-familia": [{"tipo": "BOLSA", "valor": "2.000,00", "quantidadeBeneficiados": 10}],
        "bpc": [{"tipo": "BPC", "valor": "1.500,00", "quantidadeBeneficiados": 3}],
        "pe-de-meia": [{"tipo": "PE DE MEIA", "valor": "300,00", "quantidadeBeneficiados": 5}],
        "gas-do-povo": [],
    }
    for programa, itens in programas.items():
        caminho = f"/api-de-dados/{programa}-por-municipio"
        if programa == "bpc" and falhar_bpc:
            gravador.respostas[caminho] = lambda r: httpx.Response(500, text="falhou")
        else:
            gravador.respostas[caminho] = (lambda itens: lambda r: httpx.Response(200, json=itens))(itens)

    def recursos(r):
        if r.url.params["pagina"] != "1":
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[
            {"nomePessoa": "PREFEITURA", "valor": "900,00"},
            {"nomePessoa": "EMPRESA X", "valor": "100,00"},
            {"nomePessoa": "PREFEITURA", "valor": 100.0},
        ])
    gravador.respostas["/api-de-dados/despesas/recursos-recebidos"] = recursos


def test_panorama_municipio_pelo_nome(cliente, gravador):
    _programar_panorama(gravador)
    res = chamar("panorama_municipio", municipio="Vitória, ES", mes_ano="10/2026")
    assert res["municipio"] == {"nome": "Vitória", "uf": "ES", "codigo_ibge": "3205309"}
    assert res["mes_ano"] == 202610
    transf = res["transferencias"]
    assert transf["total"] == 1750.0 and transf["registros"] == 3
    assert transf["por_tipo"][0] == {"tipoTransferencia": "FPM", "quantidade": 2, "valor": 1250.0}
    assert transf["por_orgao"][0]["orgao"] == "MINISTERIO A"
    benef = res["beneficios"]
    assert benef["total"] == 3800.0 and benef["quantidade_beneficiados"] == 18
    assert benef["programas"]["novo-bolsa-familia"]["valor"] == 2000.0
    assert benef["programas"]["gas-do-povo"]["valor"] == 0.0
    fav = res["maiores_favorecidos"]
    assert fav["total"] == 1100.0
    assert fav["maiores"][0] == {"nomePessoa": "PREFEITURA", "quantidade": 2, "valor": 1000.0}
    assert res["alertas"] == []
    assert "não some os totais" in res["observacao"]
    assert res["fonte"]["consultas"] and not res["fonte"].get("falhas")
    params = [c.url.params for c in gravador.chamadas if c.url.path.endswith("despesas/transferencias")][0]
    assert params["mesAno"] == "202610" and params["codigoIbge"] == "3205309"
    params = [c.url.params for c in gravador.chamadas if c.url.path.endswith("recursos-recebidos")][0]
    assert params["mesAnoInicio"] == "10/2026" and params["mesAnoFim"] == "10/2026"
    assert params["codigoIBGE"] == "3205309"


def test_panorama_municipio_falha_parcial(cliente, gravador):
    _programar_panorama(gravador, falhar_bpc=True, falhar_transferencias=True)
    res = chamar("panorama_municipio", municipio="3205309", mes_ano="2026-10")
    assert "erro" in res["transferencias"]  # uma parte falha, as outras vêm
    assert "erro" in res["beneficios"]["programas"]["bpc"]
    assert res["beneficios"]["total"] == 2300.0  # sem o BPC
    assert res["maiores_favorecidos"]["total"] == 1100.0
    assert any("transferências" in a for a in res["alertas"])
    assert any("bpc" in a for a in res["alertas"])
    assert res["fonte"]["falhas"] >= 2


def test_panorama_municipio_ambiguo_e_inexistente(cliente):
    res = chamar("panorama_municipio", municipio="Santa Maria", mes_ano="2026-10")
    assert "ambíguo" in res["_erro"] and "UF" in res["_erro"]
    res = chamar("panorama_municipio", municipio="Cidade Que Não Existe", uf="ES", mes_ano="2026-10")
    assert "não encontrado" in res["_erro"]
    res = chamar("panorama_municipio", municipio="9999999", mes_ano="2026-10")
    assert "não encontrado" in res["_erro"]
