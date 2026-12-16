from portal_transparencia_mcp import catalogo


def test_catalogo_carrega_e_tem_endpoints_principais():
    cat = catalogo.carregar()
    assert len(cat) > 100
    for caminho in ["/api-de-dados/contratos", "/api-de-dados/ceis", "/api-de-dados/pessoa-juridica",
                    "/api-de-dados/emendas", "/api-de-dados/cartoes", "/api-de-dados/despesas/por-orgao"]:
        assert caminho in cat


def test_resolver_aceita_modelo_e_valor_preenchido():
    ep, valores = catalogo.resolver("/api-de-dados/ceis/123")
    assert ep.caminho == "/api-de-dados/ceis/{id}"
    assert valores == {"id": "123"}
    ep, _ = catalogo.resolver("contratos/cpf-cnpj")
    assert ep.caminho == "/api-de-dados/contratos/cpf-cnpj"


def test_buscar_ignora_acentos():
    nomes = [e.caminho for e in catalogo.buscar("licitacoes")]
    assert "/api-de-dados/licitacoes" in nomes
    assert catalogo.buscar(grupo="sancoes")


def test_restritos_marcados():
    cat = catalogo.carregar()
    assert cat["/api-de-dados/despesas/documentos-por-favorecido"].restrito
    assert not cat["/api-de-dados/contratos"].restrito
