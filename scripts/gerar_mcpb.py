#!/usr/bin/env python3
"""Gera o pacote instalável ``.mcpb`` (issue #132), de forma reproduzível.

O ``.mcpb`` é um zip com ``manifest.json`` na raiz, no formato de pacotes
instaláveis em um clique do Claude Desktop. Este script monta o pacote a
partir do código desta versão — sem embutir chave de API de ninguém:

- ``manifest.json`` gerado aqui (versão lida do ``pyproject.toml``), com o
  campo protegido ``user_config.api_key`` (``sensitive: true``) ligado à
  variável ``PORTAL_TRANSPARENCIA_API_KEY`` e a primeira pergunta guiada
  declarada em ``prompts`` (o roteiro ``primeira_pergunta`` do servidor);
- ``pyproject.toml`` do pacote, com as mesmas dependências do projeto e o
  tipo de servidor ``uv``: o cliente prepara Python e dependências, sem a
  pessoa precisar de Python configurado;
- ``src/portal_transparencia_mcp/`` (o código desta versão) e o lançador
  ``src/server.py``;
- ``LICENSE`` e ``.mcpbignore``.

A geração é determinística: mesmos arquivos de entrada geram o mesmo zip,
byte a byte (ordem fixa, data fixa, compressão fixa), e ao lado do pacote
sai o arquivo ``.sha256`` com a soma de verificação. Este script de
propósito não aceita chave como argumento: chave em linha de comando para
no histórico do terminal e em lista de processos.

Uso:
    python scripts/gerar_mcpb.py                  # dist/mcp-portal-transparencia-<versão>.mcpb
    python scripts/gerar_mcpb.py --destino pasta  # outra pasta de saída
    python scripts/gerar_mcpb.py --conferir dist/mcp-portal-transparencia-<versão>.mcpb
"""

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
NOME = "mcp-portal-transparencia"
VARIAVEL = "PORTAL_TRANSPARENCIA_API_KEY"
URL_CADASTRO_CHAVE = "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email"
# Data fixa nas entradas do zip: é o que torna a geração reproduzível.
DATA_FIXA = (1980, 1, 1, 0, 0, 0)

DEPENDENCIAS = [
    "mcp>=2.3,<3",
    "pydantic>=2.7",
    "pyjwt[crypto]>=2.10.1",
    "tzdata; sys_platform == 'win32'",
]

LANCADOR = '''"""Lançador do pacote .mcpb: sobe o servidor stdio desta versão."""

from portal_transparencia_mcp.server import main

if __name__ == "__main__":
    main()
'''

MCPBIGNORE = """.venv/
server/lib/
server/venv/
__pycache__/
*.pyc
"""


def versao_do_projeto() -> str:
    """Versão declarada no pyproject.toml da raiz (fonte única da versão)."""
    texto = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
    achado = re.search(r'^version\s*=\s*"([^"]+)"', texto, re.MULTILINE)
    if not achado:
        raise SystemExit("versão não encontrada no pyproject.toml")
    return achado.group(1)


def manifest(versao: str) -> dict:
    """Manifest do pacote, no formato .mcpb (manifest_version 0.4, tipo uv)."""
    return {
        "$schema": "https://raw.githubusercontent.com/anthropics/mcpb/main/schemas/mcpb-manifest-v0.4.schema.json",
        "manifest_version": "0.4",
        "name": NOME,
        "display_name": "Portal da Transparência",
        "version": versao,
        "description": "Consulte gastos federais do Portal da Transparência em português: despesas, contratos, emendas, convênios, sanções e o dinheiro federal no seu município.",
        "long_description": (
            "Servidor MCP para a API de Dados do Portal da Transparência do Governo Federal (CGU), "
            "projeto independente e não oficial. Depois de instalar, comece pelo roteiro "
            "**Primeira pergunta guiada**: informe o seu município (nome com UF, como \"Vitória, ES\") "
            "e receba as transferências da União, os totais de benefícios sociais e os maiores "
            "favorecidos do mês anterior, com fonte, período e limites declarados.\n\n"
            "A chave da API é gratuita, pessoal e intransferível: cadastre-se em "
            f"{URL_CADASTRO_CHAVE} com conta gov.br nível prata ou ouro; a chave chega por e-mail "
            "e vai no campo protegido desta instalação — nunca na conversa. Sem a chave o servidor "
            "sobe mesmo assim: buscar município, listar e descrever consultas e a cobertura "
            "continuam funcionando, e as consultas de dados explicam como obter a chave.\n\n"
            "Para remover, desinstale a extensão nas configurações do cliente; para atualizar, "
            "instale o arquivo .mcpb da versão nova por cima. Os caminhos por uvx, Docker e "
            "configuração manual continuam equivalentes; este pacote não é requisito."
        ),
        "author": {"name": "Gerson Freire", "url": "https://github.com/gersonfreire"},
        "repository": {
            "type": "git",
            "url": "https://github.com/gersonfreire/mcp-portal-transparencia.git",
        },
        "homepage": "https://github.com/gersonfreire/mcp-portal-transparencia",
        "documentation": "https://github.com/gersonfreire/mcp-portal-transparencia#readme",
        "support": "https://github.com/gersonfreire/mcp-portal-transparencia/issues",
        "license": "MIT",
        "keywords": ["portal-da-transparencia", "cgu", "dados-abertos", "transparencia", "brazil", "mcp"],
        "server": {
            "type": "uv",
            "entry_point": "src/server.py",
            "mcp_config": {
                "command": "uv",
                "args": ["run", "--directory", "${__dirname}", "python", "src/server.py"],
                "env": {VARIAVEL: "${user_config.api_key}"},
            },
        },
        "user_config": {
            "api_key": {
                "type": "string",
                "title": "Chave da API do Portal da Transparência",
                "description": (
                    "A sua chave gratuita, pessoal e intransferível. Obtenha em "
                    f"{URL_CADASTRO_CHAVE} (conta gov.br nível prata ou ouro; a chave chega por "
                    "e-mail). Trate-a como senha: ela fica guardada pelo cliente neste campo "
                    "protegido e nunca deve ir na conversa. Pode deixar vazio por enquanto: sem "
                    "chave, buscar município e a cobertura funcionam e as consultas de dados "
                    "explicam como obtê-la."
                ),
                "sensitive": True,
                "required": False,
            }
        },
        "prompts": [
            {
                "name": "primeira_pergunta",
                "description": "Primeira pergunta guiada: o dinheiro federal num município escolhido por você, com fonte, mês de referência e limites declarados.",
                "arguments": ["municipio", "mes_ano"],
                "text": "Mostre o dinheiro federal que chegou ao município ${arguments.municipio}, com fonte, período e limites declarados.",
            }
        ],
        "prompts_generated": True,
        "tools_generated": True,
        "compatibility": {
            "platforms": ["darwin", "win32", "linux"],
            "runtimes": {"python": ">=3.10"},
        },
    }


def pyproject_do_pacote(versao: str) -> str:
    dependencias = ",\n    ".join(json.dumps(d) for d in DEPENDENCIAS)
    return f'''[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "{NOME}-mcpb"
version = "{versao}"
description = "Pacote instalável (.mcpb) do servidor MCP do Portal da Transparência."
requires-python = ">=3.10"
dependencies = [
    {dependencias},
]

[project.scripts]
{NOME} = "portal_transparencia_mcp.server:main"

[tool.hatch.build.targets.wheel]
packages = ["src/portal_transparencia_mcp"]
'''


def arquivos_do_pacote(versao: str) -> dict[str, bytes]:
    """Conteúdo do pacote: caminho no zip -> bytes, em ordem fixa."""
    arquivos: dict[str, bytes] = {
        "manifest.json": (json.dumps(manifest(versao), indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
        "pyproject.toml": pyproject_do_pacote(versao).encode("utf-8"),
        ".mcpbignore": MCPBIGNORE.encode("utf-8"),
        "LICENSE": (RAIZ / "LICENSE").read_bytes(),
        "src/server.py": LANCADOR.encode("utf-8"),
    }
    pacote = RAIZ / "src" / "portal_transparencia_mcp"
    for caminho in sorted(pacote.rglob("*")):
        if caminho.is_file() and "__pycache__" not in caminho.parts and caminho.suffix != ".pyc":
            arquivos[caminho.relative_to(RAIZ).as_posix()] = caminho.read_bytes()
    return dict(sorted(arquivos.items()))


def gerar(destino: Path) -> Path:
    versao = versao_do_projeto()
    destino.mkdir(parents=True, exist_ok=True)
    saida = destino / f"{NOME}-{versao}.mcpb"
    with zipfile.ZipFile(saida, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nome, conteudo in arquivos_do_pacote(versao).items():
            info = zipfile.ZipInfo(nome, date_time=DATA_FIXA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, conteudo)
    soma = hashlib.sha256(saida.read_bytes()).hexdigest()
    (destino / f"{saida.name}.sha256").write_text(f"{soma}  {saida.name}\n", encoding="utf-8")
    return saida


def conferir(caminho: Path) -> list[str]:
    """Confere estrutura e manifest de um .mcpb gerado; devolve os problemas."""
    problemas: list[str] = []
    versao = versao_do_projeto()
    try:
        z = zipfile.ZipFile(caminho)
    except (OSError, zipfile.BadZipFile) as erro:
        return [f"não abre como zip: {erro}"]
    nomes = z.namelist()
    for esperado in ("manifest.json", "pyproject.toml", "src/server.py",
                     "src/portal_transparencia_mcp/server.py", "LICENSE"):
        if esperado not in nomes:
            problemas.append(f"falta {esperado} no pacote")
    if any(n.startswith(("server/lib/", "server/venv/", ".venv/")) for n in nomes):
        problemas.append("pacote do tipo uv não pode trazer server/lib, server/venv ou .venv")
    if "manifest.json" in nomes:
        try:
            dados = json.loads(z.read("manifest.json"))
        except (ValueError, KeyError) as erro:
            problemas.append(f"manifest.json ilegível: {erro}")
            dados = {}
        if dados.get("manifest_version") != "0.4":
            problemas.append("manifest_version diferente de 0.4")
        if dados.get("version") != versao:
            problemas.append(f"versão do manifest ({dados.get('version')}) diferente da do projeto ({versao})")
        servidor = dados.get("server") or {}
        if servidor.get("type") != "uv":
            problemas.append("server.type diferente de uv")
        env = ((servidor.get("mcp_config") or {}).get("env") or {})
        if env.get(VARIAVEL) != "${user_config.api_key}":
            problemas.append(f"{VARIAVEL} não está ligada ao campo protegido user_config.api_key")
        chave = ((dados.get("user_config") or {}).get("api_key") or {})
        if chave.get("sensitive") is not True:
            problemas.append("user_config.api_key sem sensitive: true")
        if URL_CADASTRO_CHAVE not in json.dumps(dados, ensure_ascii=False):
            problemas.append("manifest sem o link de obtenção da chave")
        prompts = [p.get("name") for p in dados.get("prompts") or []]
        if "primeira_pergunta" not in prompts:
            problemas.append("manifest sem a primeira pergunta guiada em prompts")
    return problemas


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera (ou confere) o pacote instalável .mcpb, sem nenhuma chave real.")
    parser.add_argument("--destino", type=Path, default=RAIZ / "dist",
                        help="pasta de saída do .mcpb e do .sha256 (padrão: dist/)")
    parser.add_argument("--conferir", type=Path, metavar="ARQUIVO.mcpb",
                        help="só confere um pacote já gerado e sai")
    args = parser.parse_args()
    if args.conferir:
        problemas = conferir(args.conferir)
        if problemas:
            for problema in problemas:
                print(f"problema: {problema}", file=sys.stderr)
            return 1
        print(f"{args.conferir}: estrutura e manifest conferidos.")
        return 0
    saida = gerar(args.destino)
    problemas = conferir(saida)
    if problemas:
        for problema in problemas:
            print(f"problema: {problema}", file=sys.stderr)
        return 1
    soma = hashlib.sha256(saida.read_bytes()).hexdigest()
    print(f"{saida} ({saida.stat().st_size} bytes)")
    print(f"sha256: {soma}")
    print("Estrutura e manifest conferidos. A instalação num cliente real "
          "continua sendo conferência manual, registrada nos READMEs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
