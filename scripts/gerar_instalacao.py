#!/usr/bin/env python3
"""Gera os links de instalação em um clique e as configurações por cliente.

Fonte única do que os READMEs publicam na seção de instalação em um clique
(issue #129): os botões do VS Code e do Cursor e a configuração pronta para
Claude Desktop, Claude Code e Codex. Os testes decodificam os links dos
READMEs e comparam com a saída deste script, então link e configuração não
ficam desatualizados em silêncio.

Nenhuma chave real entra aqui: os links leem a chave da variável de ambiente
``PORTAL_TRANSPARENCIA_API_KEY`` (o passo de obter e definir a chave vem
antes dos botões no README) e as configurações coláveis usam o marcador
``sua-chave``, para a pessoa trocar pela própria chave. Este script de
propósito não aceita chave como argumento: chave em linha de comando para
no histórico do terminal e em lista de processos.

Uso:
    python scripts/gerar_instalacao.py                 # todos os clientes
    python scripts/gerar_instalacao.py --cliente cursor
"""

import argparse
import base64
import json
from urllib.parse import quote

NOME = "portal-transparencia"
PACOTE = "mcp-portal-transparencia"
VARIAVEL = "PORTAL_TRANSPARENCIA_API_KEY"
MARCADOR = "sua-chave"
URL_CADASTRO_CHAVE = "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email"

CLIENTES = ("vscode", "cursor", "claude-desktop", "claude-code", "codex")


def _entrada(valor_da_chave: str) -> dict:
    """Entrada stdio do servidor, com o valor dado para a variável da chave."""
    return {
        "command": "uvx",
        "args": [PACOTE],
        "env": {VARIAVEL: valor_da_chave},
    }


def link_vscode() -> str:
    """Link de instalação do VS Code, no formato da documentação oficial.

    O VS Code recebe ``vscode:mcp/install?{json}`` com o nome dentro do
    JSON; para o botão funcionar numa página web (e no README), o link vai
    dentro do redirecionador HTTPS ``https://vscode.dev/redirect?url=...``.
    A chave é lida do ambiente (``${PORTAL_TRANSPARENCIA_API_KEY}``, o
    formato portátil já publicado no README), nunca embutida no link.
    """
    config = {"name": NOME, "type": "stdio", **_entrada(f"${{{VARIAVEL}}}")}
    interno = "vscode:mcp/install?" + quote(
        json.dumps(config, separators=(",", ":")), safe="")
    return "https://vscode.dev/redirect?url=" + quote(interno, safe="")


def link_cursor() -> str:
    """Link de instalação do Cursor, no formato da documentação oficial.

    O Cursor recebe o nome à parte e a configuração do servidor (sem nome)
    em JSON codificado em base64. A forma web
    ``https://cursor.com/en/install-mcp`` é a que funciona em README; ela
    abre o Cursor, que mostra a configuração e pede confirmação. A chave é
    lida do ambiente (``${env:PORTAL_TRANSPARENCIA_API_KEY}``), nunca
    embutida no link: quem vê o link decodifica o base64.
    """
    config = _entrada(f"${{env:{VARIAVEL}}}")
    codificado = base64.b64encode(
        json.dumps(config, separators=(",", ":")).encode("utf-8")).decode("ascii")
    return (f"https://cursor.com/en/install-mcp?name={NOME}"
            f"&config={quote(codificado, safe='')}")


def config_claude_desktop() -> str:
    """Bloco para colar no ``claude_desktop_config.json`` (marcador no lugar da chave)."""
    bloco = {"mcpServers": {NOME: _entrada(MARCADOR)}}
    return json.dumps(bloco, indent=2, ensure_ascii=False)


def comando_claude_code() -> str:
    return (f"claude mcp add {NOME} -e {VARIAVEL}={MARCADOR} "
            f"-- uvx {PACOTE}")


def comando_codex() -> str:
    return (f"codex mcp add {NOME} --env {VARIAVEL}={MARCADOR} "
            f"-- uvx {PACOTE}")


def config_codex_toml() -> str:
    """Bloco para ``~/.codex/config.toml``, repassando a chave do ambiente."""
    return (f"[mcp_servers.{NOME}]\n"
            f'command = "uvx"\n'
            f'args = ["{PACOTE}"]\n'
            f'env_vars = ["{VARIAVEL}"]')


def passo_da_chave() -> str:
    return (
        "Antes de instalar, obtenha a chave gratuita da API e deixe-a na "
        f"variável {VARIAVEL}:\n"
        f"1. Acesse {URL_CADASTRO_CHAVE}, entre com a conta gov.br nível "
        "prata ou ouro e cadastre o seu e-mail; a chave chega por e-mail.\n"
        "2. Defina a variável no seu sistema (troque sua-chave pela chave "
        "recebida; trate-a como senha e não a publique):\n"
        f'   Windows (PowerShell):  $env:{VARIAVEL} = "{MARCADOR}"\n'
        f'   Linux / macOS:         export {VARIAVEL}="{MARCADOR}"\n'
        "3. Feche e reabra o cliente para ele enxergar a variável. Sem a "
        "chave o servidor sobe, mas as consultas de dados respondem "
        "explicando como obtê-la."
    )


def texto(cliente: str) -> str:
    """Texto pronto para um cliente (ou para todos, com ``todos``)."""
    partes = [passo_da_chave(), ""]
    if cliente in ("todos", "vscode"):
        partes += ["VS Code (botão de instalação em um clique):",
                   link_vscode(), ""]
    if cliente in ("todos", "cursor"):
        partes += ["Cursor (botão de instalação em um clique):",
                   link_cursor(), ""]
    if cliente in ("todos", "claude-desktop"):
        partes += ["Claude Desktop (cole no claude_desktop_config.json e "
                   "troque sua-chave pela sua chave):",
                   config_claude_desktop(), ""]
    if cliente in ("todos", "claude-code"):
        partes += ["Claude Code (troque sua-chave pela sua chave):",
                   comando_claude_code(), ""]
    if cliente in ("todos", "codex"):
        partes += ["Codex (troque sua-chave pela sua chave):",
                   comando_codex(), "",
                   "Ou direto em ~/.codex/config.toml, repassando a chave "
                   "do ambiente:", config_codex_toml(), ""]
    return "\n".join(partes).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gera links de instalação em um clique e configurações "
                    "por cliente, sem nenhuma chave real.")
    parser.add_argument("--cliente", choices=("todos",) + CLIENTES,
                        default="todos", help="cliente desejado (padrão: todos)")
    args = parser.parse_args()
    print(texto(args.cliente), end="")


if __name__ == "__main__":
    main()
