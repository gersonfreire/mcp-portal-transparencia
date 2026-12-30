"""Chave da API fornecida por cada usuário, sem passar pela conversa.

Fluxo:
1. A ferramenta ``configurar_chave`` cria um link de uso único, ligado à sessão MCP que o pediu.
2. O usuário abre o link no navegador e cola a chave numa página do próprio servidor (HTTPS).
3. O servidor confere a chave com uma consulta leve à API e a guarda só na memória, ligada à sessão.
4. As consultas dessa sessão passam a usar essa chave. ``esquecer_chave`` a apaga na hora.

A chave nunca entra em argumento ou resposta de ferramenta, nem em disco, logs ou mensagens de erro.
Só funciona no modo HTTP com sessão (o cabeçalho ``mcp-session-id``), porque a sessão é o que liga a
chave a quem a informou.
"""

from __future__ import annotations

import html
import os
import secrets
import time
from collections import OrderedDict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from .config import URL_CADASTRO_CHAVE

ENV_ATIVAR = "MCP_CHAVE_POR_USUARIO"
ENV_URL_PUBLICA = "MCP_URL_PUBLICA"
ENV_HORAS = "MCP_CHAVE_HORAS"
CABECALHO_SESSAO = "mcp-session-id"
CAMINHO_PAGINA = "/chave"
VALIDADE_LINK = 600.0  # segundos
TENTATIVAS_POR_LINK = 3
MAX_SESSOES = 1000
TAMANHO_MAXIMO_CHAVE = 200


class ConfiguracaoChaveInvalida(Exception):
    pass


def ativado() -> bool:
    return os.environ.get(ENV_ATIVAR, "").strip().lower() in ("1", "true", "sim", "yes")


def url_publica_do_ambiente() -> str:
    url = (os.environ.get(ENV_URL_PUBLICA) or "").strip().rstrip("/")
    partes = urlsplit(url)
    local = partes.scheme == "http" and partes.hostname in ("127.0.0.1", "localhost")
    if (partes.scheme != "https" or not partes.netloc) and not local:
        raise ConfiguracaoChaveInvalida(
                f"{ENV_ATIVAR}=1 exige {ENV_URL_PUBLICA} com o endereço público do servidor em HTTPS, "
                "por exemplo https://mcp.seudominio.com.br (http só é aceito em 127.0.0.1 para testes)."
            )
    if partes.username or partes.password:
        raise ConfiguracaoChaveInvalida(f"{ENV_URL_PUBLICA} não pode conter usuário ou senha embutidos.")
    if partes.path or partes.query or partes.fragment:
        raise ConfiguracaoChaveInvalida(f"{ENV_URL_PUBLICA} deve ter só o esquema e o domínio, sem caminho.")
    return url


def horas_do_ambiente() -> float:
    try:
        horas = float(os.environ.get(ENV_HORAS, "8"))
    except ValueError:
        horas = 8.0
    return min(max(horas, 0.25), 72.0)


def sessao_da_requisicao(cabecalhos: Mapping[str, str] | None) -> str | None:
    if not cabecalhos:
        return None
    sessao = (cabecalhos.get(CABECALHO_SESSAO) or "").strip()
    return sessao or None


@dataclass
class _Link:
    sessao: str
    expira: float
    tentativas: int = 0


class Cofre:
    """Guarda chaves por sessão, só na memória, com prazo de validade."""

    def __init__(self, horas: float = 8.0, relogio: Callable[[], float] = time.monotonic,
                 max_sessoes: int = MAX_SESSOES) -> None:
        self._validade = horas * 3600.0
        self._relogio = relogio
        self._max = max_sessoes
        self._chaves: OrderedDict[str, tuple[str, float]] = OrderedDict()
        self._links: dict[str, _Link] = {}

    def _limpar(self) -> None:
        agora = self._relogio()
        for sessao in [s for s, (_, exp) in self._chaves.items() if exp <= agora]:
            del self._chaves[sessao]
        for token in [t for t, link in self._links.items() if link.expira <= agora]:
            del self._links[token]

    def criar_link(self, sessao: str) -> str:
        """Cria um token de uso único para a sessão; um token anterior da mesma sessão deixa de valer."""
        self._limpar()
        for token in [t for t, link in self._links.items() if link.sessao == sessao]:
            del self._links[token]
        if len(self._links) >= self._max:
            raise RuntimeError("Muitos links pendentes; tente de novo em alguns minutos.")
        token = secrets.token_urlsafe(32)
        self._links[token] = _Link(sessao=sessao, expira=self._relogio() + VALIDADE_LINK)
        return token

    def link_valido(self, token: str) -> bool:
        self._limpar()
        return token in self._links

    def registrar_tentativa(self, token: str) -> str | None:
        """Conta uma tentativa no link e devolve a sessão dele (ou None se o link não vale mais)."""
        self._limpar()
        link = self._links.get(token)
        if link is None:
            return None
        link.tentativas += 1
        if link.tentativas > TENTATIVAS_POR_LINK:
            del self._links[token]
            return None
        return link.sessao

    def concluir(self, token: str, chave: str) -> bool:
        """Guarda a chave na sessão do link e invalida o link."""
        link = self._links.pop(token, None)
        if link is None or link.expira <= self._relogio():
            return False
        self._chaves.pop(link.sessao, None)
        self._chaves[link.sessao] = (chave, self._relogio() + self._validade)
        while len(self._chaves) > self._max:
            self._chaves.popitem(last=False)
        return True

    def chave(self, sessao: str | None) -> str | None:
        if not sessao:
            return None
        registro = self._chaves.get(sessao)
        if registro is None:
            return None
        chave, expira = registro
        if expira <= self._relogio():
            del self._chaves[sessao]
            return None
        return chave

    def esquecer(self, sessao: str | None) -> bool:
        if not sessao:
            return False
        for token in [t for t, link in self._links.items() if link.sessao == sessao]:
            del self._links[token]
        return self._chaves.pop(sessao, None) is not None

    def validade_restante(self, sessao: str | None) -> float | None:
        if not sessao or sessao not in self._chaves:
            return None
        return max(0.0, self._chaves[sessao][1] - self._relogio())


def chave_plausivel(chave: str) -> bool:
    return 8 <= len(chave) <= TAMANHO_MAXIMO_CHAVE and all(c.isalnum() or c in "-_." for c in chave)


# ------------------------------------------------------------------ página de entrada da chave

CABECALHOS_SEGUROS = {
    "Cache-Control": "no-store",
    "Pragma": "no-cache",
    "Referrer-Policy": "same-origin",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; "
                               "frame-ancestors 'none'; base-uri 'none'",
}

_ESTILO = ("body{font-family:system-ui,sans-serif;max-width:32rem;margin:3rem auto;padding:0 1rem;"
           "line-height:1.5;color:#1f2933}input{width:100%;padding:.5rem;font-size:1rem;box-sizing:border-box}"
           "button{margin-top:1rem;padding:.5rem 1rem;font-size:1rem}.erro{color:#b42318}.ok{color:#067647}")


def pagina(titulo: str, corpo: str) -> str:
    return (f"<!doctype html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<meta name=\"robots\" content=\"noindex\"><title>{html.escape(titulo)}</title>"
            f"<style>{_ESTILO}</style></head><body><h1>{html.escape(titulo)}</h1>{corpo}</body></html>")


def formulario(token: str, erro: str | None = None) -> str:
    aviso = f'<p class="erro">{html.escape(erro)}</p>' if erro else ""
    return pagina(
        "Chave da API do Portal da Transparência",
        f"{aviso}<p>Cole aqui a chave que você recebeu por e-mail do Portal da Transparência. "
        "Ela fica só na memória deste servidor, ligada à sua conversa, e não aparece no chat.</p>"
        f'<form method="post" action="{CAMINHO_PAGINA}/{html.escape(token, quote=True)}" autocomplete="off">'
        '<label for="chave">Chave da API</label>'
        '<input id="chave" name="chave" type="password" required autofocus spellcheck="false" '
        f'maxlength="{TAMANHO_MAXIMO_CHAVE}">'
        '<button type="submit">Salvar chave</button></form>'
        "<p>Não tem chave? Cadastre o seu e-mail, com conta gov.br nível prata ou ouro, em "
        f'<a href="{URL_CADASTRO_CHAVE}" rel="noreferrer">{URL_CADASTRO_CHAVE}</a>; '
        "a chave chega por e-mail.</p>",
    )


def origem_aceita(cabecalhos: Mapping[str, Any], url_publica: str) -> bool:
    """Recusa envios vindos de outro site (proteção contra CSRF além do token de uso único)."""
    origem = cabecalhos.get("origin")
    if origem is None:
        return True
    return origem.rstrip("/") == url_publica
