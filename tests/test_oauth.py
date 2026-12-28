"""OAuth 2.1 (resource server) no modo HTTP — issue #116.

Os tokens são JWTs de verdade, assinados com uma chave RSA gerada no teste;
a chave pública é injetada no verificador, sem rede. O que se prova aqui:
token válido entra, inválido/expirado/sem escopo não entra, o token
compartilhado antigo continua valendo ao lado do OAuth, os metadados
RFC 9728 são servidos e a configuração pela metade é recusada na subida.
Não se prova um provedor real nem um cliente MCP com login — isso continua
declarado como não testado nos READMEs.
"""

import asyncio
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

try:
    import httpx2 as httpx
except ImportError:  # pragma: no cover
    import httpx

from portal_transparencia_mcp import oauth, server, servidor_http
from portal_transparencia_mcp.servidor_http import ConfiguracaoInvalida, Protecao

ISSUER = "https://login.exemplo.com/realms/mcp"
RECURSO = "https://mcp.exemplo.com.br/mcp"
TOKEN_COMPARTILHADO = "t" * 32
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "teste", "version": "1"}}}
CAB = {"accept": "application/json, text/event-stream", "content-type": "application/json"}

_CHAVE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_OUTRA_CHAVE = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _config(**alteracoes):
    base = dict(issuer=ISSUER, audience=RECURSO, resource_url=RECURSO,
                escopos=("portal:ler",))
    base.update(alteracoes)
    return oauth.ConfigOAuth(**base)


def _token(chave=_CHAVE, algoritmo="RS256", **claims):
    agora = int(time.time())
    conteudo = {"iss": ISSUER, "aud": RECURSO, "sub": "usuario-1",
                "iat": agora, "exp": agora + 600, "scope": "portal:ler"}
    conteudo.update(claims)
    return jwt.encode(conteudo, chave, algorithm=algoritmo)


def _verificador(config=None):
    return oauth.VerificadorOAuth(config or _config(),
                                  buscar_chave=lambda _t: _CHAVE.public_key())


async def _requisitar(protecao, metodo, caminho, cabecalhos=None):
    app, _ = servidor_http.criar_app(server.mcp, host="127.0.0.1", protecao=protecao,
                                     verificador_oauth=_verificador(protecao.oauth)
                                     if protecao.oauth else None)
    interno = app.app if isinstance(app, servidor_http.ExigirToken) else app
    async with interno.router.lifespan_context(interno):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transporte,
                                     base_url="http://127.0.0.1:8000") as c:
            if metodo == "GET":
                return await c.get(caminho, headers=cabecalhos or {})
            return await c.post(caminho, json=INIT,
                                headers={**CAB, **(cabecalhos or {})})


def _post(protecao, cabecalhos=None):
    return asyncio.run(_requisitar(protecao, "POST", "/mcp", cabecalhos))


def test_token_oauth_valido_entra_e_ausente_recebe_desafio_com_metadados():
    protecao = Protecao(oauth=_config())
    assert _post(protecao, {"authorization": f"Bearer {_token()}"}).status_code == 200
    resposta = _post(protecao)
    assert resposta.status_code == 401
    desafio = resposta.headers["www-authenticate"]
    assert 'resource_metadata="https://mcp.exemplo.com.br/.well-known/oauth-protected-resource/mcp"' in desafio


@pytest.mark.parametrize("token", [
    _token(chave=_OUTRA_CHAVE),                                  # assinatura de outra chave
    _token(iss="https://outro.exemplo.com"),                     # emissor errado
    _token(aud="https://outro-servico.exemplo.com/mcp"),         # audiência errada
    _token(exp=int(time.time()) - 3600),                         # expirado
    _token(sub=""),                                              # sem identificar quem apresenta
    "nao-e-um-jwt",
])
def test_token_oauth_invalido_e_recusado_sem_ecoar_o_token(token):
    resposta = _post(Protecao(oauth=_config()),
                     {"authorization": f"Bearer {token}"})
    assert resposta.status_code == 401
    assert token not in resposta.text
    assert 'error="invalid_token"' in resposta.headers["www-authenticate"]


def test_token_sem_escopo_recebe_403_insufficient_scope():
    resposta = _post(Protecao(oauth=_config()),
                     {"authorization": f"Bearer {_token(scope='outro:escopo')}"})
    assert resposta.status_code == 403
    desafio = resposta.headers["www-authenticate"]
    assert 'error="insufficient_scope"' in desafio
    assert 'scope="portal:ler"' in desafio


def test_algoritmo_simetrico_e_recusado_mesmo_com_segredo_certo():
    token = jwt.encode(
        {"iss": ISSUER, "aud": RECURSO, "sub": "u", "exp": int(time.time()) + 600,
         "scope": "portal:ler"},
        "segredo-compartilhado-longo-o-bastante", algorithm="HS256")
    assert _post(Protecao(oauth=_config()),
                 {"authorization": f"Bearer {token}"}).status_code == 401


def test_token_compartilhado_continua_valendo_ao_lado_do_oauth():
    protecao = Protecao(token=TOKEN_COMPARTILHADO, oauth=_config())
    assert _post(protecao, {"authorization": f"Bearer {TOKEN_COMPARTILHADO}"}).status_code == 200
    assert _post(protecao, {"authorization": f"Bearer {_token()}"}).status_code == 200
    assert _post(protecao, {"authorization": "Bearer errado"}).status_code == 401


def test_metadados_do_recurso_abertos_e_sem_segredo():
    protecao = Protecao(token=TOKEN_COMPARTILHADO, oauth=_config())
    for caminho in ("/.well-known/oauth-protected-resource",
                    "/.well-known/oauth-protected-resource/mcp"):
        resposta = asyncio.run(_requisitar(protecao, "GET", caminho))
        assert resposta.status_code == 200
        dados = resposta.json()
        assert dados["resource"] == RECURSO
        assert dados["authorization_servers"] == [ISSUER]
        assert dados["scopes_supported"] == ["portal:ler"]
        assert TOKEN_COMPARTILHADO not in resposta.text


def test_oauth_sozinho_permite_expor_fora_da_maquina_local():
    servidor_http.verificar_exposicao("0.0.0.0", Protecao(oauth=_config()))


def test_configuracao_do_ambiente(monkeypatch):
    for nome in (oauth.ENV_ISSUER, oauth.ENV_AUDIENCE, oauth.ENV_RESOURCE_URL,
                 oauth.ENV_JWKS_URL, oauth.ENV_ESCOPOS, oauth.ENV_ALGORITMOS):
        monkeypatch.delenv(nome, raising=False)
    assert oauth.ConfigOAuth.do_ambiente() is None

    monkeypatch.setenv(oauth.ENV_ESCOPOS, "portal:ler")  # pela metade
    with pytest.raises(oauth.ConfiguracaoOAuthInvalida):
        oauth.ConfigOAuth.do_ambiente()

    monkeypatch.setenv(oauth.ENV_ISSUER, ISSUER)  # sem audiência nem recurso
    with pytest.raises(oauth.ConfiguracaoOAuthInvalida):
        oauth.ConfigOAuth.do_ambiente()

    monkeypatch.setenv(oauth.ENV_RESOURCE_URL, RECURSO)
    monkeypatch.setenv(oauth.ENV_ESCOPOS, "portal:ler, portal:exportar")
    config = oauth.ConfigOAuth.do_ambiente()
    assert config.audience == RECURSO  # audiência herdada do recurso
    assert config.escopos == ("portal:ler", "portal:exportar")
    assert config.algoritmos == oauth.ALGORITMOS_PADRAO

    monkeypatch.setenv(oauth.ENV_ISSUER, "http://login.exemplo.com")  # http remoto
    with pytest.raises(oauth.ConfiguracaoOAuthInvalida):
        oauth.ConfigOAuth.do_ambiente()
    monkeypatch.setenv(oauth.ENV_ISSUER, ISSUER)
    monkeypatch.setenv(oauth.ENV_ALGORITMOS, "HS256")
    with pytest.raises(oauth.ConfiguracaoOAuthInvalida):
        oauth.ConfigOAuth.do_ambiente()


def test_protecao_do_ambiente_recusa_oauth_pela_metade(monkeypatch):
    monkeypatch.delenv(servidor_http.ENV_TOKEN, raising=False)
    monkeypatch.delenv(servidor_http.ENV_SEGREDO, raising=False)
    monkeypatch.setenv(oauth.ENV_ISSUER, ISSUER)
    monkeypatch.delenv(oauth.ENV_AUDIENCE, raising=False)
    monkeypatch.delenv(oauth.ENV_RESOURCE_URL, raising=False)
    with pytest.raises(ConfiguracaoInvalida):
        Protecao.do_ambiente()
