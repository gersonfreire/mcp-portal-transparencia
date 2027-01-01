"""Simetria com os projetos irmãos: cobertura_e_metodologia e cruzamento_sugerido."""

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import fonte, server

from .conftest import chamar, rodar

CNPJ = "12345678000190"
IBGE = "3205309"  # Vitória-ES


def test_cobertura_sem_chave_nem_consulta(cliente, gravador):
    res = chamar("cobertura_e_metodologia")
    assert gravador.chamadas == []  # não consulta a API
    assert res["cobertura"]["consultas_catalogo"] == 133
    assert sum(res["cobertura"]["consultas_por_grupo"].values()) == 133
    assert res["cobertura"]["consultas_restritas_180_por_minuto"] == 8
    assert res["cobertura"]["municipios_na_lista_do_pacote"] == 5571
    assert "cobertura_e_metodologia" in res["ferramentas"]
    # 47 ferramentas (concentração de fornecedores é a 47ª, aguardando release)
    assert res["quantidade_ferramentas"] == len(res["ferramentas"]) == 47
    assert res["projetos_irmaos"] == [
        "preco-na-bomba-mcp", "escola-da-minha-cidade-mcp", "siconfi-mcp"]
    assert res["fonte"]["consultas"] == []
    assert res["limitacoes"] and res["metodo"]
    assert "lançada na 0.18.0" in res["estado_do_projeto"]
    assert "saiu na 0.19.0" in res["estado_do_projeto"]
    assert "saiu na 0.20.0" in res["estado_do_projeto"]
    assert "saíram na 0.21.0" in res["estado_do_projeto"]
    assert "41ª, na 0.25.0" in res["estado_do_projeto"]
    assert "lançado na 0.26.0" in res["estado_do_projeto"]
    assert "vigia local de novidades da cidade" in res["estado_do_projeto"]
    assert "46ª ferramenta" in res["estado_do_projeto"]
    assert "47ª ferramenta" in res["estado_do_projeto"]
    assert "concentracao_fornecedores_cidade" in res["ferramentas"]
    assert "calendario_dinheiro_federal_cidade" in res["ferramentas"]


def test_cobertura_exportavel(cliente):
    md = chamar("cobertura_e_metodologia", formato="markdown")
    assert md["parcial"] is False
    assert "cobertura e metodologia" in md["conteudo"]
    assert "Cruzamento" in md["conteudo"] or "cruzamento" in md["conteudo"]
    csv = chamar("cobertura_e_metodologia", formato="csv")
    assert "secao" in csv["conteudo"].splitlines()[-1] or "secao," in csv["conteudo"]


def test_cruzamento_municipio_na_resposta(cliente, gravador):
    res = chamar("beneficios_por_municipio", programa="novo-bolsa-familia",
                 mes_ano="2026-10", codigo_ibge=IBGE)
    cruz = res["cruzamento_sugerido"]
    assert cruz["identificador"] == {"tipo": "codigo_ibge_municipio", "valor": IBGE}
    assert cruz["projetos_irmaos"] == fonte.PROJETOS_IRMAOS
    ferramentas = {(c["projeto"], c["ferramenta"]) for c in cruz["consultas_sugeridas"]}
    assert ("siconfi-mcp", "dinheiro_federal_na_cidade") in ferramentas
    assert ("escola-da-minha-cidade-mcp", "raio_x_educacao_cidade") in ferramentas
    assert ("preco-na-bomba-mcp", "raio_x_cidade") in ferramentas
    # fora do bloco fonte, como nos irmãos
    assert "cruzamento_sugerido" not in res["fonte"]


def test_cruzamento_cnpj_na_resposta(cliente, gravador):
    res = chamar("consultar_pessoa_juridica", cnpj="12.345.678/0001-90")
    cruz = res["cruzamento_sugerido"]
    assert cruz["identificador"] == {"tipo": "cnpj", "valor": CNPJ}
    assert cruz["projeto_irmao"] == "preco-na-bomba-mcp"
    assert cruz["consultas_sugeridas"] == ["consultar_posto_cnpj", "dossie_posto"]
    assert "não prova nada" in cruz["pergunta"]


def test_cpf_nunca_gera_cruzamento(cliente, gravador):
    res = chamar("verificar_sancoes", cpf_cnpj="123.456.789-09")
    assert res["tipo"] == "CPF"
    assert "cruzamento_sugerido" not in res
    res = chamar("contratos_do_fornecedor", cpf_cnpj="12345678909")
    assert "cruzamento_sugerido" not in res


def test_sem_recorte_sem_cruzamento(cliente, gravador):
    res = chamar("listar_endpoints", termo="contrato")
    assert "cruzamento_sugerido" not in res
    res = chamar("listar_contratos", codigo_orgao="26000")
    assert "cruzamento_sugerido" not in res


def test_buscar_municipio_unico_e_ambiguo(cliente):
    res = chamar("buscar_municipio", nome="Vitória", uf="ES")
    assert res["quantidade"] == 1
    assert res["cruzamento_sugerido"]["identificador"]["valor"] == IBGE
    ambiguo = chamar("buscar_municipio", nome="Santa Cruz")
    assert ambiguo["quantidade"] > 1
    assert "cruzamento_sugerido" not in ambiguo


def test_municipio_e_cnpj_juntos_trazem_lista(cliente, gravador):
    res = chamar("recursos_recebidos", mes_inicio="01/2026", mes_fim="06/2026",
                 codigo_favorecido=CNPJ, codigo_ibge=IBGE)
    assert len(res["cruzamentos_sugeridos"]) == 2
    assert res["cruzamento_sugerido"] == res["cruzamentos_sugeridos"][0]
    tipos = {c["identificador"]["tipo"] for c in res["cruzamentos_sugeridos"]}
    assert tipos == {"codigo_ibge_municipio", "cnpj"}


def test_cruzamento_vai_na_exportacao(cliente, gravador):
    gravador.respostas["/api-de-dados/novo-bolsa-familia-por-municipio"] = (
        lambda r: httpx.Response(200, json=[{"valor": "1.000,00"}]))
    md = chamar("beneficios_por_municipio", programa="novo-bolsa-familia",
                mes_ano="2026-10", codigo_ibge=IBGE, formato="markdown")
    assert md["cruzamento_sugerido"]["identificador"]["valor"] == IBGE
    assert "Cruzamento sugerido" in md["conteudo"]
    assert IBGE in md["conteudo"]
    csv = chamar("beneficios_por_municipio", programa="novo-bolsa-familia",
                 mes_ano="2026-10", codigo_ibge=IBGE, formato="csv")
    assert "# Cruzamento sugerido:" in csv["conteudo"]
    assert IBGE in csv["conteudo"]


def test_identificador_invalido_nao_vira_cruzamento():
    assert fonte.cruzamento_sugerido_municipio("123") is None
    assert fonte.cruzamento_sugerido_municipio(None) is None
    assert fonte.cruzamento_sugerido_cnpj("12345678909") is None  # CPF
    assert fonte.cruzamento_sugerido_cnpj("") is None


def test_panorama_municipio_traz_cruzamento(cliente, gravador):
    res = chamar("panorama_municipio", municipio="Vitória, ES", mes_ano="2026-10")
    assert res["municipio"]["codigo_ibge"] == IBGE
    assert res["cruzamento_sugerido"]["identificador"]["valor"] == IBGE


def test_ferramentas_contam_cobertura():
    nomes = {t.name for t in rodar(server.mcp.list_tools())}
    assert "cobertura_e_metodologia" in nomes
    assert len(nomes) == 47  # concentração de fornecedores é a 47ª (aguardando release)
