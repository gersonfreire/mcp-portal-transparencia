import csv
import io

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from .conftest import chamar

CONVENIO = {
    "id": 12345,
    "numero": "123456",
    "numeroOriginal": "98765/2024",
    "numeroProcesso": "25000.123456/2024-11",
    "objeto": "Construção de unidade de saúde",
    "situacao": "Em execução",
    "tipoInstrumento": "Convênio",
    "orgaoConcedente": {"codigo": "36000", "nome": "MINISTÉRIO EXEMPLO"},
    "convenente": {"nome": "PREFEITURA EXEMPLO", "cnpj": "12.345.678/0001-90"},
    "municipio": {"nome": "Vitória", "uf": "ES", "codigoIBGE": "3205309"},
    "uf": "ES",
    "dataInicioVigencia": "2025-01-01",
    "dataFimVigencia": "2099-12-31",
    "dataUltimaLiberacao": "2026-01-15",
    "valorTotal": "1.000.000,00",
    "valorRepasse": "900.000,00",
    "valorContrapartida": "100.000,00",
    "valorLiberado": "250.000,00",
}
EMENDAS = [{"codigoEmenda": "E1", "numeroEmenda": "123", "valorConvenio": "900.000,00"}]
SANCAO = [{"id": 1, "sancionado": {"nome": "PREFEITURA EXEMPLO"}}]


def _programar(gravador, convenio=None, candidatos=None, emendas=None, sancoes=None,
               falhar=None, mais_paginas_emendas=False, mais_paginas_resolucao=False):
    registro = CONVENIO if convenio is None else convenio
    lista = candidatos if candidatos is not None else [registro]

    def resolucao(r):
        if mais_paginas_resolucao or r.url.params.get("pagina", "1") == "1":
            return httpx.Response(200, json=lista)
        return httpx.Response(200, json=[])

    gravador.respostas["/api-de-dados/convenios/id"] = lambda r: httpx.Response(200, json=registro)
    for caminho in ("numero", "numero-original", "numero-processo"):
        gravador.respostas[f"/api-de-dados/convenios/{caminho}"] = resolucao

    def emendas_resposta(r):
        if falhar == "emendas":
            return httpx.Response(500, text="falhou")
        if mais_paginas_emendas or r.url.params.get("pagina", "1") == "1":
            return httpx.Response(200, json=EMENDAS if emendas is None else emendas)
        return httpx.Response(200, json=[])

    gravador.respostas["/api-de-dados/convenios/numero/emendas"] = emendas_resposta

    registros_sancoes = {"ceis": SANCAO} if sancoes is None else sancoes
    for cadastro in ("ceis", "cnep", "cepim", "ceaf", "acordos-leniencia"):
        def sancao_resposta(r, cadastro=cadastro):
            if falhar == cadastro:
                return httpx.Response(500, text="falhou")
            if r.url.params.get("pagina", "1") == "1":
                return httpx.Response(200, json=registros_sancoes.get(cadastro, []))
            return httpx.Response(200, json=[])

        gravador.respostas[f"/api-de-dados/{cadastro}"] = sancao_resposta


def test_dossie_convenio_secoes_valores_e_cruzamento(cliente, gravador):
    _programar(gravador)
    res = chamar("dossie_convenio", id=12345)
    assert res["convenio"]["dados"]["objeto"] == "Construção de unidade de saúde"
    assert res["resumo"]["orgao_concedente"] == "MINISTÉRIO EXEMPLO"
    assert res["resumo"]["convenente"] == "PREFEITURA EXEMPLO"
    assert res["resumo"]["municipio"] == "Vitória" and res["resumo"]["uf"] == "ES"
    assert res["resumo"]["vigente_pelas_datas"] is True
    assert res["valores"]["valor_total"] == 1000000.0
    assert res["valores"]["valor_repasse"] == 900000.0
    assert res["valores"]["valor_contrapartida"] == 100000.0
    assert res["valores"]["valor_liberado"] == 250000.0
    assert res["valores"]["percentual_liberado"] == 25.0
    assert res["valores"]["comparavel"] is True
    assert res["valores"]["campos"]["valor_total"] == "valorTotal"
    assert res["emendas_relacionadas"]["registros"] == 1
    assert res["emendas_relacionadas"]["totais"] == {"valorConvenio": 900000.0}
    assert res["sancoes_convenente"]["encontrado_em"] == ["ceis"]
    assert any("Convenente presente em cadastro de sanções: CEIS" in a for a in res["alertas"])
    assert res["parcial"] is False
    assert res["requisicoes"]["maximo"] == 18  # resolução + 5 de emendas + até 12 de sanções
    consultas = {c["consulta"] for c in res["fonte"]["consultas"]}
    assert "/api-de-dados/convenios/id" in consultas
    assert "/api-de-dados/convenios/numero/emendas" in consultas
    assert not res["fonte"].get("falhas")
    # cruzamento pelos dois identificadores do convênio resolvido
    tipos = {c["identificador"]["tipo"]: c["identificador"]["valor"]
             for c in res["cruzamentos_sugeridos"]}
    assert tipos == {"codigo_ibge_municipio": "3205309", "cnpj": "12345678000190"}
    emendas_chamada = [c for c in gravador.chamadas
                       if c.url.path.endswith("convenios/numero/emendas")][0]
    assert emendas_chamada.url.params["numeroConvenio"] == "123456"
    ceis_chamada = [c for c in gravador.chamadas if c.url.path.endswith("/ceis")][0]
    assert ceis_chamada.url.params["codigoSancionado"] == "12345678000190"
    texto = " ".join(res["alertas"]).lower()
    for palavra in ("fraude", "favorecimento", "prejuízo", "irregular", "desvio"):
        assert palavra not in texto


def test_dossie_convenio_resolve_por_numero_original_e_processo(cliente, gravador):
    _programar(gravador)
    casos = [
        ({"numero": "123456"}, "convenios/numero", "numero", "123456"),
        ({"numero_original": "98765/2024"}, "convenios/numero-original",
         "numeroOriginal", "98765/2024"),
        ({"processo": "25000.123456/2024-11"}, "convenios/numero-processo",
         "numeroProcesso", "25000.123456/2024-11"),
    ]
    for args, caminho, parametro, valor in casos:
        res = chamar("dossie_convenio", **args)
        assert res["convenio"]["dados"]["id"] == 12345
        chamada = [c for c in gravador.chamadas if c.url.path.endswith(caminho)][-1]
        assert chamada.url.params[parametro] == valor
    assert "Informe um único identificador" in chamar("dossie_convenio")["_erro"]
    assert "Informe um único identificador" in chamar(
        "dossie_convenio", id=12345, numero="123456")["_erro"]


def test_dossie_convenio_candidatos_multiplos_sem_escolha(cliente, gravador):
    outro = {**CONVENIO, "id": 99999, "numero": "654321"}
    _programar(gravador, candidatos=[CONVENIO, outro])
    res = chamar("dossie_convenio", numero="123456")
    assert len(res["convenio"]["candidatos"]) == 2
    assert res["valores"]["nao_consultado"] is True
    assert res["emendas_relacionadas"]["nao_consultado"] is True
    assert res["sancoes_convenente"]["nao_consultado"] is True
    assert any("nenhum foi escolhido" in a for a in res["alertas"])
    assert res["parcial"] is True
    assert "cruzamento_sugerido" not in res  # candidato não é recorte escolhido


def test_dossie_convenio_percentual_so_quando_comparavel(cliente, gravador):
    # total zerado: percentual recusado, absolutos mantidos
    _programar(gravador, convenio={**CONVENIO, "valorTotal": "0,00"}, sancoes={})
    res = chamar("dossie_convenio", id=12345)
    assert res["valores"]["percentual_liberado"] is None
    assert res["valores"]["comparavel"] is False
    assert "sem base positiva" in res["valores"]["percentual_liberado_motivo"]
    assert res["valores"]["valor_liberado"] == 250000.0
    assert any("Percentual liberado não calculado" in a for a in res["alertas"])
    assert res["parcial"] is False  # ausência declarada não é falha de consulta

    # liberado ausente: nunca vira zero
    sem_liberado = {k: v for k, v in CONVENIO.items() if k != "valorLiberado"}
    _programar(gravador, convenio=sem_liberado, sancoes={})
    res = chamar("dossie_convenio", id=12345)
    assert res["valores"]["valor_liberado"] is None
    assert res["valores"]["percentual_liberado"] is None
    assert "não traz o valor liberado" in res["valores"]["percentual_liberado_motivo"]

    # sem valorTotal, o valorCelebrado é o denominador declarado em campos
    celebrado = {k: v for k, v in CONVENIO.items() if k != "valorTotal"}
    celebrado["valorCelebrado"] = "500.000,00"
    _programar(gravador, convenio=celebrado, sancoes={})
    res = chamar("dossie_convenio", id=12345)
    assert res["valores"]["valor_total"] == 500000.0
    assert res["valores"]["campos"]["valor_total"] == "valorCelebrado"
    assert res["valores"]["percentual_liberado"] == 50.0

    # liberado acima do total: percentual acima de 100 e alerta com os dois valores
    _programar(gravador, convenio={**CONVENIO, "valorLiberado": "1.200.000,00"}, sancoes={})
    res = chamar("dossie_convenio", id=12345)
    assert res["valores"]["percentual_liberado"] == 120.0
    assert any("acima do valor total" in a and "1200000.00" in a for a in res["alertas"])


def test_dossie_convenio_alertas_de_vigencia(cliente, gravador):
    _programar(gravador, convenio={**CONVENIO, "dataFimVigencia": "2020-12-31"}, sancoes={})
    res = chamar("dossie_convenio", id=12345)
    assert res["resumo"]["vigente_pelas_datas"] is False
    assert any("Vigência encerrada em 2020-12-31 com liberação parcial" in a
               and "25.00%" in a for a in res["alertas"])

    _programar(gravador, convenio={**CONVENIO, "valorLiberado": "0,00"}, sancoes={})
    res = chamar("dossie_convenio", id=12345)
    assert res["valores"]["percentual_liberado"] == 0.0
    assert any("vigente pelas datas" in a and "sem valor liberado" in a
               for a in res["alertas"])

    _programar(gravador, convenio={**CONVENIO, "dataFimVigencia": "2020-12-31",
                                   "valorLiberado": "0,00"}, sancoes={})
    res = chamar("dossie_convenio", id=12345)
    assert any("Vigência encerrada" in a and "sem valor liberado" in a for a in res["alertas"])


def test_dossie_convenio_falha_parcial_por_secao(cliente, gravador):
    _programar(gravador, falhar="emendas")
    res = chamar("dossie_convenio", id=12345)
    assert "erro" in res["emendas_relacionadas"]  # uma seção falha, as outras vêm
    assert res["valores"]["percentual_liberado"] == 25.0
    assert res["sancoes_convenente"]["encontrado_em"] == ["ceis"]
    assert res["parcial"] is True
    assert res["fonte"]["falhas"] >= 1

    _programar(gravador, falhar="ceis")
    res = chamar("dossie_convenio", id=12345)
    assert "erro" in res["sancoes_convenente"]["resultado"]["ceis"]
    assert res["emendas_relacionadas"]["registros"] == 1
    assert res["parcial"] is True
    assert any("cadastro CEIS" in a for a in res["alertas"])


def test_dossie_convenio_secoes_vazias_declaradas(cliente, gravador):
    _programar(gravador, emendas=[], sancoes={})
    res = chamar("dossie_convenio", id=12345)
    assert res["emendas_relacionadas"]["registros"] == 0
    assert res["emendas_relacionadas"]["motivo_vazio"]
    assert res["sancoes_convenente"]["encontrado_em"] == []
    assert any("Nenhuma emenda relacionada localizada" in a
               and "não prova" in a for a in res["alertas"])
    assert res["parcial"] is False


def test_dossie_convenio_sem_numero_nem_documento(cliente, gravador):
    registro = {k: v for k, v in CONVENIO.items() if k != "numero"}
    registro["convenente"] = {"nome": "ENTIDADE EXEMPLO"}
    _programar(gravador, convenio=registro)
    res = chamar("dossie_convenio", id=12345)
    assert res["emendas_relacionadas"]["nao_consultado"] is True
    assert "não trouxe o número" in res["emendas_relacionadas"]["motivo"]
    assert res["sancoes_convenente"]["nao_consultado"] is True
    assert "não trouxe CPF ou CNPJ" in res["sancoes_convenente"]["motivo"]
    assert res["parcial"] is True
    assert res["cnpj_convenente"] is None
    # o município continua gerando cruzamento; CNPJ ausente, não
    assert res["cruzamento_sugerido"]["identificador"] == {
        "tipo": "codigo_ibge_municipio", "valor": "3205309"}


def test_dossie_convenio_mais_paginas_e_vazio(cliente, gravador):
    _programar(gravador, mais_paginas_emendas=True)
    res = chamar("dossie_convenio", id=12345, paginas=1)
    assert res["emendas_relacionadas"]["pode_haver_mais"] is True
    assert res["parcial"] is True
    assert any("pode haver mais" in a for a in res["alertas"])
    assert res["requisicoes"]["maximo"] == 14  # 1 + 1 página de emendas + até 12 de sanções

    _programar(gravador, mais_paginas_resolucao=True)
    res = chamar("dossie_convenio", numero="123456", paginas=1)
    assert res["convenio"]["pode_haver_mais"] is True
    assert res["convenio"]["candidatos"]  # unicidade não provada: não escolhe
    assert res["valores"]["nao_consultado"] is True
    assert res["parcial"] is True

    _programar(gravador, candidatos=[])
    res = chamar("dossie_convenio", numero="000000")
    assert res["convenio"]["dados"] is None
    assert res["convenio"]["motivo_vazio"]
    assert res["emendas_relacionadas"]["nao_consultado"] is True
    assert res["parcial"] is True


def test_dossie_convenio_variantes_de_campos(cliente, gravador):
    # Nomes alternativos do mesmo registro: numeroConvenio, objetivo,
    # valorCelebrado, convenente como texto e código IBGE no primeiro nível.
    registro = {
        "id": 777, "numeroConvenio": "555444", "objetivo": "Objeto exemplo",
        "situacao": {"codigo": "1", "descricao": "Em execução"},
        "orgao": "ÓRGÃO EXEMPLO", "convenente": "ENTIDADE EXEMPLO",
        "cnpjConvenente": "12345678000190", "municipioConvenente": "Vitória",
        "uf": "ES", "codigoIBGE": "3205309",
        "dataInicioVigencia": "2098-01-01", "dataFimVigencia": "2099-12-31",
        "valorCelebrado": 200000.0, "valorLiberado": 50000.0,
    }
    _programar(gravador, convenio=registro, sancoes={})
    res = chamar("dossie_convenio", id=777)
    assert res["resumo"]["numero"] == "555444"
    assert res["resumo"]["objeto"] == "Objeto exemplo"
    assert res["resumo"]["situacao"] == "Em execução"
    assert res["resumo"]["convenente"] == "ENTIDADE EXEMPLO"
    assert res["valores"]["percentual_liberado"] == 25.0
    assert res["valores"]["campos"]["valor_total"] == "valorCelebrado"
    assert res["emendas_relacionadas"]["numero_convenio"] == "555444"
    assert res["resumo"]["vigente_pelas_datas"] is False
    assert any("vigência informada começa em 2098-01-01" in a for a in res["alertas"])
    tipos = {c["identificador"]["tipo"] for c in res["cruzamentos_sugeridos"]}
    assert tipos == {"codigo_ibge_municipio", "cnpj"}


def test_dossie_convenio_exportacao(cliente, gravador):
    _programar(gravador, falhar="emendas")
    res = chamar("dossie_convenio", id=12345, formato="markdown")
    assert res["formato"] == "markdown" and res["parcial"] is True
    conteudo = res["conteudo"]
    for secao in ("Resumo", "Convênio", "Valores", "Emendas relacionadas",
                  "Sanções do convenente — CEIS"):
        assert secao in conteudo
    assert "consulta às emendas relacionadas falhou" in conteudo
    assert "Fonte:" in conteudo
    assert "Cruzamento sugerido" in conteudo and "3205309" in conteudo
    assert res["cruzamentos_sugeridos"]

    res = chamar("dossie_convenio", id=12345, formato="csv")
    linhas = [linha for linha in res["conteudo"].splitlines() if not linha.startswith("#")]
    registros = list(csv.DictReader(io.StringIO("\n".join(linhas))))
    secoes = {r["secao"] for r in registros}
    assert {"Resumo", "Convênio", "Valores", "Emendas relacionadas",
            "Sanções do convenente — CEIS"} <= secoes
    assert any(r["secao"] == "Valores" and r["campo"] == "percentual_liberado"
               and r["valor"] == "25.0" for r in registros)
    assert "# Cruzamento sugerido:" in res["conteudo"]
