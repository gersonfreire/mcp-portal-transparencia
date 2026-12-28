"""Preparo offline das validações reais da issue #115.

O que dá para provar sem login nem chave: os cenários ``api_real`` existem,
são exatamente os 12 anunciados e incluem o ``dossie_convenio``; as
configurações de VS Code e Cursor publicadas nos READMEs são JSON válido,
apontam para este servidor e leem a chave do ambiente. O que isto não
prova — rodada contra a API real, cliente logado, botão Sponsor visível —
continua pendente e registrado em docs/validacoes-reais.md.
"""

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_cenarios_api_real_sao_os_doze_anunciados():
    fonte = (RAIZ / "tests" / "test_api_real.py").read_text(encoding="utf-8")
    cenarios = re.findall(r"^def (test_\w+)\(", fonte, flags=re.MULTILINE)
    assert len(cenarios) == 12, cenarios
    assert "test_dossie_convenio_a_partir_da_listagem" in cenarios
    # A rodada real nunca roda em pull request: o marcador fica fora da
    # rodada normal e a rotina semanal é quem tem a chave.
    pyproject = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
    assert "not api_real" in pyproject
    rotina = (RAIZ / ".github" / "workflows" / "api-real.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in rotina and "pull_request" not in rotina


def _blocos_json(caminho: Path):
    texto = caminho.read_text(encoding="utf-8")
    return [json.loads(bloco) for bloco in re.findall(r"```json\n(.*?)```", texto, re.DOTALL)]


def test_configuracoes_vscode_e_cursor_dos_readmes_sao_validas():
    for readme in ("README.md", "README.en.md"):
        entradas = []
        for bloco in _blocos_json(RAIZ / readme):
            servidores = bloco.get("mcpServers") or {}
            if "portal-transparencia" in servidores:
                entradas.append(servidores["portal-transparencia"])
        # Claude Desktop, VS Code e Cursor publicam a entrada stdio via uvx
        # (o README em português também mostra o executável do ambiente
        # virtual, que não passa pelo uvx).
        via_uvx = [e for e in entradas if e.get("command") == "uvx"]
        assert len(via_uvx) >= 3, (readme, entradas)
        for entrada in via_uvx:
            assert entrada["args"] == ["mcp-portal-transparencia"]
        for entrada in entradas:
            assert "PORTAL_TRANSPARENCIA_API_KEY" in entrada.get("env", {})


def test_roteiro_das_validacoes_esta_publicado_e_honesto():
    roteiro = (RAIZ / "docs" / "validacoes-reais.md").read_text(encoding="utf-8")
    for trecho in ("Teste contra a API real", "Run workflow", "VS Code",
                   "Cursor", "Sponsor", "não provado"):
        assert trecho in roteiro
    # Enquanto não houver registro, os READMEs não podem prometer os clientes.
    assert "não foram testados" in (RAIZ / "README.md").read_text(encoding="utf-8")
    assert "not been" in (RAIZ / "README.en.md").read_text(encoding="utf-8")
