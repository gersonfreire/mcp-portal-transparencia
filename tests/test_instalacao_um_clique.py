"""Instalação em um clique por cliente (issue #129).

O que dá para provar sem abrir os editores: os links publicados nos
READMEs decodificam, nos formatos oficiais do VS Code e do Cursor, para a
configuração stdio deste servidor lendo a chave do ambiente; as
configurações geradas para Claude Desktop, Claude Code e Codex são
válidas e usam só o marcador ``sua-chave``; e os READMEs trazem exatamente
os links que ``scripts/gerar_instalacao.py`` gera, para não ficarem
desatualizados em silêncio. O clique dentro de cada editor continua sem
registro de teste (ver a tabela de compatibilidade nos READMEs).
"""

import base64
import importlib.util
import json
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

RAIZ = Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location(
    "gerar_instalacao", RAIZ / "scripts" / "gerar_instalacao.py")
gerar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gerar)

VARIAVEL = "PORTAL_TRANSPARENCIA_API_KEY"


def test_link_vscode_decodifica_para_a_configuracao_do_servidor():
    link = gerar.link_vscode()
    assert link.startswith("https://vscode.dev/redirect?url=")
    interno = parse_qs(urlparse(link).query)["url"][0]
    assert interno.startswith("vscode:mcp/install?")
    config = json.loads(unquote(interno.split("?", 1)[1]))
    assert config == {
        "name": "portal-transparencia",
        "type": "stdio",
        "command": "uvx",
        "args": ["mcp-portal-transparencia"],
        # a chave vem do ambiente; nenhuma chave real vai no link
        "env": {VARIAVEL: "${PORTAL_TRANSPARENCIA_API_KEY}"},
    }


def test_link_cursor_decodifica_para_a_configuracao_do_servidor():
    link = gerar.link_cursor()
    assert link.startswith("https://cursor.com/en/install-mcp?")
    parametros = parse_qs(urlparse(link).query)
    assert parametros["name"] == ["portal-transparencia"]
    config = json.loads(base64.b64decode(parametros["config"][0]))
    assert config == {
        "command": "uvx",
        "args": ["mcp-portal-transparencia"],
        # a chave vem do ambiente; quem vê o link decodifica o base64,
        # então nenhuma chave real pode ir nele
        "env": {VARIAVEL: "${env:PORTAL_TRANSPARENCIA_API_KEY}"},
    }


def test_configuracoes_geradas_usam_so_o_marcador():
    desktop = json.loads(gerar.config_claude_desktop())
    entrada = desktop["mcpServers"]["portal-transparencia"]
    assert entrada["command"] == "uvx"
    assert entrada["args"] == ["mcp-portal-transparencia"]
    assert entrada["env"] == {VARIAVEL: "sua-chave"}

    assert gerar.comando_claude_code() == (
        "claude mcp add portal-transparencia "
        "-e PORTAL_TRANSPARENCIA_API_KEY=sua-chave "
        "-- uvx mcp-portal-transparencia")
    assert gerar.comando_codex() == (
        "codex mcp add portal-transparencia "
        "--env PORTAL_TRANSPARENCIA_API_KEY=sua-chave "
        "-- uvx mcp-portal-transparencia")
    toml = gerar.config_codex_toml()
    assert "[mcp_servers.portal-transparencia]" in toml
    assert 'command = "uvx"' in toml
    assert f'env_vars = ["{VARIAVEL}"]' in toml


def test_texto_traz_o_passo_da_chave_antes_dos_botoes():
    texto = gerar.texto("todos")
    assert "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email" in texto
    assert "gov.br" in texto and "prata ou ouro" in texto
    # o passo da chave vem antes de qualquer link ou configuração
    assert texto.index("cadastrar-email") < texto.index(gerar.link_vscode())
    assert texto.index("cadastrar-email") < texto.index(gerar.link_cursor())
    for cliente in gerar.CLIENTES:
        assert gerar.texto(cliente).startswith("Antes de instalar")


def test_readmes_publicam_os_links_gerados():
    for readme in ("README.md", "README.en.md"):
        texto = (RAIZ / readme).read_text(encoding="utf-8")
        assert gerar.link_vscode() in texto, readme
        assert gerar.link_cursor() in texto, readme
        # passo da chave embutido junto aos botões, sem chave real
        assert "cadastrar-email" in texto, readme
