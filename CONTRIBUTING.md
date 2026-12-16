# Como contribuir

Obrigado pelo interesse. Correções, novas ferramentas e melhorias na documentação são bem-vindas.

## Antes de começar

- Procure nas issues se o assunto já foi discutido. Para mudanças grandes, abra uma issue antes do
  pull request, para combinar a abordagem.
- Leia o [Código de Conduta](CODE_OF_CONDUCT.md).
- Falhas de segurança não vão em issue pública: veja [SECURITY.md](SECURITY.md).

## Ambiente de desenvolvimento

Requer Python 3.10 ou mais recente.

```bash
git clone https://github.com/gersonfreire/mcp-portal-transparencia.git
cd mcp-portal-transparencia
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

Os testes usam a API simulada e não precisam de chave. Para testar contra a API real, use a sua
própria chave na variável `PORTAL_TRANSPARENCIA_API_KEY` e rode `pytest -m api_real` (veja o README). Nunca coloque chaves em
código, testes, issues ou commits: o arquivo `.env` já está no `.gitignore`.

## Padrões do projeto

- Código, mensagens de erro e documentação em português.
- Toda ferramenta nova precisa de teste em `tests/` usando o transporte simulado (`conftest.py`).
- Ferramentas são somente leitura: a API do Portal só tem consultas GET.
- Se a CGU mudar a API, atualize `catalog.json` com `scripts/gerar_catalogo.py` e rode `pytest`.
  `scripts/conferir_catalogo.py` mostra o que mudou.
- Registre a mudança em `CHANGELOG.md`, na seção "Não lançado".

## Regras de contribuição

Toda mudança entra no projeto **somente por pull request**. Isso vale também para o mantenedor.

- Ninguém envia commits direto para `main`. O branch `main` é protegido.
- Quem não é colaborador faz um fork do repositório e abre o pull request a partir dele.
- Cada pull request precisa de:
  - os testes automáticos (GitHub Actions) passando;
  - aprovação de pelo menos um mantenedor (veja `.github/CODEOWNERS`);
  - todas as conversas da revisão resolvidas;
  - o branch atualizado com o `main` antes do merge.
- O merge é feito por "squash", para que cada pull request vire um único commit no histórico.
- Um pull request trata de um assunto só. Mudanças sem relação vão em pull requests separados.
- Pull requests sem atividade do autor por 30 dias podem ser fechados.
- Os mantenedores podem recusar mudanças que fujam do escopo do projeto: um servidor MCP somente
  leitura para a API de Dados do Portal da Transparência.

## Como abrir um pull request

1. Faça um fork (ou, se for colaborador, crie um branch) a partir de `main`, com nome descritivo,
   como `corrige-paginacao` ou `ferramenta-pep`.
2. Faça commits pequenos, com mensagens que digam o que mudou.
3. Rode `pytest` e confirme que tudo passa.
4. Atualize o `CHANGELOG.md` na seção "Não lançado".
5. Abra o pull request para `main` preenchendo o modelo e aguarde a revisão.

## Versões

O projeto segue o [Versionamento Semântico](https://semver.org/lang/pt-BR/). Só os mantenedores
publicam versões: movem a seção "Não lançado" do `CHANGELOG.md` para o número da nova versão,
atualizam `pyproject.toml` e `__init__.py` e criam a tag `vX.Y.Z`.

A release `vX.Y.Z` no GitHub publica o pacote no PyPI automaticamente. Depois disso, o
registro oficial de servidores MCP é atualizado como explica
[docs/publicar-no-registro-mcp.md](docs/publicar-no-registro-mcp.md).

Ao contribuir, você concorda que sua contribuição seja distribuída sob a [licença MIT](LICENSE).
