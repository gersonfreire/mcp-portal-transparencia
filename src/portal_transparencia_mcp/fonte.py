"""Proveniência complementar: limitações e `cruzamento_sugerido`.

Mesmas convenções dos projetos irmãos (preco-na-bomba-mcp,
escola-da-minha-cidade-mcp e siconfi-mcp): a resposta com município ou
CNPJ traz o identificador estruturado para o cruzamento com os outros
conectores. Nenhum servidor chama o outro: quem cruza é o assistente,
com os conectores instalados lado a lado. O bloco `fonte` da trilha de
auditoria continua em `cliente.montar_fonte`.
"""

from __future__ import annotations

import re
from typing import Any

FONTE_OFICIAL = "API de Dados do Portal da Transparência (CGU)"
URL_FONTE_OFICIAL = "https://portaldatransparencia.gov.br/api-de-dados"

LIMITACOES = [
    "Consulta ao vivo à API da CGU no momento da pergunta; o servidor não "
    "copia nem guarda a base, e o frescor de cada consulta é o da fonte.",
    "Listas vêm em páginas: totais e somas cobrem só os registros lidos, "
    "nunca o total da consulta quando há próxima página.",
    "Empenhado, liquidado e pago são etapas distintas; empenhado não é "
    "pago, e valor de contrato não é valor pago.",
    "A API não devolve o valor indicado das emendas parlamentares; ele "
    "nunca é substituído por outra etapa.",
    "Sanção em cadastro pode já estar encerrada; confira a vigência nos "
    "itens antes de concluir qualquer coisa sobre a pessoa ou empresa.",
    "Convênio: a API informa valores, situação e vigência do instrumento, "
    "mas não prova a execução física do objeto nem o resultado da "
    "prestação de contas; liberação registrada não é obra ou serviço "
    "entregue, o percentual liberado só aparece com numerador e "
    "denominador comparáveis do mesmo registro e ausência de emenda "
    "relacionada localizada não prova que o convênio não teve origem "
    "parlamentar.",
    "Dados públicos incluem dados pessoais (servidores, beneficiários): "
    "use só para a finalidade pedida, sem montar perfis nem republicar "
    "listas com CPF.",
]

PROJETOS_IRMAOS = [
    "preco-na-bomba-mcp",
    "escola-da-minha-cidade-mcp",
    "siconfi-mcp",
]


def _digitos(valor: Any) -> str:
    return re.sub(r"\D", "", str(valor or ""))


def cruzamento_sugerido_municipio(codigo_ibge: Any) -> dict[str, Any] | None:
    """Handoff estruturado para os projetos irmãos, pelo código IBGE.

    Devolve None se o código não tiver 7 dígitos: identificador inválido
    não vira sugestão de cruzamento.
    """
    digitos = _digitos(codigo_ibge)
    if len(digitos) != 7:
        return None
    return {
        "identificador": {"tipo": "codigo_ibge_municipio", "valor": digitos},
        "projetos_irmaos": list(PROJETOS_IRMAOS),
        "consultas_sugeridas": [
            {"projeto": "preco-na-bomba-mcp", "ferramenta": "raio_x_cidade"},
            {"projeto": "escola-da-minha-cidade-mcp",
             "ferramenta": "raio_x_educacao_cidade"},
            {"projeto": "siconfi-mcp", "ferramenta": "panorama_fiscal"},
            {"projeto": "siconfi-mcp",
             "ferramenta": "dinheiro_federal_na_cidade"},
        ],
        "pergunta": (
            "Consultar este município nos conectores irmãos: custo de "
            "abastecer e cozinhar (Preço na Bomba), escolas e IDEB da rede "
            "(Escola da Minha Cidade) e finanças da prefeitura, incluindo "
            "o dinheiro federal que ela declara ter recebido (SICONFI). "
            "Diferença entre o repasse federal daqui e o recebido lá só "
            "vale com recortes comparáveis (natureza, destino, etapa e "
            "período); fora disso, não calcule a diferença."
        ),
    }


def cruzamento_sugerido_cnpj(cnpj: Any) -> dict[str, Any] | None:
    """Handoff estruturado para o Preço na Bomba, pelo CNPJ.

    Só faz sentido se a empresa for posto ou revenda de combustível/GLP:
    não aparecer lá não prova nada sobre ela. CPF nunca gera cruzamento.
    Devolve None se o documento não tiver 14 dígitos.
    """
    digitos = _digitos(cnpj)
    if len(digitos) != 14:
        return None
    return {
        "identificador": {"tipo": "cnpj", "valor": digitos},
        "projeto_irmao": "preco-na-bomba-mcp",
        "consultas_sugeridas": [
            "consultar_posto_cnpj",
            "dossie_posto",
        ],
        "pergunta": (
            "Consultar este CNPJ no conector do Preço na Bomba: se for "
            "posto ou revenda de combustível/GLP, os preços que pratica "
            "na pesquisa semanal da ANP. Se não for posto nem revenda, "
            "não aparecer lá é o esperado e não prova nada."
        ),
    }
