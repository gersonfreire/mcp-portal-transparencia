"""Vigia local de novidades da cidade: acompanhamento sem conta nem servidor.

As vigias ficam num arquivo JSON na máquina de quem usa (padrão
``dados/vigias-cidade.json``, configurável por
``PORTAL_TRANSPARENCIA_VIGIAS_CIDADE`` ou pelo parâmetro ``arquivo_vigias``
das ferramentas): apagar o arquivo apaga todas, e nenhum dado de vigia sai
da máquina além das consultas à API oficial do Portal da Transparência.
Não há alerta automático, notificação em segundo plano, conta ou
sincronização: a conferência acontece quando a pessoa pergunta, e a
resposta diz só o que mudou desde a última leitura guardada. A chave da
API nunca é gravada no arquivo de vigias.

A fonte é mensal, com defasagem: o mês mais recente disponível costuma ser
o mês anterior ou um mês ainda mais antigo, e toda resposta declara isso.
Variação mensal descreve os registros lidos; não prova irregularidade,
causa nem tendência. Transferências e benefícios nunca são somados entre
si; beneficiários são somados dentro de cada programa, e uma mesma pessoa
pode estar em mais de um programa.
"""

from __future__ import annotations

import json
import math
import os
import unicodedata
import uuid
from pathlib import Path
from typing import Any

ENV_VIGIAS_CIDADE = "PORTAL_TRANSPARENCIA_VIGIAS_CIDADE"
DESTINO_PADRAO = Path("dados/vigias-cidade.json")

PROGRAMAS_VIGIA = ("novo-bolsa-familia", "bpc", "pe-de-meia", "gas-do-povo")

_ALIASES_PROGRAMAS = {
    "novo bolsa familia": "novo-bolsa-familia",
    "novo-bolsa-familia": "novo-bolsa-familia",
    "bolsa familia": "novo-bolsa-familia",
    "bolsa-familia": "novo-bolsa-familia",
    "bpc": "bpc",
    "beneficio de prestacao continuada": "bpc",
    "pe de meia": "pe-de-meia",
    "pe-de-meia": "pe-de-meia",
    "gas do povo": "gas-do-povo",
    "gas-do-povo": "gas-do-povo",
}

DEFASAGEM_FONTE = (
    "A fonte é mensal e tem defasagem: o mês conferido é o mais recente com "
    "dados localizados na API no momento da conferência (ou o mês informado), "
    "não o mês corrente; não é tempo real."
)

OBSERVACAO = (
    "Vigia local: as vigias e a última leitura ficam num arquivo JSON desta "
    "máquina, sem conta, sem cadastro e sem alerta automático em segundo "
    "plano. Nada sai daqui além das consultas à API oficial do Portal da "
    "Transparência, e a chave da API nunca é gravada no arquivo. Apagar o "
    "arquivo de vigias apaga todas. " + DEFASAGEM_FONTE
)

LIMITACOES = [
    "Variação mensal descreve o que a API devolveu nos registros lidos; não prova "
    "irregularidade, causa nem tendência, e pode refletir calendário de pagamento, "
    "revisão de valores ou mudança de metodologia que a API não sinaliza.",
    "Transferências e benefícios podem se sobrepor e nunca são somados entre si; "
    "beneficiários são somados dentro de cada programa e uma mesma pessoa pode "
    "estar em mais de um programa.",
    "Seção vazia ou indisponível é declarada como tal, nunca como zero nem como "
    "estabilidade; percentual é omitido com base zero, negativa ou parcial.",
    "Totais por grupo cobrem os registros lidos das páginas pedidas; com mais "
    "páginas por ler, a comparação é parcial e vem declarada.",
    DEFASAGEM_FONTE,
    "O vigia foi desenhado para o uso local (stdio), com o arquivo na máquina de cada "
    "pessoa; no modo HTTP o arquivo fica no servidor de quem opera, compartilhado "
    "entre sessões, e o caminho só vem da configuração de quem opera.",
]


class ErroVigiaCidade(Exception):
    """Erro de vigia com mensagem pronta para a pessoa."""


def normalizar(texto: Any) -> str:
    bruto = unicodedata.normalize("NFKD", str(texto or ""))
    sem_acento = "".join(c for c in bruto if not unicodedata.combining(c))
    return " ".join(sem_acento.lower().replace("-", " ").split())


def resolver_caminho(arquivo_vigias: str | Path | None) -> Path:
    if arquivo_vigias:
        return Path(arquivo_vigias).expanduser()
    do_ambiente = os.environ.get(ENV_VIGIAS_CIDADE, "").strip()
    return Path(do_ambiente).expanduser() if do_ambiente else DESTINO_PADRAO


def normalizar_programas(programas: list[str] | None) -> list[str] | None:
    """None = todos os programas; lista vazia = nenhum (recorte só de transferências)."""
    if programas is None:
        return None
    saida: list[str] = []
    for programa in programas:
        chave = normalizar(programa)
        canonico = _ALIASES_PROGRAMAS.get(chave) or _ALIASES_PROGRAMAS.get(
            chave.replace(" ", "-"))
        if canonico is None:
            raise ErroVigiaCidade(
                f"Programa desconhecido: {programa!r}. Use um de: "
                + ", ".join(PROGRAMAS_VIGIA)
                + " (nomes como 'Novo Bolsa Família' e 'Pé-de-Meia' também valem).")
        if canonico not in saida:
            saida.append(canonico)
    return saida


def normalizar_grupos(grupos: list[str] | None) -> list[str] | None:
    """None = todos os grupos; lista vazia = nenhum (recorte só de benefícios)."""
    if grupos is None:
        return None
    saida: list[str] = []
    for grupo in grupos:
        nome = " ".join(str(grupo or "").split())
        if not nome:
            raise ErroVigiaCidade("Grupo de transferência vazio no recorte da vigia.")
        if normalizar(nome) not in {normalizar(g) for g in saida}:
            saida.append(nome)
    return saida


def validar_limiar(valor: float | None, nome: str) -> float | None:
    if valor is None:
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ErroVigiaCidade(f"Limiar {nome} inválido: {valor!r}. Informe um número positivo.")
    if not math.isfinite(numero) or numero <= 0:
        raise ErroVigiaCidade(
            f"Limiar {nome} fora da faixa: {valor!r}. Informe um número positivo, "
            "ou omita o limiar para usar o critério padrão.")
    return numero


def _numero(valor: Any) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) \
        and math.isfinite(float(valor))


def _mes_valido(mes: Any) -> bool:
    return isinstance(mes, int) and not isinstance(mes, bool) \
        and 1900 <= mes // 100 <= 2100 and 1 <= mes % 100 <= 12


def _validar_leitura(leitura: Any) -> str | None:
    """Motivo de a leitura guardada ser inválida, ou None se estiver íntegra."""
    if leitura is None:
        return None
    if not isinstance(leitura, dict) or not _mes_valido(leitura.get("mes_ano")):
        return "última leitura sem mês válido"
    secoes = leitura.get("secoes")
    if not isinstance(secoes, dict):
        return "última leitura sem seções"
    for chave, secao in secoes.items():
        if not isinstance(secao, dict) or secao.get("estado") not in ("ok", "vazia", "erro"):
            return f"seção {chave!r} da última leitura em formato inesperado"
        if secao["estado"] == "ok" and not _mes_valido(secao.get("mes_ano")):
            return f"seção {chave!r} da última leitura sem mês válido"
    return None


def _validar_vigia(item: Any) -> str | None:
    """Motivo de a vigia guardada ser inválida, ou None se estiver íntegra."""
    if not isinstance(item, dict):
        return "vigia que não é um objeto"
    for campo in ("id", "municipio", "recorte", "criada_em"):
        if campo not in item:
            return f"vigia sem o campo {campo!r}"
    municipio = item["municipio"]
    if not isinstance(municipio, dict) \
            or not str(municipio.get("codigo_ibge") or "").isdigit() \
            or len(str(municipio.get("codigo_ibge"))) != 7:
        return "vigia sem código IBGE de 7 dígitos"
    recorte = item["recorte"]
    if not isinstance(recorte, dict):
        return "vigia sem recorte"
    grupos, programas = recorte.get("grupos_transferencia"), recorte.get("programas")
    if grupos is not None and not (isinstance(grupos, list)
                                   and all(isinstance(g, str) for g in grupos)):
        return "grupos de transferência do recorte em formato inesperado"
    if programas is not None and not (isinstance(programas, list)
                                      and all(p in PROGRAMAS_VIGIA for p in programas)):
        return "programas do recorte em formato inesperado"
    if grupos == [] and programas == []:
        return "recorte vazio (sem grupos nem programas)"
    for nome in ("limiar_percentual", "limiar_reais"):
        valor = recorte.get(nome)
        if valor is not None and not (_numero(valor) and float(valor) > 0):
            return f"{nome} guardado fora da faixa"
    return _validar_leitura(item.get("ultima_leitura"))


class ArquivoVigias:
    """Conteúdo lido do arquivo: vigias íntegras e blocos indisponíveis.

    Uma vigia corrompida vira bloco indisponível com motivo e não derruba
    as demais; o registro bruto dela é preservado em qualquer gravação.
    Arquivo inteiro ilegível (JSON quebrado, formato inesperado) também
    vira bloco indisponível, e nesse caso nada é gravado por cima.
    """

    def __init__(self, caminho: Path) -> None:
        self.caminho = caminho
        self.brutas: list[Any] = []
        self.vigias: list[dict[str, Any]] = []
        self.indisponiveis: list[dict[str, Any]] = []
        self.ilegivel: str | None = None
        if not caminho.is_file():
            return
        try:
            conteudo = json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.ilegivel = str(exc)
            return
        if not isinstance(conteudo, dict) or not isinstance(conteudo.get("vigias"), list):
            self.ilegivel = "esperado um objeto com a lista 'vigias'"
            return
        self.brutas = conteudo["vigias"]
        for indice, item in enumerate(self.brutas):
            motivo = _validar_vigia(item)
            if motivo is None:
                self.vigias.append(item)
            else:
                bloco: dict[str, Any] = {
                    "indice_no_arquivo": indice,
                    "estado": "indisponivel",
                    "motivo": (f"Vigia guardada corrompida ou em formato inesperado "
                               f"({motivo}); ela não foi conferida nem alterada, e as "
                               "demais vigias seguem normalmente. Corrija ou apague "
                               "o registro no arquivo para voltar a acompanhá-la."),
                }
                if isinstance(item, dict) and item.get("id"):
                    bloco["vigia_id"] = item["id"]
                self.indisponiveis.append(bloco)

    def bloco_ilegivel(self) -> dict[str, Any]:
        return {
            "estado": "indisponivel",
            "motivo": (f"O arquivo de vigias em {self.caminho} está corrompido ou num "
                       f"formato inesperado ({self.ilegivel}). Nada foi alterado: "
                       "corrija o arquivo ou apague-o para começar do zero (apagar "
                       "o arquivo apaga todas as vigias)."),
            "arquivo_vigias": str(self.caminho),
        }

    def exigir_gravavel(self) -> None:
        if self.ilegivel is not None:
            raise ErroVigiaCidade(self.bloco_ilegivel()["motivo"])

    def gravar(self) -> None:
        """Grava por troca atômica: falha no meio mantém o arquivo anterior."""
        self.exigir_gravavel()
        try:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            temporario = self.caminho.with_name(self.caminho.name + ".tmp")
            temporario.write_text(
                json.dumps({"versao": 1, "vigias": self.brutas},
                           ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
            os.replace(temporario, self.caminho)
        except OSError as exc:
            raise ErroVigiaCidade(
                f"Não foi possível gravar o arquivo de vigias em {self.caminho} ({exc})."
            ) from exc


def ler_arquivo(caminho: Path) -> ArquivoVigias:
    return ArquivoVigias(caminho)


def novo_id(existentes: set[str]) -> str:
    identificador = uuid.uuid4().hex[:12]
    while identificador in existentes:
        identificador = uuid.uuid4().hex[:12]
    return identificador


def vigia_publica(vigia: dict[str, Any]) -> dict[str, Any]:
    """Vigia como aparece nas respostas (sem nenhum dado de chave, por construção)."""
    return {
        "id": vigia["id"],
        "municipio": vigia["municipio"],
        "recorte": vigia["recorte"],
        "criada_em": vigia["criada_em"],
        "ultima_leitura": vigia.get("ultima_leitura"),
    }


def criterio_limiar(recorte: dict[str, Any]) -> str:
    percentual, reais = recorte.get("limiar_percentual"), recorte.get("limiar_reais")
    if percentual is None and reais is None:
        return ("Critério padrão de novidade (sem limiar informado): variação de pelo "
                "menos 5% sobre a leitura anterior e pelo menos R$ 1.000,00 (ou 10 "
                "beneficiários somados); linha que sai de base zero para valor "
                "positivo também é novidade, sem percentual.")
    partes = []
    if percentual is not None:
        partes.append(f"variação percentual de pelo menos {percentual:g}% sobre a "
                      "leitura anterior")
    if reais is not None:
        partes.append(f"variação de pelo menos R$ {reais:,.2f} nos valores em reais"
                      .replace(",", "X").replace(".", ",").replace("X", "."))
    texto = ("Limiar informado na vigia: é novidade a linha com "
             + " ou ".join(partes) + ".")
    if reais is not None and percentual is None:
        texto += (" Beneficiários somados, que não são valor em reais, seguem o "
                  "critério padrão de pelo menos 10.")
    texto += (" Com base zero, negativa ou parcial o percentual é omitido e a "
              "novidade é julgada pela variação absoluta.")
    return texto


def eh_novidade(linha: dict[str, Any], recorte: dict[str, Any]) -> bool:
    """Aplica o limiar da vigia (ou o critério padrão) a uma linha comparada."""
    variacao = linha.get("variacao_absoluta")
    if variacao is None:
        return False
    percentual = linha.get("variacao_percentual")
    limiar_percentual = recorte.get("limiar_percentual")
    limiar_reais = recorte.get("limiar_reais")
    if limiar_percentual is None and limiar_reais is None:
        minimo = 1000.0 if linha["unidade"] == "R$" else 10.0
        return bool(abs(variacao) >= minimo and (
            percentual is not None and abs(percentual) >= 5.0
            or percentual is None and (linha.get("valor_anterior") or 0) <= 0
            and (linha.get("valor_atual") or 0) > 0))
    if limiar_percentual is not None and percentual is not None \
            and abs(percentual) >= limiar_percentual:
        return True
    if linha["unidade"] == "R$" and limiar_reais is not None \
            and abs(variacao) >= limiar_reais:
        return True
    if percentual is None and (linha.get("valor_anterior") or 0) <= 0 \
            and (linha.get("valor_atual") or 0) > 0:
        # Sem percentual calculável, só o limiar em reais julga valor em reais;
        # sem limiar em reais, sair do zero é novidade declarada, sem percentual.
        if linha["unidade"] != "R$" or limiar_reais is None:
            return True
    if linha["unidade"] != "R$" and limiar_percentual is None \
            and abs(variacao) >= 10.0:
        return True
    return False
