import pytest

from portal_transparencia_mcp import server

from .conftest import rodar


def _texto(nome, **args):
    res = rodar(server.mcp.get_prompt(nome, args))
    return res.messages[0].content.text


def test_roteiros_aparecem_no_menu():
    prompts = {p.name: p for p in rodar(server.mcp.list_prompts())}
    assert set(prompts) == {"investigar_fornecedor", "gastos_de_um_orgao", "dinheiro_federal_no_municipio",
                   "comparar_periodos", "emendas_parlamentares", "investigar_licitacao",
                   "conferir_convenio", "obter_chave_api", "primeira_pergunta"}
    assert prompts["investigar_fornecedor"].title == "Investigar fornecedor"
    obrigatorios = {a.name for a in prompts["investigar_fornecedor"].arguments if a.required}
    assert obrigatorios == {"cnpj"}


def test_investigar_fornecedor_limpa_cnpj():
    texto = _texto("investigar_fornecedor", cnpj="12.345.678/0001-90", ano="2025")
    assert 'cnpj="12345678000190"' in texto and "ano=2025" in texto
    assert "dossie_fornecedor" in texto and "verificar_sancoes" in texto


def test_gastos_de_um_orgao_usa_ano_e_busca_codigo():
    texto = _texto("gastos_de_um_orgao", orgao="Ministério da Saúde", ano="2026")
    assert "buscar_orgao" in texto and "despesas_por_orgao" in texto
    assert 'dataInicial="01/01/2026"' in texto and 'mes_extrato_fim="12/2026"' in texto


def test_dinheiro_federal_no_municipio_converte_mes():
    texto = _texto("dinheiro_federal_no_municipio", codigo_ibge="3205309", mes_ano="10/2026")
    assert 'mes_ano="202610"' in texto and 'municipio="3205309"' in texto
    assert "panorama_municipio" in texto
    assert "sem listar beneficiários" in texto


def test_comparar_periodos_roteiro():
    texto = _texto("comparar_periodos", alvo="Vitória, ES", periodo_inicial="10/2025", periodo_final="10/2026")
    assert "comparar_periodos_municipio" in texto and "comparar_gastos_orgao" in texto
    assert "não calcule o percentual" in texto


@pytest.mark.parametrize("nome,args", [
    ("investigar_fornecedor", {"cnpj": "123"}),
    ("gastos_de_um_orgao", {"orgao": "saúde", "ano": "26"}),
    ("dinheiro_federal_no_municipio", {"codigo_ibge": "32053", "mes_ano": "2026-10"}),
    ("comparar_periodos", {"alvo": "MEC", "periodo_inicial": "2025", "periodo_final": "2025"}),
])
def test_roteiros_recusam_dados_invalidos(nome, args):
    with pytest.raises(Exception):
        _texto(nome, **args)


def test_investigar_licitacao_roteiro():
    texto = _texto("investigar_licitacao", licitacao="67890")
    assert "dossie_licitacao" in texto and "id=67890" in texto
    assert "Valor de contrato não é valor pago" in texto
    texto = _texto("investigar_licitacao", licitacao="25000.123456/2023-11")
    assert 'processo="25000123456202311"' in texto


def test_conferir_convenio_roteiro():
    texto = _texto("conferir_convenio", identificador="123456")
    assert 'dossie_convenio com numero="123456"' in texto
    assert "não obra ou serviço entregue" in texto
    texto = _texto("conferir_convenio", identificador="12345", tipo="id")
    assert "dossie_convenio com id=12345" in texto
    texto = _texto("conferir_convenio", identificador="25000.123456/2024-11", tipo="processo")
    assert 'processo="25000.123456/2024-11"' in texto
    with pytest.raises(Exception):
        _texto("conferir_convenio", identificador="123456", tipo="cnpj")


def test_emendas_parlamentares_roteiro():
    texto = _texto("emendas_parlamentares", autor="Dep. Exemplo", ano="2026", destino="ES")
    assert "panorama_emendas" in texto and 'uf_destino="ES"' in texto
    assert "valor indicado" in texto
    texto = _texto("emendas_parlamentares", autor="Dep. Exemplo", destino="Vitória")
    assert 'municipio_destino="Vitória"' in texto


def test_primeira_pergunta_guiada():
    texto = _texto("primeira_pergunta", municipio="Vitória, ES")
    assert "buscar_municipio" in texto and "panorama_municipio" in texto
    assert 'municipio="Vitória, ES"' in texto
    # fonte, período e limites declarados, nesta ordem, antes dos números
    assert texto.index("a fonte") < texto.index("o período") < texto.index("os limites")
    assert "mês anterior" in texto
    assert "Não some os totais" in texto
    # sem chave: explica como obter, sem pedir a chave na conversa
    assert "como_obter_chave" in texto
    assert "cadastrar-email" in texto
    assert "Nunca peça para a pessoa colar a chave na conversa" in texto
    texto_mes = _texto("primeira_pergunta", municipio="3205309", mes_ano="10/2026")
    assert 'mes_ano="202610"' in texto_mes
    with pytest.raises(Exception):
        _texto("primeira_pergunta", municipio="x")
    with pytest.raises(Exception):
        _texto("primeira_pergunta", municipio="Vitória, ES", mes_ano="2026")
