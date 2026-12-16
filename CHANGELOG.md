# Changelog

Todas as mudanças relevantes deste projeto ficam registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

### Adicionado

- Documentação de projeto: `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`,
  modelos de issue e de pull request.
- Regras de contribuição somente por pull request, \`CODEOWNERS\` e testes automáticos no GitHub
  Actions (Python 3.10 e 3.12).
- README: avisos de projeto não oficial e de versão inicial, seção "Uso responsável e LGPD" e seção
  "Projetos relacionados".

### Alterado

- Exemplo de código IBGE na ferramenta `beneficios_por_municipio` passa a ser Brasília-DF (5300108).

## [0.1.0] - 2026-12-16

### Adicionado

- Servidor MCP em Python sobre a API de Dados do Portal da Transparência, com transporte stdio e
  HTTP (streamable-http) e rota `/health`.
- 25 ferramentas: 22 tipadas para as consultas mais comuns (pessoas físicas e jurídicas, sanções,
  contratos, licitações, convênios, despesas, transferências, emendas, servidores, viagens, cartão
  de pagamento, benefícios, órgãos e notas fiscais) e 3 genéricas (`listar_endpoints`,
  `descrever_endpoint` e `consultar_endpoint`).
- Catálogo com 121 consultas GET da API, usado para validar parâmetros.
- Controle dos limites de requisições por minuto (diurno, noturno e APIs restritas), novas tentativas
  em erros 429 e 5xx, paginação e limite de tamanho das respostas.
- Leitura da chave pela variável `PORTAL_TRANSPARENCIA_API_KEY`, com explicação de como obtê-la
  quando ela falta.
- Dockerfile, README em português e testes com a API simulada.

[Não lançado]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/gersonfreire/mcp-portal-transparencia/releases/tag/v0.1.0
