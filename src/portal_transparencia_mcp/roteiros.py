"""Roteiros prontos: prompts MCP que encadeiam as ferramentas para perguntas comuns.

Cada roteiro aparece no menu do cliente MCP (por exemplo, como comando no Claude Desktop) e devolve
a instrução que o modelo segue, com as ferramentas na ordem certa.
"""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from mcp.server.mcpserver import MCPServer

from . import formatos as fmt
from .config import URL_CADASTRO_CHAVE

FUSO = ZoneInfo("America/Sao_Paulo")

AVISO_FINAL = (
    "Cite os números como vieram das ferramentas, diga quando uma consulta falhou ou veio vazia e "
    "não tire conclusões sobre irregularidades: aponte só o que os dados mostram."
)


def _ano_ou_atual(ano: str | None) -> int:
    texto = (ano or "").strip()
    if not texto:
        return dt.datetime.now(FUSO).year
    if not texto.isdigit() or not 2000 <= int(texto) <= 2100:
        raise ValueError("Informe o ano com quatro dígitos, como 2026.")
    return int(texto)


def roteiro_investigar_fornecedor(cnpj: str, ano: str | None = None) -> str:
    doc = fmt.so_digitos(cnpj) or ""
    if len(doc) != 14:
        raise ValueError("Informe um CNPJ com 14 dígitos.")
    a = _ano_ou_atual(ano)
    return f"""Investigue o fornecedor de CNPJ {doc} no Portal da Transparência, com foco no ano {a}.

1. Chame dossie_fornecedor com cnpj="{doc}" e ano={a}. Ele traz cadastro, sanções, contratos e recursos recebidos.
2. Se o dossiê mostrar sanções, chame verificar_sancoes com cpf_cnpj="{doc}" para ver o detalhe de cada cadastro.
3. Se houver muitos contratos, chame resumir_consulta com endpoint="/contratos/cpf-cnpj", parametros={{"cpfCnpj": "{doc}"}} e agrupar_por="unidadeGestora.orgaoVinculado.nome" para ver com quais órgãos a empresa mais contrata.
4. Responda com: quem é a empresa, se há sanção vigente, os contratos mais relevantes (valor, órgão, vigência), o total recebido em {a} e os alertas do dossiê.

{AVISO_FINAL}"""


def roteiro_gastos_de_um_orgao(orgao: str, ano: str | None = None) -> str:
    nome = (orgao or "").strip()
    if not nome:
        raise ValueError("Informe o nome ou o código SIAFI do órgão.")
    a = _ano_ou_atual(ano)
    return f"""Mostre como o órgão federal "{nome}" gastou dinheiro em {a}, segundo o Portal da Transparência.

1. Se "{nome}" não for um código numérico, chame buscar_orgao com nome="{nome}" e sistema="siafi". Se vierem vários órgãos, pergunte qual é antes de seguir.
2. Chame despesas_por_orgao com ano={a} e o código no parâmetro orgao_superior (ou orgao, se for uma entidade vinculada) para ver empenhado, liquidado e pago.
3. Chame resumir_consulta com endpoint="/contratos", parametros com codigoOrgao, dataInicial="01/01/{a}" e dataFinal="31/12/{a}", e agrupar_por="fornecedor.nome" para ver os maiores fornecedores.
4. Chame gastos_cartao_pagamento com codigo_orgao, mes_extrato_inicio="01/{a}" e mes_extrato_fim="12/{a}".
5. Responda com: o total empenhado, liquidado e pago, os cinco maiores fornecedores com valores e o total no cartão de pagamento.

{AVISO_FINAL}"""


def roteiro_dinheiro_federal_no_municipio(codigo_ibge: str, mes_ano: str) -> str:
    cod = fmt.so_digitos(codigo_ibge) or ""
    if len(cod) != 7:
        raise ValueError("Informe o código IBGE do município com 7 dígitos (ex.: Vitória-ES 3205309).")
    mes = fmt.mes_ano_int(mes_ano, "mes_ano")
    if mes is None:
        raise ValueError("Informe o mês no formato AAAAMM, AAAA-MM ou MM/AAAA.")
    return f"""Mostre o dinheiro federal que chegou ao município de código IBGE {cod} no mês {mes} (AAAAMM).

1. Chame panorama_municipio com municipio="{cod}" e mes_ano="{mes}". Ele traz numa resposta só as transferências da União, os totais de Novo Bolsa Família, BPC, Pé-de-Meia e Gás do Povo e os maiores favorecidos de recursos recebidos, com alertas de falha parcial.
2. Se alguma parte falhar ou vier vazia, diga isso e, se fizer sentido, chame a ferramenta da parte (transferencias, beneficios_por_municipio ou recursos_recebidos) para conferir.
3. Responda com: o nome do município, o total transferido e os principais tipos, o valor e a quantidade de beneficiários de cada programa e os cinco maiores favorecidos. Não some os totais das três partes: elas podem se sobrepor.

Os benefícios trazem dados de pessoas: mostre só totais, sem listar beneficiários. {AVISO_FINAL}"""


def roteiro_investigar_licitacao(licitacao: str) -> str:
    texto = (licitacao or "").strip()
    if not texto:
        raise ValueError("Informe o id ou o número do processo da licitação.")
    digitos = fmt.so_digitos(texto) or ""
    if texto.isdigit() and len(digitos) <= 10:
        chamada = f'dossie_licitacao com id={int(digitos)}'
    elif digitos:
        chamada = f'dossie_licitacao com processo="{digitos}"'
    else:
        raise ValueError("Informe o id ou o número do processo da licitação, só com dígitos.")
    return f"""Investigue a licitação "{texto}" no Portal da Transparência, do edital ao empenho.

1. Chame {chamada}. Ele traz numa resposta só os dados da licitação, os itens licitados, os participantes, os contratos relacionados e os empenhos, com totais, alertas descritivos e falha parcial por seção.
2. Se alguma seção falhar, vier vazia ou tiver mais páginas, diga isso; se houver mais páginas, repita com paginas maior antes de apresentar os totais como completos. Se a resolução devolver mais de uma licitação, pergunte qual é antes de seguir.
3. Responda com: objeto e órgão, quantos itens e participantes, quem venceu pelos contratos relacionados, o valor contratado, quanto já foi empenhado e os alertas do dossiê, sempre com o dado que sustenta cada alerta. Valor de contrato não é valor pago.

{AVISO_FINAL}"""


def roteiro_conferir_convenio(identificador: str, tipo: str | None = None) -> str:
    texto = (identificador or "").strip()
    if not texto:
        raise ValueError("Informe o id, o número, o número original ou o processo do convênio.")
    tipo_texto = (tipo or "numero").strip().lower().replace(" ", "_").replace("-", "_")
    if tipo_texto not in ("id", "numero", "numero_original", "processo"):
        raise ValueError("Informe o tipo do identificador: id, numero, numero_original ou processo.")
    if tipo_texto == "id":
        digitos = fmt.so_digitos(texto) or ""
        if not digitos or digitos != texto:
            raise ValueError("Informe o id do convênio só com dígitos.")
        chamada = f"dossie_convenio com id={int(digitos)}"
    else:
        chamada = f'dossie_convenio com {tipo_texto}="{texto}"'
    return f"""Confira o convênio de {tipo_texto} "{texto}" no Portal da Transparência.

1. Chame {chamada}. Ele traz numa resposta só os dados do convênio (concedente, convenente, objeto, situação, vigência e município/UF), os valores (total, repasse, contrapartida e liberado, com o percentual liberado só quando comparável), as emendas relacionadas e a situação do convenente nos cadastros de sanções, com alertas descritivos e falha parcial por seção.
2. Se a resolução devolver mais de um convênio, pergunte qual é (pelo id) antes de seguir; se uma seção falhar, vier vazia ou tiver mais páginas, diga isso, e se houver mais páginas repita com paginas maior antes de apresentar os totais como completos.
3. Responda com: para quem foi, quanto foi liberado do total (percentual só se a ferramenta o trouxer), se está vigente pelas datas, em que situação está, de qual emenda veio quando houver relação localizada e os alertas do dossiê, sempre com o dado que sustenta cada alerta. Valor liberado é transferência registrada, não obra ou serviço entregue; ausência de emenda localizada não prova que o convênio não teve origem parlamentar.

{AVISO_FINAL}"""


def roteiro_comparar_periodos(alvo: str, periodo_inicial: str, periodo_final: str) -> str:
    nome = (alvo or "").strip()
    if not nome:
        raise ValueError("Informe o órgão ou o município a comparar.")
    inicial = (periodo_inicial or "").strip()
    final = (periodo_final or "").strip()
    if not inicial or not final or inicial == final:
        raise ValueError("Informe dois períodos diferentes: dois anos (órgão) ou dois meses (município).")
    return f"""Compare "{nome}" entre {inicial} e {final}, segundo o Portal da Transparência.

1. Se "{nome}" for um município (nome, nome com UF ou código IBGE) e os períodos forem meses, chame comparar_periodos_municipio com municipio="{nome}", mes_inicial="{inicial}" e mes_final="{final}". Ela compara transferências da União e totais de benefícios, só com totais, sem listar beneficiários.
2. Se "{nome}" for um órgão federal e os períodos forem anos, chame buscar_orgao com nome="{nome}" e sistema="siafi" se ainda não tiver o código; se vierem vários órgãos, pergunte qual é antes de seguir. Depois chame comparar_gastos_orgao com o código em orgao_superior (ou orgao, se for entidade vinculada), ano_inicial e ano_final como números.
3. Responda com os valores dos dois períodos e a variação absoluta e percentual de cada indicador, como vieram da ferramenta. Se o percentual vier vazio ou houver alertas (período aberto, falha, página faltante, base zero), diga o motivo e não calcule o percentual por conta própria.

{AVISO_FINAL}"""


def roteiro_emendas_parlamentares(autor: str, ano: str | None = None, destino: str | None = None) -> str:
    nome = (autor or "").strip()
    if not nome:
        raise ValueError("Informe o nome do parlamentar ou da bancada.")
    a = _ano_ou_atual(ano)
    recorte = (destino or "").strip()
    destino_texto = f' e destino "{recorte}"' if recorte else ""
    destino_param = (f', uf_destino="{recorte.upper()}"' if len(recorte) == 2 and recorte.isalpha()
                     else f', municipio_destino="{recorte}"' if recorte else "")
    return f"""Mostre as emendas parlamentares de "{nome}" em {a}{destino_texto}, segundo o Portal da Transparência.

1. Chame panorama_emendas com nome_autor="{nome}", ano={a}{destino_param}. Ela traz os totais por etapa (empenhado, liquidado, pago e restos), o ranking e os convênios, parcerias e documentos relacionados, com alertas de falha parcial.
2. Se houver alertas de mais páginas, repita com paginas maior antes de apresentar os totais como completos. Se uma parte relacionada falhar, diga isso.
3. Responda com: quantas emendas foram lidas, quanto foi empenhado, liquidado e pago em cada etapa, os principais destinos e o que virou convênio ou parceria. A API não devolve o valor indicado da emenda: não apresente o empenhado como valor indicado nem como valor pago.

{AVISO_FINAL}"""


def roteiro_obter_chave_api() -> str:
    return f"""Explique como obter e configurar a chave da API de Dados do Portal da Transparência, em português simples.

1. Chame como_obter_chave e use só o passo a passo que ela devolver.
2. Responda com: o que é a chave (gratuita, pessoal e intransferível), onde obter ({URL_CADASTRO_CHAVE}, com conta gov.br nível prata ou ouro e cadastro do e-mail; a chave chega por e-mail), como configurar no uso local (variável de ambiente PORTAL_TRANSPARENCIA_API_KEY e reiniciar o servidor) e no uso HTTP com chave por usuário (configurar_chave para informar e esquecer_chave para remover), o que funciona sem chave e o que exige chave, e os cuidados (tratar como senha, não publicar em repositórios, issues ou páginas públicas).
3. Nunca peça para a pessoa colar a chave na conversa."""


def roteiro_primeira_pergunta(municipio: str, mes_ano: str | None = None) -> str:
    nome = (municipio or "").strip()
    if len(nome) < 2:
        raise ValueError("Informe o município pelo nome (com a UF, como 'Vitória, ES') ou pelo código IBGE de 7 dígitos.")
    if mes_ano:
        mes = fmt.mes_ano_int(mes_ano, "mes_ano")
        if mes is None:
            raise ValueError("Informe o mês no formato AAAAMM, AAAA-MM ou MM/AAAA.")
        mes_texto = f' e mes_ano="{mes}"'
        periodo = f"o mês {mes} (AAAAMM)"
    else:
        mes_texto = ""
        periodo = "o mês anterior ao atual (padrão da ferramenta, mês já fechado)"
    return f"""Primeira pergunta guiada: mostre o dinheiro federal que chegou a "{nome}" em {periodo}, segundo o Portal da Transparência.

1. Se "{nome}" não for um código IBGE de 7 dígitos, chame buscar_municipio com esse nome (e a UF, se informada) para confirmar o município. Se vierem vários candidatos, pergunte qual é antes de seguir; não escolha um por conta própria.
2. Chame panorama_municipio com municipio="{nome}"{mes_texto}. Ela traz numa resposta só as transferências da União, os totais de Novo Bolsa Família, BPC, Pé-de-Meia e Gás do Povo e os maiores favorecidos de recursos recebidos, com alertas de falha parcial.
3. Se a resposta disser que falta a chave da API, chame como_obter_chave e repasse o passo a passo (cadastro gratuito em {URL_CADASTRO_CHAVE}, com conta gov.br nível prata ou ouro; a chave chega por e-mail e é configurada fora da conversa, no campo protegido da instalação ou na variável PORTAL_TRANSPARENCIA_API_KEY). Nunca peça para a pessoa colar a chave na conversa. Sem a chave, buscar_municipio, listar_endpoints, descrever_endpoint e cobertura_e_metodologia continuam funcionando.
4. Responda declarando, nesta ordem: a fonte (API de Dados do Portal da Transparência, com as consultas do bloco fonte da resposta), o período (o mês de referência que a ferramenta devolver) e os limites (parte que falhou ou veio vazia, páginas não lidas e o fato de as três partes poderem se sobrepor). Depois mostre: o município confirmado, o total transferido e os principais tipos, o valor e a quantidade de beneficiários de cada programa e os cinco maiores favorecidos. Não some os totais das três partes.

Os benefícios trazem dados de pessoas: mostre só totais, sem listar beneficiários. {AVISO_FINAL}"""


def registrar(mcp: MCPServer) -> None:
    mcp.prompt(
        name="investigar_fornecedor",
        title="Investigar fornecedor",
        description="Cadastro, sanções, contratos federais e recursos recebidos de uma empresa pelo CNPJ.",
    )(roteiro_investigar_fornecedor)
    mcp.prompt(
        name="gastos_de_um_orgao",
        title="Gastos de um órgão",
        description="Despesas, maiores fornecedores e cartão de pagamento de um órgão federal num ano.",
    )(roteiro_gastos_de_um_orgao)
    mcp.prompt(
        name="dinheiro_federal_no_municipio",
        title="Dinheiro federal no município",
        description="Transferências da União, benefícios sociais e maiores favorecidos de um município num mês.",
    )(roteiro_dinheiro_federal_no_municipio)
    mcp.prompt(
        name="emendas_parlamentares",
        title="Emendas parlamentares",
        description="Emendas de um parlamentar ou bancada num ano: autor, destino, execução por etapa e relacionados.",
    )(roteiro_emendas_parlamentares)
    mcp.prompt(
        name="investigar_licitacao",
        title="Investigar licitação",
        description="Uma licitação do edital ao empenho: itens, participantes, contratos e empenhos.",
    )(roteiro_investigar_licitacao)
    mcp.prompt(
        name="conferir_convenio",
        title="Conferir convênio",
        description="Um convênio pelo id, número, número original ou processo: valores liberados, vigência, emendas e sanções do convenente.",
    )(roteiro_conferir_convenio)
    mcp.prompt(
        name="obter_chave_api",
        title="Obter a chave da API",
        description="Como obter a chave gratuita da API (gov.br prata ou ouro) e configurá-la no uso local ou no HTTP com chave por usuário.",
    )(roteiro_obter_chave_api)
    mcp.prompt(
        name="primeira_pergunta",
        title="Primeira pergunta guiada",
        description="Comece por aqui: o dinheiro federal num município escolhido por você, com fonte, mês de referência e limites declarados.",
    )(roteiro_primeira_pergunta)
    mcp.prompt(
        name="comparar_periodos",
        title="Comparar períodos",
        description="Variação entre dois anos de um órgão ou dois meses de um município, com os limites da comparação.",
    )(roteiro_comparar_periodos)
