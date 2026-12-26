#!/usr/bin/python3
"""Alvo de fuzzing (Atheris/ClusterFuzzLite) dos conversores puros.

Alimenta texto arbitrário nas funções que leem valores vindos da API e de
quem usa as ferramentas: conversão de reais, remoção de acentos, conversão
de registros, agrupamento e exportação. Nenhuma delas pode quebrar com
entrada estranha — no máximo devolve None ou o texto como veio.
"""

import sys

import atheris

with atheris.instrument_imports():
    from portal_transparencia_mcp import exportacao, valores


def TestOneInput(data: bytes) -> None:
    texto = data.decode("utf-8", errors="ignore")
    valores.texto_para_numero(texto)
    valores.sem_acentos(texto)
    valores.eh_campo_dinheiro(texto)
    registro = {"valor": texto, "nome": texto, "pago": texto}
    convertido = valores.converter([registro, {"aninhado": [registro]}])
    valores.totais(convertido)
    valores.agrupar(convertido, "nome")
    exportacao.para_csv(convertido)
    exportacao.para_markdown(texto, {"valor": texto}, convertido)


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
