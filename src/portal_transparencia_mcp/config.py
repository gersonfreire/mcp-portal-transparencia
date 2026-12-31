"""Configuração lida de variáveis de ambiente. A chave da API nunca é gravada em disco."""

from __future__ import annotations

import os
from dataclasses import dataclass

ENV_CHAVE = "PORTAL_TRANSPARENCIA_API_KEY"
BASE_URL_PADRAO = "https://api.portaldatransparencia.gov.br"
URL_CADASTRO_CHAVE = "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email"

COMO_OBTER_CHAVE = (
    "A chave da API do Portal da Transparência não está configurada. "
    "Para obter uma chave gratuita: 1) entre em "
    f"{URL_CADASTRO_CHAVE} ; "
    "2) faça login com sua conta gov.br nível prata ou ouro e cadastre o seu e-mail; "
    "3) a chave chega por e-mail. "
    f"No uso local (stdio), defina a variável de ambiente {ENV_CHAVE} com essa chave "
    "no ambiente onde o servidor roda e reinicie o servidor. No uso HTTP com chave "
    "por usuário, use a ferramenta configurar_chave (e esquecer_chave para remover). "
    "Para o passo a passo completo, chame a ferramenta como_obter_chave. "
    "Não cole a chave na conversa."
)


def orientacao_chave() -> dict:
    """Passo a passo para obter e configurar a chave, em português simples.

    Não consulta a API nem pede chave; é o conteúdo da ferramenta
    ``como_obter_chave`` e não traz nenhuma chave real de exemplo.
    """
    return {
        "resumo": (
            "A chave da API de Dados do Portal da Transparência é gratuita, "
            "pessoal e intransferível. Sem ela, as consultas de dados não "
            "trazem números; com ela configurada, todas as ferramentas de "
            "consulta funcionam."
        ),
        "o_que_e": (
            "É a chave gratuita da API de Dados do Portal da Transparência "
            "(CGU). Ela identifica quem consulta, vale só para a pessoa que "
            "a pediu e deve ser tratada como uma senha."
        ),
        "onde_obter": {
            "link": URL_CADASTRO_CHAVE,
            "requisito": "Conta gov.br nível prata ou ouro.",
            "passo_a_passo": [
                f"Acesse {URL_CADASTRO_CHAVE}.",
                "Entre com a sua conta gov.br nível prata ou ouro.",
                "Cadastre o seu e-mail nesse endereço.",
                "A chave chega por e-mail; guarde-a como segredo.",
            ],
        },
        "como_configurar": {
            "uso_local_stdio": {
                "variavel_de_ambiente": ENV_CHAVE,
                "passo_a_passo": [
                    f"Defina a variável de ambiente {ENV_CHAVE} com a chave "
                    "recebida por e-mail, na configuração do cliente MCP ou "
                    "no ambiente onde o servidor roda.",
                    "Reinicie o servidor (ou o cliente MCP) para ele ler a "
                    "variável.",
                    "Faça uma consulta simples para conferir; se a API "
                    "recusar a chave, confira se ela foi copiada sem espaços.",
                ],
            },
            "uso_http_chave_por_usuario": {
                "ferramentas": ["configurar_chave", "esquecer_chave"],
                "passo_a_passo": [
                    "Na conversa, peça para configurar a chave: a ferramenta "
                    "configurar_chave devolve um link de uso único.",
                    "Abra o link no navegador e cole a chave na página do "
                    "servidor, fora da conversa.",
                    "Para remover a chave guardada na sessão, use a "
                    "ferramenta esquecer_chave.",
                    "Essas duas ferramentas só aparecem no modo HTTP com a "
                    "chave por usuário ligada (MCP_CHAVE_POR_USUARIO=1); sem "
                    "elas, quem opera o servidor define a chave na variável "
                    f"{ENV_CHAVE} do próprio servidor.",
                ],
            },
        },
        "sem_chave": {
            "funciona": [
                "como_obter_chave (este passo a passo)",
                "listar_endpoints e descrever_endpoint (o catálogo de consultas)",
                "buscar_municipio (código IBGE pelo nome e UF)",
                "cobertura_e_metodologia (cobertura, método e limitações)",
                "criar_vigia_cidade, listar_vigias_cidade e remover_vigia_cidade "
                "(o vigia local fica num arquivo desta máquina; só conferir_vigias_cidade "
                "consulta a API e exige a chave)",
            ],
            "exige_chave": (
                "Todas as consultas de dados do Portal (despesas, contratos, "
                "licitações, convênios, sanções, emendas, benefícios, "
                "servidores, viagens, cartões e as demais ferramentas de "
                "consulta, incluindo consultar_endpoint e resumir_consulta)."
            ),
        },
        "cuidados": [
            "Trate a chave como senha: ela é pessoal e intransferível.",
            "Não publique a chave em repositórios, issues ou páginas públicas.",
            "Não cole a chave na conversa; no uso local ela vai na variável "
            f"{ENV_CHAVE} e no uso HTTP com chave por usuário ela vai na "
            "página aberta pelo link de configurar_chave.",
            "Se a chave vazar, peça uma nova pelo mesmo cadastro e troque a "
            "configurada.",
        ],
    }


def _float(nome: str, padrao: float) -> float:
    try:
        return float(os.environ.get(nome, padrao))
    except ValueError:
        return padrao


def _int(nome: str, padrao: int) -> int:
    try:
        return int(os.environ.get(nome, padrao))
    except ValueError:
        return padrao


def _ligado(nome: str, padrao: bool = True) -> bool:
    bruto = os.environ.get(nome)
    if bruto is None:
        return padrao
    return bruto.strip().lower() not in ("0", "false", "nao", "não", "no", "off")


@dataclass(frozen=True)
class Config:
    chave: str | None
    base_url: str = BASE_URL_PADRAO
    timeout: float = 60.0
    # Fração dos limites oficiais que o servidor se permite usar (margem de segurança).
    fator_limite: float = 0.9
    max_caracteres: int = 60_000
    max_paginas: int = 20
    # Converte valores em reais escritos como texto ("1.234,56") para número.
    valores_numericos: bool = True
    # Tempo de guarda do cache de respostas, em segundos. None = variável não definida,
    # vale a tabela de classes de cache.py; 0 desliga o cache.
    cache_segundos: int | None = None
    # Pedido de estrela no GitHub, uma vez por sessão, fora do dado e do bloco fonte.
    # PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA=0 desliga.
    pedido_estrela: bool = True

    @classmethod
    def do_ambiente(cls) -> "Config":
        chave = (os.environ.get(ENV_CHAVE) or "").strip() or None
        cache_bruto = os.environ.get("PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS")
        try:
            cache_segundos = None if cache_bruto is None else max(int(cache_bruto), 0)
        except ValueError:
            cache_segundos = None
        return cls(
            chave=chave,
            base_url=os.environ.get("PORTAL_TRANSPARENCIA_BASE_URL", BASE_URL_PADRAO).rstrip("/"),
            timeout=_float("PORTAL_TRANSPARENCIA_TIMEOUT", 60.0),
            fator_limite=min(max(_float("PORTAL_TRANSPARENCIA_FATOR_LIMITE", 0.9), 0.1), 1.0),
            max_caracteres=max(_int("PORTAL_TRANSPARENCIA_MAX_CARACTERES", 60_000), 5_000),
            max_paginas=max(_int("PORTAL_TRANSPARENCIA_MAX_PAGINAS", 20), 1),
            valores_numericos=_ligado("PORTAL_TRANSPARENCIA_VALORES_NUMERICOS"),
            cache_segundos=cache_segundos,
            pedido_estrela=_ligado("PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA"),
        )
