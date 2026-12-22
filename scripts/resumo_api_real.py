"""Resume o resultado dos testes contra a API real para a rotina semanal.

Lê o relatório JUnit gerado pelo pytest e produz:
- um resumo em Markdown (quantos rodaram, passaram, falharam e a duração),
  para o resumo da execução no GitHub Actions;
- uma impressão digital (hash) do conjunto de falhas, para a rotina só
  comentar na issue de alerta quando o conjunto de falhas mudar, sem repetir
  o mesmo alerta toda semana.

Uso:
    python scripts/resumo_api_real.py relatorio-junit.xml \
        --saida resumo.md --impressao impressao.txt
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def ler_junit(caminho: Path) -> dict:
    raiz = ET.parse(caminho).getroot()
    suites = [raiz] if raiz.tag == "testsuite" else list(raiz.iter("testsuite"))
    total = falhas = erros = pulados = 0
    duracao = 0.0
    nomes_falhos: list[str] = []
    for suite in suites:
        total += int(suite.get("tests", 0))
        falhas += int(suite.get("failures", 0))
        erros += int(suite.get("errors", 0))
        pulados += int(suite.get("skipped", 0))
        duracao += float(suite.get("time", 0))
        for caso in suite.iter("testcase"):
            if caso.find("failure") is not None or caso.find("error") is not None:
                nomes_falhos.append(f"{caso.get('classname', '')}::{caso.get('name', '')}")
    passaram = total - falhas - erros - pulados
    return {
        "total": total, "passaram": passaram, "falharam": falhas + erros,
        "pulados": pulados, "duracao": duracao, "nomes_falhos": sorted(nomes_falhos),
    }


def impressao_digital(nomes_falhos: list[str]) -> str:
    """Hash estável do conjunto de falhas; vazio quando nada falhou."""
    if not nomes_falhos:
        return ""
    return hashlib.sha256("\n".join(sorted(nomes_falhos)).encode()).hexdigest()[:16]


def montar_resumo(r: dict) -> str:
    linhas = [
        "## Teste contra a API real",
        "",
        f"- Testes executados: {r['total']}",
        f"- Passaram: {r['passaram']}",
        f"- Falharam: {r['falharam']}",
        f"- Pulados: {r['pulados']}",
        f"- Duração: {r['duracao']:.1f} s",
    ]
    if r["nomes_falhos"]:
        linhas += ["", "Testes que falharam:", ""]
        linhas += [f"- `{nome}`" for nome in r["nomes_falhos"]]
        linhas += ["", f"<!-- impressao-falhas: {impressao_digital(r['nomes_falhos'])} -->"]
    return "\n".join(linhas) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("junit", type=Path)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--impressao", type=Path, required=True)
    args = parser.parse_args(argv)
    resultado = ler_junit(args.junit)
    args.saida.write_text(montar_resumo(resultado), encoding="utf-8")
    args.impressao.write_text(impressao_digital(resultado["nomes_falhos"]), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
