"""Compara o catálogo do servidor com a especificação OpenAPI oficial do Portal da Transparência.

Uso:
    python scripts/conferir_catalogo.py ESPEC.json [CATALOGO.json] [--saida RELATORIO.md]

ESPEC.json é o arquivo baixado de https://api.portaldatransparencia.gov.br/v3/api-docs.
Sai com código 1 quando há diferença, para o GitHub Actions marcar a verificação.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PADRAO_CATALOGO = Path(__file__).resolve().parents[1] / "src" / "portal_transparencia_mcp" / "catalog.json"


def ler_espec(espec: dict[str, Any]) -> dict[str, dict[str, bool]]:
    """Devolve {caminho: {parametro: obrigatorio}} das consultas GET da especificação."""
    saida: dict[str, dict[str, bool]] = {}
    for caminho, operacoes in (espec.get("paths") or {}).items():
        get = (operacoes or {}).get("get")
        if not isinstance(get, dict) or not caminho.startswith("/api-de-dados/"):
            continue
        saida[caminho] = {p["name"]: bool(p.get("required")) for p in get.get("parameters", []) if "name" in p}
    return saida


def ler_catalogo(catalogo: dict[str, Any]) -> dict[str, dict[str, bool]]:
    return {e["path"]: {p["name"]: bool(p.get("required")) for p in e.get("params", [])}
            for e in catalogo.get("endpoints", [])}


def comparar(oficial: dict[str, dict[str, bool]], nosso: dict[str, dict[str, bool]]) -> dict[str, Any]:
    novos = sorted(set(oficial) - set(nosso))
    removidos = sorted(set(nosso) - set(oficial))
    alterados = []
    for caminho in sorted(set(oficial) & set(nosso)):
        o, n = oficial[caminho], nosso[caminho]
        dif = {
            "parametros_novos": sorted(set(o) - set(n)),
            "parametros_removidos": sorted(set(n) - set(o)),
            "obrigatoriedade_mudou": sorted(p for p in set(o) & set(n) if o[p] != n[p]),
        }
        if any(dif.values()):
            alterados.append({"caminho": caminho, **dif})
    return {"novos": novos, "removidos": removidos, "alterados": alterados,
            "iguais": not (novos or removidos or alterados),
            "total_oficial": len(oficial), "total_catalogo": len(nosso)}


def relatorio(r: dict[str, Any]) -> str:
    linhas = ["# Conferência do catálogo com a API oficial", "",
              f"Consultas GET na especificação oficial: {r['total_oficial']}. No catálogo: {r['total_catalogo']}.", ""]
    if r["iguais"]:
        return "\n".join(linhas + ["Nenhuma diferença encontrada.", ""])
    if r["novos"]:
        linhas += ["## Consultas novas na API (faltam no catálogo)", ""] + [f"- `{c}`" for c in r["novos"]] + [""]
    if r["removidos"]:
        linhas += ["## Consultas que sumiram da API (ainda no catálogo)", ""] + [f"- `{c}`" for c in r["removidos"]] + [""]
    if r["alterados"]:
        linhas += ["## Parâmetros que mudaram", ""]
        for a in r["alterados"]:
            partes = []
            if a["parametros_novos"]:
                partes.append("novos: " + ", ".join(f"`{p}`" for p in a["parametros_novos"]))
            if a["parametros_removidos"]:
                partes.append("removidos: " + ", ".join(f"`{p}`" for p in a["parametros_removidos"]))
            if a["obrigatoriedade_mudou"]:
                partes.append("obrigatoriedade mudou: " + ", ".join(f"`{p}`" for p in a["obrigatoriedade_mudou"]))
            linhas.append(f"- `{a['caminho']}`: " + "; ".join(partes))
        linhas.append("")
    linhas += ["Atualize `src/portal_transparencia_mcp/catalog.json` (veja `scripts/gerar_catalogo.py`) e as "
               "ferramentas dedicadas que usam essas consultas.", ""]
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("espec")
    a.add_argument("catalogo", nargs="?", default=str(PADRAO_CATALOGO))
    a.add_argument("--saida", help="Grava o relatório em Markdown neste arquivo.")
    args = a.parse_args(argv)
    try:
        espec = json.loads(Path(args.espec).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Não consegui ler a especificação oficial: {exc}", file=sys.stderr)
        return 2
    oficial = ler_espec(espec)
    if not oficial:
        print("A especificação não trouxe nenhuma consulta /api-de-dados. O formato mudou?", file=sys.stderr)
        return 2
    r = comparar(oficial, ler_catalogo(json.loads(Path(args.catalogo).read_text(encoding="utf-8"))))
    texto = relatorio(r)
    print(texto)
    if args.saida:
        Path(args.saida).write_text(texto, encoding="utf-8")
    return 0 if r["iguais"] else 1


if __name__ == "__main__":
    sys.exit(main())
