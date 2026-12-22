"""Valida uma amostra representativa contra a API real e gera um relatório público.

Uso:
    PORTAL_TRANSPARENCIA_API_KEY=... python scripts/validar_api_real.py

Por padrão, grava ``docs/validacao-api-real.md`` e ``docs/validacao-api-real.json``.
O relatório traz somente contagens, classificações, latências e parâmetros públicos da
amostra. Ele não grava a chave, cabeçalhos, respostas completas nem dados pessoais.

Para gerar apenas a metodologia, sem chamar a API:
    python scripts/validar_api_real.py --somente-metodologia
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import hashlib
import json
import math
import os
import re
import statistics
import sys
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[1]
SRC = RAIZ / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

try:  # o SDK mcp 2.x traz o httpx2; o httpx clássico também serve
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx  # type: ignore[no-redef]

from portal_transparencia_mcp import __version__, catalogo, server, valores
from portal_transparencia_mcp.cliente import PortalCliente
from portal_transparencia_mcp.config import BASE_URL_PADRAO, ENV_CHAVE, Config
from portal_transparencia_mcp.ratelimit import LIMITE_DIURNO, LIMITE_NOTURNO, LIMITE_RESTRITAS

FUSO_BRASILIA = ZoneInfo("America/Sao_Paulo")
CNPJ_PUBLICO_EXEMPLO = "00000000000191"  # Banco do Brasil; já usado nos testes api_real.
MAXIMO_CASOS_PLANEJADOS = 30


@dataclass(frozen=True)
class Caso:
    """Uma chamada de ferramenta da amostra.

    Cada caso foi desenhado para fazer uma requisição HTTP. Novas tentativas do cliente
    em falhas passageiras são contadas separadamente no relatório.
    """

    id: str
    grupo: str
    descricao: str
    ferramenta: str
    argumentos: dict[str, Any]
    endpoint: str
    minimo_itens: int = 1
    campos_esperados: tuple[str, ...] = ()
    verificar_valores: bool = False
    restrito: bool = False
    novo_no_catalogo: bool = False

    def parametros_publicos(self) -> dict[str, Any]:
        if self.ferramenta == "consultar_endpoint":
            return dict(self.argumentos.get("parametros") or {})
        return dict(self.argumentos)


def amostra() -> tuple[Caso, ...]:
    """Amostra fixa, com parâmetros públicos e períodos fechados.

    Não usa CPF, NIS nem outro identificador de pessoa física. O único documento é o
    CNPJ público já usado como exemplo nos testes contra a API real.
    """
    contratos = {
        "codigo_orgao": "36000",  # Ministério da Saúde (SIAFI)
        "data_inicial": "01/01/2026",
        "data_final": "31/01/2026",
    }
    return (
        Caso(
            "orgaos-dedicada", "Órgãos", "Órgãos SIAFI pela ferramenta dedicada",
            "listar_orgaos", {"sistema": "siafi", "descricao": "saúde", "pagina": 1},
            "/api-de-dados/orgaos-siafi", campos_esperados=("codigo", "descricao"),
        ),
        Caso(
            "orgaos-generica-pagina-1", "Órgãos e paginação", "Órgãos SIAFI, página 1, pela ferramenta genérica",
            "consultar_endpoint",
            {"caminho": "/api-de-dados/orgaos-siafi", "parametros": {"pagina": 1}},
            "/api-de-dados/orgaos-siafi", campos_esperados=("codigo", "descricao"),
        ),
        Caso(
            "orgaos-generica-pagina-2", "Órgãos e paginação", "Órgãos SIAFI, página 2, pela ferramenta genérica",
            "consultar_endpoint",
            {"caminho": "/api-de-dados/orgaos-siafi", "parametros": {"pagina": 2}},
            "/api-de-dados/orgaos-siafi", campos_esperados=("codigo", "descricao"),
        ),
        Caso(
            "despesas-por-orgao", "Despesas", "Despesas do Ministério da Saúde em 2026",
            "despesas_por_orgao", {"ano": 2026, "orgao_superior": "36000", "pagina": 1},
            "/api-de-dados/despesas/por-orgao", verificar_valores=True,
        ),
        Caso(
            "contratos-pagina-1", "Contratos e paginação", "Contratos do Ministério da Saúde, página 1",
            "listar_contratos", {**contratos, "pagina": 1},
            "/api-de-dados/contratos", verificar_valores=True,
        ),
        Caso(
            "contratos-pagina-2", "Contratos e paginação", "Contratos do Ministério da Saúde, página 2",
            "listar_contratos", {**contratos, "pagina": 2},
            "/api-de-dados/contratos", verificar_valores=True,
        ),
        Caso(
            "contratos-fornecedor", "Contratos", "Contratos de um fornecedor público conhecido",
            "contratos_do_fornecedor", {"cpf_cnpj": CNPJ_PUBLICO_EXEMPLO, "pagina": 1},
            "/api-de-dados/contratos/cpf-cnpj", verificar_valores=True,
        ),
        Caso(
            "licitacoes", "Licitações", "Licitações do Ministério da Saúde em janeiro de 2026",
            "listar_licitacoes",
            {"codigo_orgao": "36000", "data_inicial": "01/01/2026", "data_final": "31/01/2026", "pagina": 1},
            "/api-de-dados/licitacoes",
        ),
        Caso(
            "licitacoes-modalidades", "Licitações", "Modalidades de licitação pela ferramenta genérica",
            "consultar_endpoint", {"caminho": "/api-de-dados/licitacoes/modalidades", "parametros": {}},
            "/api-de-dados/licitacoes/modalidades",
        ),
        Caso(
            "convenios", "Convênios", "Convênios no Espírito Santo em um dia fechado",
            "listar_convenios",
            {"data_inicial": "02/01/2026", "data_final": "02/01/2026", "uf": "ES", "pagina": 1},
            "/api-de-dados/convenios", minimo_itens=0, verificar_valores=True,
        ),
        Caso(
            "transferencias", "Despesas", "Transferências da União para Vitória-ES em outubro de 2026",
            "transferencias", {"mes_ano": "202610", "codigo_ibge": "3205309", "pagina": 1},
            "/api-de-dados/despesas/transferencias", verificar_valores=True,
        ),
        Caso(
            "recursos-recebidos", "Despesas", "Recursos recebidos por um favorecido público conhecido",
            "recursos_recebidos",
            {"mes_inicio": "01/2026", "mes_fim": "10/2026", "codigo_favorecido": CNPJ_PUBLICO_EXEMPLO, "pagina": 1},
            "/api-de-dados/despesas/recursos-recebidos", minimo_itens=0, verificar_valores=True,
        ),
        Caso(
            "emendas", "Emendas", "Emendas parlamentares de 2026",
            "listar_emendas", {"ano": 2026, "pagina": 1},
            "/api-de-dados/emendas", verificar_valores=True,
        ),
        Caso(
            "emendas-convenios", "Emendas", "Relação entre emendas e convênios (consulta nova)",
            "consultar_endpoint",
            {"caminho": "/api-de-dados/emendas/convenios", "parametros": {"pagina": 1}},
            "/api-de-dados/emendas/convenios", verificar_valores=True, novo_no_catalogo=True,
        ),
        Caso(
            "emendas-parcerias", "Emendas", "Parcerias de emendas parlamentares (consulta nova)",
            "consultar_endpoint",
            {"caminho": "/api-de-dados/emendas/parcerias", "parametros": {"pagina": 1}},
            "/api-de-dados/emendas/parcerias", verificar_valores=True, novo_no_catalogo=True,
        ),
        Caso(
            "emendas-plano-trabalho", "Emendas", "Planos de trabalho das parcerias de emendas (consulta nova)",
            "consultar_endpoint",
            {"caminho": "/api-de-dados/emendas/parcerias/plano-de-trabalho", "parametros": {"pagina": 1}},
            "/api-de-dados/emendas/parcerias/plano-de-trabalho", minimo_itens=0,
            verificar_valores=True, novo_no_catalogo=True,
        ),
        Caso(
            "novo-bolsa-familia", "Benefícios", "Novo Bolsa Família em Brasília-DF, outubro de 2026",
            "beneficios_por_municipio",
            {"programa": "novo-bolsa-familia", "mes_ano": "202610", "codigo_ibge": "5300108"},
            "/api-de-dados/novo-bolsa-familia-por-municipio", verificar_valores=True,
        ),
        Caso(
            "auxilio-reconstrucao", "Benefícios", "Auxílio Reconstrução em Porto Alegre-RS, junho de 2024 (consulta nova)",
            "beneficios_por_municipio",
            {"programa": "auxilio-reconstrucao", "mes_ano": "202406", "codigo_ibge": "4314902"},
            "/api-de-dados/auxilio-reconstrucao-por-municipio", minimo_itens=0,
            verificar_valores=True, novo_no_catalogo=True,
        ),
        Caso(
            "auxilio-brasil-disponibilizado", "Benefícios",
            "Auxílio Brasil disponibilizado em Vitória-ES, novembro de 2022 (consulta nova)",
            "consultar_endpoint",
            {
                "caminho": "/api-de-dados/auxilio-brasil-disponibilizado-beneficiario-por-municipio",
                "parametros": {"mesAno": 202211, "codigoIbge": "3205309", "pagina": 1},
            },
            "/api-de-dados/auxilio-brasil-disponibilizado-beneficiario-por-municipio",
            minimo_itens=0, verificar_valores=True, novo_no_catalogo=True,
        ),
        Caso(
            "bpc", "Benefícios", "BPC em Brasília-DF, outubro de 2026",
            "beneficios_por_municipio",
            {"programa": "bpc", "mes_ano": "202610", "codigo_ibge": "5300108"},
            "/api-de-dados/bpc-por-municipio", verificar_valores=True,
        ),
        Caso(
            "servidores-por-orgao", "Servidores", "Servidores civis agregados por órgão",
            "consultar_endpoint",
            {"caminho": "/api-de-dados/servidores/por-orgao", "parametros": {"tipoServidor": 1, "pagina": 1}},
            "/api-de-dados/servidores/por-orgao",
        ),
        Caso(
            "viagens", "Viagens", "Viagens do Ministério da Saúde em janeiro de 2026",
            "listar_viagens",
            {
                "codigo_orgao": "36000", "data_ida_de": "01/01/2026", "data_ida_ate": "31/01/2026",
                "data_retorno_de": "01/01/2026", "data_retorno_ate": "31/01/2026", "pagina": 1,
            },
            "/api-de-dados/viagens", minimo_itens=0, verificar_valores=True,
        ),
        Caso(
            "cartoes", "Cartões de pagamento", "Cartões de pagamento do Ministério da Saúde, extrato de janeiro de 2026",
            "gastos_cartao_pagamento",
            {"mes_extrato_inicio": "01/2026", "mes_extrato_fim": "01/2026", "codigo_orgao": "36000", "pagina": 1},
            "/api-de-dados/cartoes", minimo_itens=0, verificar_valores=True,
        ),
        Caso(
            "sancoes-ceis", "Sanções", "Registros do CEIS",
            "listar_sancoes", {"cadastro": "ceis", "pagina": 1},
            "/api-de-dados/ceis",
        ),
        Caso(
            "pessoa-juridica", "Pessoas jurídicas", "Cadastro de uma pessoa jurídica pública conhecida",
            "consultar_pessoa_juridica", {"cnpj": CNPJ_PUBLICO_EXEMPLO},
            "/api-de-dados/pessoa-juridica",
        ),
        Caso(
            "despesas-favorecido-restrita", "Despesas restritas",
            "Documentos de pagamento de um favorecido público conhecido (API restrita)",
            "despesas_por_favorecido",
            {"codigo_pessoa": CNPJ_PUBLICO_EXEMPLO, "ano": 2026, "fase": 3, "pagina": 1},
            "/api-de-dados/despesas/documentos-por-favorecido",
            minimo_itens=0, verificar_valores=True, restrito=True,
        ),
    )


@dataclass
class TentativaHttp:
    caminho: str
    status: int | None
    latencia_ms: float
    erro_tipo: str | None = None

    def como_dict(self) -> dict[str, Any]:
        return {
            "caminho": self.caminho,
            "status_http": self.status,
            "latencia_ms": round(self.latencia_ms, 1),
            "erro_tipo": self.erro_tipo,
        }


class TransporteGravador(httpx.AsyncBaseTransport):
    """Registra status e latência de cada tentativa, sem guardar cabeçalhos nem corpo."""

    def __init__(self, interno: Any, tentativas: list[TentativaHttp] | None = None) -> None:
        self._interno = interno
        self.tentativas = tentativas if tentativas is not None else []

    async def handle_async_request(self, request: Any) -> Any:
        inicio = time.perf_counter()
        try:
            resposta = await self._interno.handle_async_request(request)
            # Lê o corpo para a latência incluir a transferência da resposta. O cliente
            # continua conseguindo acessar o conteúdo já lido.
            await resposta.aread()
        except Exception as exc:
            self.tentativas.append(TentativaHttp(
                caminho=request.url.path,
                status=None,
                latencia_ms=(time.perf_counter() - inicio) * 1000,
                erro_tipo=type(exc).__name__,
            ))
            raise
        self.tentativas.append(TentativaHttp(
            caminho=request.url.path,
            status=resposta.status_code,
            latencia_ms=(time.perf_counter() - inicio) * 1000,
        ))
        return resposta

    async def aclose(self) -> None:
        fechar = getattr(self._interno, "aclose", None)
        if fechar is not None:
            await fechar()


@dataclass
class ResultadoCaso:
    caso: Caso
    resultado: str
    latencia_ms: float
    tentativas: list[TentativaHttp]
    quantidade_itens: int | None = None
    campos_primeiro_item: list[str] = field(default_factory=list)
    valores_numericos: int = 0
    valores_texto: int = 0
    problemas_formato: list[str] = field(default_factory=list)
    erro: str | None = None
    # Só em memória, para conferir se páginas distintas trazem registros distintos.
    _assinaturas: tuple[str, ...] = field(default_factory=tuple, repr=False)

    @property
    def status_http(self) -> int | None:
        return self.tentativas[-1].status if self.tentativas else None

    def como_dict(self) -> dict[str, Any]:
        return {
            "id": self.caso.id,
            "grupo": self.caso.grupo,
            "descricao": self.caso.descricao,
            "ferramenta": self.caso.ferramenta,
            "endpoint": self.caso.endpoint,
            "parametros": self.caso.parametros_publicos(),
            "restrito": self.caso.restrito,
            "novo_no_catalogo": self.caso.novo_no_catalogo,
            "resultado": self.resultado,
            "status_http": self.status_http,
            "tentativas_http": [t.como_dict() for t in self.tentativas],
            "latencia_ferramenta_ms": round(self.latencia_ms, 1),
            "quantidade_itens": self.quantidade_itens,
            "campos_primeiro_item": self.campos_primeiro_item,
            "valores_em_reais_numericos": self.valores_numericos,
            "valores_em_reais_texto": self.valores_texto,
            "problemas_formato": self.problemas_formato,
            "erro": self.erro,
        }


def _extrair_itens(resultado: Any) -> list[Any] | None:
    if isinstance(resultado, list):
        return resultado
    if not isinstance(resultado, dict):
        return None
    if isinstance(resultado.get("itens"), list):
        return resultado["itens"]
    dados = resultado.get("dados")
    if isinstance(dados, list):
        return dados
    if isinstance(dados, dict):
        return [dados]
    if isinstance(resultado.get("orgaos"), list):
        return resultado["orgaos"]
    return None


def _contar_valores(obj: Any) -> tuple[int, int]:
    """Conta campos de dinheiro numéricos e campos de dinheiro ainda em texto monetário."""
    numericos = 0
    texto = 0
    if isinstance(obj, dict):
        for chave, valor in obj.items():
            if chave in {"parametros", "totais", "totais_observacao"}:
                continue
            if valores.eh_campo_dinheiro(str(chave)):
                if isinstance(valor, (int, float)) and not isinstance(valor, bool):
                    numericos += 1
                elif isinstance(valor, str) and valores.texto_para_numero(valor) is not None:
                    texto += 1
            n, t = _contar_valores(valor)
            numericos += n
            texto += t
    elif isinstance(obj, list):
        for item in obj:
            n, t = _contar_valores(item)
            numericos += n
            texto += t
    return numericos, texto


def _assinaturas(itens: list[Any]) -> tuple[str, ...]:
    assinaturas = []
    for item in itens:
        bruto = json.dumps(item, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
        assinaturas.append(hashlib.sha256(bruto).hexdigest()[:16])
    return tuple(assinaturas)


def _pagina_esperada(caso: Caso) -> int | None:
    if caso.ferramenta == "consultar_endpoint":
        pagina = (caso.argumentos.get("parametros") or {}).get("pagina")
    else:
        pagina = caso.argumentos.get("pagina")
    return int(pagina) if isinstance(pagina, int) else None


def _conferir_formato(caso: Caso, resultado: Any, itens: list[Any] | None) -> tuple[list[str], int, int]:
    problemas: list[str] = []
    if not isinstance(resultado, dict):
        return ["a ferramenta não devolveu um objeto"], 0, 0
    endpoint = resultado.get("endpoint")
    if endpoint is not None and endpoint != caso.endpoint:
        problemas.append(f"endpoint devolvido diferente do esperado ({endpoint})")
    if itens is None:
        problemas.append("a resposta não trouxe uma lista de itens nem um objeto em dados")
        itens = []
    if itens and not isinstance(itens[0], dict):
        problemas.append("o primeiro item não é um objeto")
    elif itens and caso.campos_esperados:
        faltando = [c for c in caso.campos_esperados if c not in itens[0]]
        if faltando:
            problemas.append("campos ausentes no primeiro item: " + ", ".join(faltando))

    pagina = _pagina_esperada(caso)
    if pagina is not None and "pagina_inicial" in resultado:
        if resultado.get("pagina_inicial") != pagina:
            problemas.append("pagina_inicial diferente da página pedida")
        if resultado.get("paginas_lidas") != 1:
            problemas.append("paginas_lidas diferente de 1")
        quantidade = resultado.get("quantidade")
        if not isinstance(quantidade, int) or quantidade < len(itens):
            problemas.append("quantidade incompatível com os itens devolvidos")
        proxima = resultado.get("proxima_pagina")
        if proxima is not None and not isinstance(proxima, int):
            problemas.append("proxima_pagina não é número nem nula")

    numericos, texto = _contar_valores(resultado)
    if caso.verificar_valores and itens:
        if texto:
            problemas.append(f"{texto} campo(s) de valor em reais continuaram como texto")
        if not numericos:
            problemas.append("nenhum campo de valor em reais numérico foi encontrado")
    return problemas, numericos, texto


def _sanitizar_erro(mensagem: str, segredo: str | None = None) -> str:
    texto = " ".join(str(mensagem).split())
    if segredo:
        texto = texto.replace(segredo, "[chave omitida]")
    texto = re.sub(r"(?i)(chave-api-dados\s*[:=]\s*)\S+", r"\1[omitida]", texto)
    texto = re.sub(r"(?i)(authorization\s*[:=]\s*bearer\s+)\S+", r"\1[omitido]", texto)
    # Não publica sequências que possam ser CPF/NIS vindas de uma mensagem da API.
    texto = re.sub(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", "[número omitido]", texto)
    texto = re.sub(r"\b\d{11}\b", "[número omitido]", texto)
    texto = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[e-mail omitido]", texto)
    return texto[:300]


def classificar_erro(exc: Exception, tentativas: list[TentativaHttp]) -> str:
    mensagem = str(exc)
    tipos = {t.erro_tipo or "" for t in tentativas}
    if any("Timeout" in tipo for tipo in tipos) or "Timeout" in mensagem:
        return "timeout"
    if any(tipo for tipo in tipos) or "Não consegui falar com a API" in mensagem:
        return "erro_transporte"
    if any((t.status or 0) >= 400 for t in tentativas) or re.search(r"HTTP\s+\d{3}", mensagem):
        return "erro_http"
    if "não é JSON" in mensagem:
        return "erro_formato"
    return "erro_ferramenta"


ChamarFerramenta = Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]


async def executar_caso(
    caso: Caso,
    chamar: ChamarFerramenta,
    tentativas: list[TentativaHttp],
    segredo: str | None = None,
) -> ResultadoCaso:
    inicio_tentativas = len(tentativas)
    inicio = time.perf_counter()
    try:
        resultado = await chamar(caso.ferramenta, dict(caso.argumentos))
    except Exception as exc:  # a rodada continua para medir os demais casos
        feitas = tentativas[inicio_tentativas:]
        return ResultadoCaso(
            caso=caso,
            resultado=classificar_erro(exc, feitas),
            latencia_ms=(time.perf_counter() - inicio) * 1000,
            tentativas=feitas,
            erro=_sanitizar_erro(str(exc), segredo),
        )

    feitas = tentativas[inicio_tentativas:]
    itens = _extrair_itens(resultado)
    problemas, numericos, texto = _conferir_formato(caso, resultado, itens)
    quantidade = len(itens) if itens is not None else None
    if problemas:
        classificacao = "erro_formato"
    elif quantidade == 0 and caso.minimo_itens > 0:
        classificacao = "sem_itens"
    elif quantidade == 0:
        classificacao = "sucesso_sem_itens"
    else:
        classificacao = "sucesso"
    campos = sorted(itens[0].keys()) if itens and isinstance(itens[0], dict) else []
    return ResultadoCaso(
        caso=caso,
        resultado=classificacao,
        latencia_ms=(time.perf_counter() - inicio) * 1000,
        tentativas=feitas,
        quantidade_itens=quantidade,
        campos_primeiro_item=campos,
        valores_numericos=numericos,
        valores_texto=texto,
        problemas_formato=problemas,
        _assinaturas=_assinaturas(itens or []),
    )


def _percentil(valores_ordenados: list[float], percentual: float) -> float | None:
    if not valores_ordenados:
        return None
    posicao = max(1, math.ceil(percentual / 100 * len(valores_ordenados)))
    return valores_ordenados[posicao - 1]


def _resumo_latencias(latencias: list[float]) -> dict[str, float | None]:
    ordenadas = sorted(latencias)
    return {
        "minima_ms": round(ordenadas[0], 1) if ordenadas else None,
        "mediana_ms": round(statistics.median(ordenadas), 1) if ordenadas else None,
        "p95_ms": round(_percentil(ordenadas, 95), 1) if ordenadas else None,
        "maxima_ms": round(ordenadas[-1], 1) if ordenadas else None,
    }


def _verificacao_paginas(resultados: dict[str, ResultadoCaso], primeiro: str, segundo: str) -> dict[str, Any]:
    a, b = resultados.get(primeiro), resultados.get(segundo)
    if not a or not b or not a._assinaturas or not b._assinaturas:
        return {"resultado": "inconclusiva", "registros_comuns": None}
    comuns = len(set(a._assinaturas) & set(b._assinaturas))
    return {
        "resultado": "paginas_distintas" if comuns == 0 else "registros_repetidos",
        "registros_comuns": comuns,
    }


def resumir_rodada(
    resultados: list[ResultadoCaso],
    inicio: datetime,
    fim: datetime,
    pausa_segundos: float,
) -> dict[str, Any]:
    por_id = {r.caso.id: r for r in resultados}
    tentativas = [t for r in resultados for t in r.tentativas]
    erros = [r for r in resultados if r.resultado.startswith("erro_") or r.resultado == "timeout"]
    sucessos = [r for r in resultados if r.resultado in {"sucesso", "sucesso_sem_itens"}]
    sucessos_sem_itens = [r for r in resultados if r.resultado == "sucesso_sem_itens"]
    sem_itens = [r for r in resultados if r.resultado == "sem_itens"]
    tentativas_http_erro = [t for t in tentativas if (t.status or 0) >= 400]
    return {
        "inicio": inicio.isoformat(timespec="seconds"),
        "fim": fim.isoformat(timespec="seconds"),
        "duracao_segundos": round((fim - inicio).total_seconds(), 1),
        "versao_pacote": __version__,
        "consultas_no_catalogo": len(catalogo.carregar()),
        "casos_planejados": len(resultados),
        "casos_executados": len(resultados),
        "sucessos": len(sucessos),
        "sucessos_sem_itens": len(sucessos_sem_itens),
        "sem_itens_esperados": len(sem_itens),
        "erros": len(erros),
        "taxa_erro_casos_percentual": round(100 * len(erros) / len(resultados), 1) if resultados else None,
        "tentativas_http": len(tentativas),
        "tentativas_http_com_erro": len(tentativas_http_erro),
        "taxa_erro_tentativas_http_percentual": (
            round(100 * len(tentativas_http_erro) / len(tentativas), 1) if tentativas else None
        ),
        "tentativas_restritas": sum(len(r.tentativas) for r in resultados if r.caso.restrito),
        "pausa_entre_casos_segundos": pausa_segundos,
        "limites_oficiais_por_minuto": {
            "diurno_06h_23h59": LIMITE_DIURNO,
            "noturno_00h_05h59": LIMITE_NOTURNO,
            "apis_restritas": LIMITE_RESTRITAS,
        },
        "latencia_ferramentas": _resumo_latencias([r.latencia_ms for r in resultados]),
        "latencia_tentativas_http": _resumo_latencias([t.latencia_ms for t in tentativas]),
        "verificacoes": {
            "orgaos_paginas_1_e_2": _verificacao_paginas(
                por_id, "orgaos-generica-pagina-1", "orgaos-generica-pagina-2"),
            "contratos_paginas_1_e_2": _verificacao_paginas(
                por_id, "contratos-pagina-1", "contratos-pagina-2"),
            "valores_em_reais_numericos": sum(r.valores_numericos for r in resultados),
            "valores_em_reais_texto": sum(r.valores_texto for r in resultados),
        },
        "casos": [r.como_dict() for r in resultados],
    }


async def executar_amostra(
    chamar: ChamarFerramenta,
    tentativas: list[TentativaHttp],
    pausa_segundos: float = 0.5,
    segredo: str | None = None,
    casos: tuple[Caso, ...] | None = None,
) -> dict[str, Any]:
    casos = casos or amostra()
    inicio = datetime.now(FUSO_BRASILIA)
    resultados: list[ResultadoCaso] = []
    for indice, caso in enumerate(casos):
        if indice and pausa_segundos > 0:
            await asyncio.sleep(pausa_segundos)
        resultados.append(await executar_caso(caso, chamar, tentativas, segredo=segredo))
    fim = datetime.now(FUSO_BRASILIA)
    return resumir_rodada(resultados, inicio, fim, pausa_segundos)


def _fmt_numero(valor: Any, casas: int = 1) -> str:
    if valor is None:
        return "—"
    if isinstance(valor, int):
        return str(valor)
    return f"{float(valor):.{casas}f}".replace(".", ",")


def _fmt_data_hora(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M:%S %Z")


def _tabela_amostra(casos: tuple[Caso, ...]) -> list[str]:
    linhas = [
        "| # | Grupo | Consulta | Ferramenta | Endpoint | Parâmetros públicos |",
        "|---:|---|---|---|---|---|",
    ]
    for indice, caso in enumerate(casos, 1):
        parametros = json.dumps(caso.parametros_publicos(), ensure_ascii=False, sort_keys=True)
        marcadores = []
        if caso.novo_no_catalogo and "consulta nova" not in caso.descricao:
            marcadores.append("nova")
        if caso.restrito:
            marcadores.append("restrita")
        descricao = caso.descricao + (f" ({', '.join(marcadores)})" if marcadores else "")
        linhas.append(
            f"| {indice} | {caso.grupo} | {descricao} | `{caso.ferramenta}` | "
            f"`{caso.endpoint}` | `{parametros}` |"
        )
    return linhas


def _secao_metodologia(casos: tuple[Caso, ...]) -> list[str]:
    return [
        "## Metodologia",
        "",
        f"A amostra tem {len(casos)} casos planejados, executados em sequência, um de cada vez. "
        "Cada caso foi desenhado para fazer uma requisição HTTP; se o cliente repetir uma chamada "
        "por falha passageira, a nova tentativa entra na contagem de tentativas HTTP do relatório.",
        "",
        "A amostra cobre ferramentas dedicadas, a ferramenta genérica `consultar_endpoint`, "
        "paginação (páginas 1 e 2 de órgãos e de contratos), valores em reais como número, "
        "consultas novas do catálogo e uma consulta restrita. Os parâmetros são públicos e de "
        "períodos fechados; não há CPF, NIS nem outro identificador de pessoa física. O único "
        "documento usado é um CNPJ público conhecido, o mesmo dos testes contra a API real.",
        "",
        "Entre um caso e outro há uma pausa configurável (padrão de 0,5 segundo), além do "
        "limitador de requisições do próprio servidor. Os limites publicados pelo Portal e "
        f"registrados no código são {LIMITE_DIURNO} requisições por minuto das 06:00 às 23:59, "
        f"{LIMITE_NOTURNO} por minuto da 00:00 às 05:59 e {LIMITE_RESTRITAS} por minuto nas "
        "APIs restritas, sempre no horário de Brasília. A rodada não tenta medir nem forçar "
        "esses limites; ela apenas fica muito abaixo deles.",
        "",
        "Para cada caso, o script confere se a ferramenta devolveu itens no formato esperado, "
        "se os campos mínimos estão presentes quando eles são conhecidos, se a paginação "
        "informada bate com a página pedida e, nas consultas com dinheiro, se os valores em "
        "reais voltaram como número. O relatório guarda contagens, status HTTP, latências e "
        "classificações. Ele não guarda a chave, cabeçalhos, respostas completas nem dados pessoais. "
        "O tempo limite de cada tentativa HTTP é de 30 segundos; falhas passageiras seguem as "
        "novas tentativas já existentes no cliente. O p95 de latência usa o método do posto "
        "mais próximo (nearest-rank).",
        "",
        "### Amostra",
        "",
        *_tabela_amostra(casos),
        "",
    ]


def _secao_repetir() -> list[str]:
    return [
        "## Como repetir com a própria chave",
        "",
        "É preciso uma chave gratuita da API de Dados, obtida na página de cadastro do Portal "
        "da Transparência. Não cole a chave em conversa, issue ou arquivo do repositório.",
        "",
        "```bash",
        "git clone https://github.com/gersonfreire/mcp-portal-transparencia.git",
        "cd mcp-portal-transparencia",
        "python -m venv .venv",
        ".venv/bin/pip install -e \".[dev]\"",
        "export PORTAL_TRANSPARENCIA_API_KEY=\"sua-chave\"",
        ".venv/bin/python scripts/validar_api_real.py",
        "```",
        "",
        "Por padrão, o script grava `docs/validacao-api-real.md` e "
        "`docs/validacao-api-real.json`. Para gravar em outro lugar, use `--saida` e `--json`. "
        "Se algum caso terminar em erro, o script ainda grava o relatório e sai com código 1, "
        "para a falha não passar despercebida.",
        "",
        "No GitHub, a rotina manual **Validação contra a API real** faz a mesma rodada com o "
        "segredo `PORTAL_TRANSPARENCIA_API_KEY` do repositório e publica o relatório e o JSON "
        "como artefato da execução, sem commitar automaticamente. Ela não roda em pull requests "
        "nem em agenda semanal.",
        "",
    ]


def _secao_limites_da_rodada() -> list[str]:
    return [
        "## O que esta rodada não prova",
        "",
        "- Não valida uma a uma todas as consultas do catálogo; valida a amostra acima.",
        "- Não é teste de carga nem de uso contínuo por várias pessoas ao mesmo tempo.",
        "- Não promete disponibilidade da API nem do servidor.",
        "- Uma consulta sem itens pode significar apenas que os filtros da amostra não "
        "encontraram registros naquele recorte; por isso ela é relatada separadamente dos erros.",
        "- Latências são as observadas nesta rodada, neste ambiente e neste horário; não são "
        "uma média histórica nem uma garantia para outras redes.",
        "",
    ]


def gerar_relatorio(dados: dict[str, Any] | None = None, casos: tuple[Caso, ...] | None = None) -> str:
    casos = casos or amostra()
    linhas = ["# Validação contra a API real", ""]
    if dados is None:
        linhas += [
            "> **Resultados aguardando a primeira rodada registrada.** Este documento traz a "
            "metodologia e a amostra preparadas para a validação. Nenhum resultado contra a "
            "API real é afirmado aqui até uma rodada ser executada e o relatório gerado ser "
            "publicado no lugar desta versão.",
            "",
            *_secao_metodologia(casos),
            "## Resultados",
            "",
            "Aguardando a primeira rodada registrada.",
            "",
            *_secao_repetir(),
            *_secao_limites_da_rodada(),
        ]
        return "\n".join(linhas).rstrip() + "\n"

    lat_ferramentas = dados["latencia_ferramentas"]
    lat_http = dados["latencia_tentativas_http"]
    verificacoes = dados["verificacoes"]
    linhas += [
        f"Rodada executada em {_fmt_data_hora(dados['inicio'])} e concluída em "
        f"{_fmt_data_hora(dados['fim'])}, com a versão {dados['versao_pacote']} do pacote e "
        f"o catálogo de {dados['consultas_no_catalogo']} consultas. Todos os números abaixo "
        "foram medidos ou contados pelo script nesta rodada.",
        "",
        "## Resumo medido",
        "",
        f"- Casos planejados e executados: {dados['casos_executados']}.",
        f"- Sucessos: {dados['sucessos']} (sendo {dados['sucessos_sem_itens']} sem itens em "
        "consultas em que a amostra aceitava lista vazia). Sem itens quando a amostra esperava itens: "
        f"{dados['sem_itens_esperados']}. Erros: {dados['erros']}.",
        f"- Taxa de erro por caso: {_fmt_numero(dados['taxa_erro_casos_percentual'])}%.",
        f"- Tentativas HTTP: {dados['tentativas_http']}, sendo "
        f"{dados['tentativas_http_com_erro']} com status de erro "
        f"({_fmt_numero(dados['taxa_erro_tentativas_http_percentual'])}% das tentativas).",
        f"- Tentativas em consulta restrita: {dados['tentativas_restritas']}.",
        f"- Duração total da rodada: {_fmt_numero(dados['duracao_segundos'])} segundos, "
        f"com pausa de {_fmt_numero(dados['pausa_entre_casos_segundos'])} segundo(s) entre casos.",
        f"- Latência das ferramentas (mínima, mediana, p95 e máxima): "
        f"{_fmt_numero(lat_ferramentas['minima_ms'], 0)} ms, "
        f"{_fmt_numero(lat_ferramentas['mediana_ms'], 0)} ms, "
        f"{_fmt_numero(lat_ferramentas['p95_ms'], 0)} ms e "
        f"{_fmt_numero(lat_ferramentas['maxima_ms'], 0)} ms.",
        f"- Latência das tentativas HTTP (mínima, mediana, p95 e máxima): "
        f"{_fmt_numero(lat_http['minima_ms'], 0)} ms, {_fmt_numero(lat_http['mediana_ms'], 0)} ms, "
        f"{_fmt_numero(lat_http['p95_ms'], 0)} ms e {_fmt_numero(lat_http['maxima_ms'], 0)} ms.",
        "",
        "## Verificações específicas",
        "",
        f"- Órgãos, páginas 1 e 2: {verificacoes['orgaos_paginas_1_e_2']['resultado']}"
        + (f", com {verificacoes['orgaos_paginas_1_e_2']['registros_comuns']} registro(s) em comum."
           if verificacoes['orgaos_paginas_1_e_2']['registros_comuns'] is not None else "."),
        f"- Contratos, páginas 1 e 2: {verificacoes['contratos_paginas_1_e_2']['resultado']}"
        + (f", com {verificacoes['contratos_paginas_1_e_2']['registros_comuns']} registro(s) em comum."
           if verificacoes['contratos_paginas_1_e_2']['registros_comuns'] is not None else "."),
        f"- Campos de valor em reais encontrados como número: "
        f"{verificacoes['valores_em_reais_numericos']}; ainda como texto monetário: "
        f"{verificacoes['valores_em_reais_texto']}.",
        "",
        "## Resultado por caso",
        "",
        "| # | Grupo | Consulta | Ferramenta | Endpoint | Resultado | Itens | HTTP | Tentativas | Latência da ferramenta |",
        "|---:|---|---|---|---|---|---:|---:|---:|---:|",
    ]
    for indice, caso in enumerate(dados["casos"], 1):
        linhas.append(
            f"| {indice} | {caso['grupo']} | {caso['descricao']} | `{caso['ferramenta']}` | "
            f"`{caso['endpoint']}` | {caso['resultado']} | "
            f"{caso['quantidade_itens'] if caso['quantidade_itens'] is not None else '—'} | "
            f"{caso['status_http'] if caso['status_http'] is not None else '—'} | "
            f"{len(caso['tentativas_http'])} | {_fmt_numero(caso['latencia_ferramenta_ms'], 0)} ms |"
        )

    falhas = [c for c in dados["casos"] if c["resultado"] not in {"sucesso", "sucesso_sem_itens"}]
    linhas += ["", "## Falhas e pontos de atenção conhecidos", ""]
    if not falhas:
        linhas.append("Nenhuma falha ou ponto de atenção foi registrado nesta rodada.")
    else:
        for caso in falhas:
            detalhe = caso["erro"] or "; ".join(caso["problemas_formato"])
            if caso["resultado"] == "sem_itens":
                detalhe = detalhe or "a consulta respondeu sem itens para os filtros da amostra"
            linhas.append(
                f"- `{caso['id']}` ({caso['endpoint']}): {caso['resultado']}"
                + (f", HTTP {caso['status_http']}" if caso["status_http"] is not None else "")
                + (f" — {detalhe}" if detalhe else "")
                + "."
            )
    linhas += [
        "",
        *_secao_metodologia(casos),
        *_secao_repetir(),
        *_secao_limites_da_rodada(),
    ]
    return "\n".join(linhas).rstrip() + "\n"


async def _chamar_ferramenta(nome: str, argumentos: dict[str, Any]) -> dict[str, Any]:
    resultado = await server.mcp.call_tool(nome, argumentos)
    if resultado.is_error:
        texto = resultado.content[0].text if resultado.content else "erro sem mensagem"
        raise RuntimeError(texto)
    if resultado.structured_content is not None:
        return resultado.structured_content
    return json.loads(resultado.content[0].text)


async def _rodar(pausa_segundos: float) -> dict[str, Any]:
    ambiente = Config.do_ambiente()
    # Configuração fixa da rodada, para o relatório não depender de ajustes locais do ambiente.
    config = dataclasses.replace(
        ambiente,
        base_url=BASE_URL_PADRAO,
        timeout=30.0,
        fator_limite=0.9,
        max_caracteres=60_000,
        max_paginas=20,
        valores_numericos=True,
    )
    tentativas: list[TentativaHttp] = []
    transporte = TransporteGravador(httpx.AsyncHTTPTransport(), tentativas)
    cliente = PortalCliente(config, transporte=transporte)
    server.definir_cliente(cliente)
    try:
        return await executar_amostra(
            _chamar_ferramenta,
            tentativas,
            pausa_segundos=pausa_segundos,
            segredo=config.chave,
        )
    finally:
        server.definir_cliente(None)
        await cliente.fechar()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Valida uma amostra contra a API real e gera o relatório público.")
    parser.add_argument("--saida", default=str(RAIZ / "docs" / "validacao-api-real.md"),
                        help="Arquivo Markdown do relatório.")
    parser.add_argument("--json", default=str(RAIZ / "docs" / "validacao-api-real.json"),
                        help="Arquivo JSON resumido da rodada.")
    parser.add_argument("--pausa", type=float, default=0.5,
                        help="Pausa em segundos entre casos (padrão: 0.5).")
    parser.add_argument("--somente-metodologia", action="store_true",
                        help="Gera só a metodologia, sem chamar a API e sem gravar JSON.")
    args = parser.parse_args(argv)

    if args.pausa < 0:
        parser.error("--pausa não pode ser negativa")

    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    if args.somente_metodologia:
        saida.write_text(gerar_relatorio(None), encoding="utf-8")
        print(f"Metodologia gravada em {saida}")
        return 0

    if not (os.environ.get(ENV_CHAVE) or "").strip():
        print(f"Defina {ENV_CHAVE} com a sua chave da API de Dados. Não cole a chave em conversa nem em arquivo.",
              file=sys.stderr)
        return 2

    dados = asyncio.run(_rodar(args.pausa))
    saida.write_text(gerar_relatorio(dados), encoding="utf-8")
    destino_json = Path(args.json)
    destino_json.parent.mkdir(parents=True, exist_ok=True)
    destino_json.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Rodada concluída: {dados['sucessos']} sucesso(s), {dados['sem_itens_esperados']} sem itens, "
        f"{dados['erros']} erro(s), {dados['tentativas_http']} tentativa(s) HTTP."
    )
    print(f"Relatório gravado em {saida}")
    print(f"JSON resumido gravado em {destino_json}")
    return 1 if dados["erros"] else 0


if __name__ == "__main__":
    sys.exit(main())
