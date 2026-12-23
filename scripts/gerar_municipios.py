"""Gera src/portal_transparencia_mcp/municipios.json a partir da API de localidades do IBGE.

Rode manualmente quando a lista de municípios mudar:
    python scripts/gerar_municipios.py
O servidor em si não chama essa API; ele lê o arquivo gerado, guardado no pacote.
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import urllib.request

URL = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
DESTINO = pathlib.Path(__file__).resolve().parent.parent / "src" / "portal_transparencia_mcp" / "municipios.json"


def main() -> None:
    pedido = urllib.request.Request(URL, headers={"User-Agent": "mcp-portal-transparencia"})
    with urllib.request.urlopen(pedido, timeout=60) as resposta:
        dados = json.load(resposta)
    municipios = []
    for m in dados:
        # Brasília não tem microrregião; a região imediata cobre todos.
        uf = m["regiao-imediata"]["regiao-intermediaria"]["UF"]
        municipios.append({"codigo_ibge": str(m["id"]), "nome": m["nome"], "uf": uf["sigla"], "estado": uf["nome"]})
    municipios.sort(key=lambda m: (m["uf"], m["nome"]))
    saida = {
        "fonte": "IBGE, API de localidades (servicodados.ibge.gov.br/api/v1/localidades/municipios)",
        "gerado_em": dt.date.today().isoformat(),
        "quantidade": len(municipios),
        "municipios": municipios,
    }
    DESTINO.write_text(json.dumps(saida, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(municipios)} municípios gravados em {DESTINO}")


if __name__ == "__main__":
    main()
