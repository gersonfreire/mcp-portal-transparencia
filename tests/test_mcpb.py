"""Pacote instalável .mcpb com primeira pergunta guiada (issue #132).

O que dá para provar sem abrir um cliente: o pacote gerado é um zip com
manifest válido na forma do formato .mcpb (versão igual à do projeto, tipo
uv, campo protegido para a chave do próprio usuário ligado à variável de
ambiente, link de obtenção da chave, primeira pergunta guiada declarada),
a geração é reproduzível byte a byte com soma de verificação ao lado, e
nenhuma chave real aparece no pacote. A instalação de verdade num cliente
(Claude Desktop) continua sem registro de teste, como declarado nos
READMEs — estes testes não fingem essa prova.
"""

import hashlib
import importlib.util
import json
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location(
    "gerar_mcpb", RAIZ / "scripts" / "gerar_mcpb.py")
gerar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gerar)

URL_CHAVE = "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email"


def _gerar(tmp_path):
    saida = gerar.gerar(tmp_path)
    return saida, zipfile.ZipFile(saida)


def test_manifest_do_pacote(tmp_path):
    _, z = _gerar(tmp_path)
    dados = json.loads(z.read("manifest.json"))
    assert dados["manifest_version"] == "0.4"
    assert dados["name"] == "mcp-portal-transparencia"
    assert dados["version"] == gerar.versao_do_projeto()
    assert dados["author"]["name"]
    servidor = dados["server"]
    assert servidor["type"] == "uv"
    assert servidor["entry_point"] == "src/server.py"
    # a chave vem do campo protegido da instalação, nunca embutida
    assert servidor["mcp_config"]["env"] == {
        "PORTAL_TRANSPARENCIA_API_KEY": "${user_config.api_key}"}
    chave = dados["user_config"]["api_key"]
    assert chave["type"] == "string"
    assert chave["sensitive"] is True
    # deixar vazio é permitido: sem chave o servidor sobe e explica o caminho
    assert chave["required"] is False
    assert URL_CHAVE in chave["description"]
    assert "gov.br" in chave["description"] and "prata ou ouro" in chave["description"]
    # primeira pergunta guiada declarada, com o município escolhido pela pessoa
    prompts = {p["name"]: p for p in dados["prompts"]}
    assert "primeira_pergunta" in prompts
    assert prompts["primeira_pergunta"]["arguments"] == ["municipio", "mes_ano"]


def test_estrutura_do_pacote(tmp_path):
    _, z = _gerar(tmp_path)
    nomes = z.namelist()
    for esperado in ("manifest.json", "pyproject.toml", ".mcpbignore", "LICENSE",
                     "src/server.py", "src/portal_transparencia_mcp/server.py",
                     "src/portal_transparencia_mcp/roteiros.py",
                     "src/portal_transparencia_mcp/catalog.json",
                     "src/portal_transparencia_mcp/municipios.json"):
        assert esperado in nomes, esperado
    # tipo uv: sem dependências embutidas nem ambiente virtual no pacote
    assert not any(n.startswith(("server/lib/", "server/venv/", ".venv/"))
                   for n in nomes)
    assert not any("__pycache__" in n or n.endswith(".pyc") for n in nomes)
    pyproject = z.read("pyproject.toml").decode("utf-8")
    assert f'version = "{gerar.versao_do_projeto()}"' in pyproject
    for dependencia in gerar.DEPENDENCIAS:
        assert dependencia in pyproject
    assert gerar.conferir(tmp_path / f"mcp-portal-transparencia-{gerar.versao_do_projeto()}.mcpb") == []


def test_geracao_reproduzivel_com_soma(tmp_path):
    primeira = gerar.gerar(tmp_path / "a")
    segunda = gerar.gerar(tmp_path / "b")
    assert primeira.read_bytes() == segunda.read_bytes()
    soma = hashlib.sha256(primeira.read_bytes()).hexdigest()
    registro = (tmp_path / "a" / f"{primeira.name}.sha256").read_text(encoding="utf-8")
    assert registro == f"{soma}  {primeira.name}\n"


def test_nenhuma_chave_real_no_pacote(tmp_path):
    _, z = _gerar(tmp_path)
    for nome in z.namelist():
        conteudo = z.read(nome).decode("utf-8", errors="ignore")
        # só o marcador do campo protegido; nenhum valor de chave
        assert "sua-chave" not in conteudo, nome
        if "PORTAL_TRANSPARENCIA_API_KEY" in conteudo and nome == "manifest.json":
            assert "${user_config.api_key}" in conteudo
    # o script nem aceita chave como argumento
    fonte = (RAIZ / "scripts" / "gerar_mcpb.py").read_text(encoding="utf-8")
    assert "add_argument(\"--chave" not in fonte and "add_argument('--chave" not in fonte


def test_readmes_declaram_o_pacote_sem_prometer_o_que_nao_existe():
    for readme in ("README.md", "README.en.md"):
        texto = (RAIZ / readme).read_text(encoding="utf-8")
        assert ".mcpb" in texto, readme
        assert "primeira_pergunta" in texto or "Primeira pergunta guiada" in texto \
            or "first guided question" in texto.lower(), readme
        # sem link de download para asset que ainda não existe na release
        assert "releases/download" not in texto, readme
