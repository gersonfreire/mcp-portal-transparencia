# MCP do Portal da Transparência

> **Projeto independente e não oficial.** Não tem vínculo com a Controladoria-Geral da União (CGU)
> nem com o Portal da Transparência. Usa apenas a API pública de dados que a CGU disponibiliza.
>
> **Versão inicial (0.1).** Os testes usam a API simulada; o servidor ainda não foi validado em uso
> contínuo com a API real. Relate problemas nas issues.

Servidor MCP (Model Context Protocol) em Python para a
[API de Dados do Portal da Transparência](https://portaldatransparencia.gov.br/api-de-dados)
do Governo Federal (CGU). Com ele, o Claude (ou outro cliente MCP) consulta despesas, contratos,
licitações, convênios, servidores, sanções, emendas parlamentares, viagens, cartões de pagamento,
benefícios sociais, órgãos e dados de pessoas físicas e jurídicas.

- 25 ferramentas somente leitura, sendo 22 dedicadas e 3 genéricas que cobrem as 121 consultas GET do catálogo.
- Transportes `stdio` (Claude Desktop, Claude Code) e HTTP `streamable-http` (conector personalizado).
- Respeita os limites de requisição do Portal, junta páginas e devolve erros em português claro.
- A chave da API vem só de variável de ambiente. Nada é gravado em disco.

## Ferramentas

| Ferramenta | O que faz |
|---|---|
| `listar_endpoints` | Lista as consultas do catálogo, com filtro por palavra ou grupo |
| `descrever_endpoint` | Mostra parâmetros, obrigatórios e formatos de uma consulta |
| `consultar_endpoint` | Chama qualquer GET documentado, validando os parâmetros |
| `consultar_pessoa_juridica` | Registro de um CNPJ |
| `consultar_pessoa_fisica` | Registro de um CPF ou NIS |
| `verificar_sancoes` | Procura um CPF/CNPJ em CEIS, CNEP e, conforme o tipo, CEPIM, CEAF e acordos de leniência |
| `listar_sancoes` | Consulta um cadastro de sanções com filtros |
| `listar_contratos` | Contratos por órgão, UG e período |
| `contratos_do_fornecedor` | Contratos de um CPF/CNPJ |
| `consultar_contrato` | Detalhe de um contrato, com itens, aditivos, apostilamentos e documentos |
| `listar_licitacoes` / `consultar_licitacao` | Licitações por órgão e período, ou pelo ID |
| `listar_convenios` | Convênios e transferências voluntárias |
| `despesas_por_orgao` | Despesa empenhada, liquidada e paga por órgão no ano |
| `despesas_por_favorecido` | Empenhos, liquidações ou pagamentos a um favorecido (API restrita) |
| `recursos_recebidos` | Recursos federais recebidos por favorecido num período |
| `transferencias` | Transferências da União num mês |
| `listar_emendas` | Emendas parlamentares |
| `listar_servidores` / `remuneracao_servidor` | Servidores federais e remuneração mensal |
| `listar_viagens` | Viagens a serviço de um órgão |
| `gastos_cartao_pagamento` | Gastos com CPGF, CPCC e CPDC |
| `beneficios_por_municipio` | Novo Bolsa Família, BPC, Pé-de-Meia, Gás do Povo e outros por município e mês |
| `listar_orgaos` | Códigos SIAFI e SIAPE para usar nos filtros |
| `notas_fiscais` | Notas fiscais emitidas contra órgãos federais |

Formatos aceitos nas ferramentas dedicadas: datas `DD/MM/AAAA` ou `AAAA-MM-DD`; mês `AAAAMM`,
`AAAA-MM` ou `MM/AAAA` (o servidor converte para o que cada consulta exige); CPF e CNPJ com ou sem
pontuação. Na ferramenta genérica os parâmetros vão com os nomes e formatos da própria API.

Listas: cada página da API traz um bloco de registros. O parâmetro `paginas` (até 20) junta várias
páginas seguidas. Quando `proxima_pagina` vem preenchida, pode haver mais resultados.

## 1. Obter a chave da API (gratuita)

1. Acesse https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email
2. Entre com sua conta gov.br. Contas prata ou ouro usam o método do selo; contas sem selo
   entram com CPF e senha e precisam da verificação em duas etapas ligada.
3. A chave chega no e-mail da conta gov.br.

Guarde a chave como segredo. Ela vai na variável `PORTAL_TRANSPARENCIA_API_KEY` e é enviada à API
no cabeçalho `chave-api-dados`. Sem a chave o servidor sobe normalmente, mas cada consulta responde
explicando como obtê-la.

### Limites da API

Segundo a página oficial: 400 requisições por minuto das 06:00 às 23:59, 700 por minuto das 00:00
às 05:59 (horário de Brasília) e 180 por minuto nas APIs restritas (por exemplo
`despesas/documentos-por-favorecido`, Bolsa Família antigo, Auxílio Emergencial e Seguro Defeso por
código). Exceder pode suspender a chave, então o servidor espera em vez de passar do limite e usa
90% de cada limite por padrão (`PORTAL_TRANSPARENCIA_FATOR_LIMITE`). Em HTTP 429 ele espera e tenta
de novo.

## 2. Instalar e rodar localmente

Requer Python 3.10 ou mais novo.

```powershell
# Windows (PowerShell)
cd mcp-portal-transparencia
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
$env:PORTAL_TRANSPARENCIA_API_KEY = "sua-chave"
mcp-portal-transparencia                       # stdio
mcp-portal-transparencia --transport http      # HTTP em http://127.0.0.1:8000/mcp
```

```bash
# Linux / macOS
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export PORTAL_TRANSPARENCIA_API_KEY="sua-chave"
mcp-portal-transparencia --transport http --port 8000
```

Teste rápido do modo HTTP: `GET http://127.0.0.1:8000/health` devolve o status e se a chave está
configurada (nunca a chave em si).

Testes (não precisam da chave nem de internet; a API é simulada):

```bash
pytest
```

### Claude Desktop (stdio)

No `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "portal-transparencia": {
      "command": "C:\\caminho\\mcp-portal-transparencia\\.venv\\Scripts\\mcp-portal-transparencia.exe",
      "env": { "PORTAL_TRANSPARENCIA_API_KEY": "sua-chave" }
    }
  }
}
```

### Claude Code (stdio)

```bash
claude mcp add portal-transparencia -e PORTAL_TRANSPARENCIA_API_KEY=sua-chave -- mcp-portal-transparencia
```

## 3. Deploy (HTTP)

O servidor HTTP é *stateless* e responde JSON, o que funciona bem atrás de proxy e em plataformas
como Render, Railway, Fly.io, Cloud Run ou uma VPS com Docker.

```bash
docker build -t mcp-portal-transparencia .
docker run -d -p 8000:8000 \
  -e PORTAL_TRANSPARENCIA_API_KEY=sua-chave \
  -e MCP_HTTP_PATH=/mcp \
  -e MCP_ALLOWED_HOSTS=mcp.seudominio.com.br \
  mcp-portal-transparencia
```

Variáveis do modo HTTP:

| Variável | Padrão | Uso |
|---|---|---|
| `MCP_TRANSPORT` | `stdio` | `http` para servir via HTTP (o Dockerfile já define) |
| `MCP_HOST` | `127.0.0.1` | Use `0.0.0.0` em contêiner |
| `PORT` ou `MCP_PORT` | `8000` | Porta |
| `MCP_HTTP_PATH` | `/mcp` | Caminho do endpoint MCP |
| `MCP_ALLOWED_HOSTS` | vazio | Domínios aceitos no cabeçalho Host (proteção contra DNS rebinding) |

Coloque HTTPS na frente (o provedor costuma fazer isso, ou um Nginx/Caddy).

**Atenção à chave:** este servidor não tem login próprio. Quem souber a URL pública usa a sua chave e
consome o seu limite. Para reduzir isso, use um caminho difícil de adivinhar em `MCP_HTTP_PATH`
(por exemplo `/mcp-7f3c9a2e`) e não divulgue a URL. Se for abrir para outras pessoas, coloque
autenticação (OAuth) num proxy na frente.

## 4. Adicionar como conector personalizado no Claude

1. Com o servidor publicado em HTTPS, abra **Configurações > Conectores** no Claude.
2. Clique em **Adicionar conector personalizado**.
3. Dê um nome (por exemplo "Portal da Transparência") e cole a URL completa, como
   `https://mcp.seudominio.com.br/mcp`.
4. Deixe a autenticação em branco (o servidor não usa OAuth) e salve.
5. Numa conversa, ative o conector e pergunte, por exemplo: "Esse CNPJ tem sanções no CEIS ou CNEP?".

## Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `PORTAL_TRANSPARENCIA_API_KEY` | — | Chave da API (obrigatória para consultar) |
| `PORTAL_TRANSPARENCIA_FATOR_LIMITE` | `0.9` | Fração dos limites oficiais usada |
| `PORTAL_TRANSPARENCIA_TIMEOUT` | `60` | Tempo máximo por requisição, em segundos |
| `PORTAL_TRANSPARENCIA_MAX_CARACTERES` | `60000` | Tamanho máximo da resposta de uma ferramenta; acima disso a lista é cortada com aviso |
| `PORTAL_TRANSPARENCIA_MAX_PAGINAS` | `20` | Teto do parâmetro `paginas` |

Veja `.env.example`.

## Sobre o catálogo

`src/portal_transparencia_mcp/catalog.json` lista as consultas GET, com parâmetros e formatos.
Foi montado em 16/12/2026 a partir do Swagger oficial (`https://api.portaldatransparencia.gov.br/v3/api-docs`).
As consultas de acordos de leniência, Auxílio Brasil, Auxílio Emergencial, Bolsa Família antigo, BPC e
cartões vieram de uma cópia do mesmo Swagger de 24/11/2026, porque a leitura do documento oficial
parou antes delas. Se a CGU mudar a API, atualize o catálogo e rode `pytest`.

## Estrutura

```
src/portal_transparencia_mcp/
  server.py      ferramentas MCP e inicialização (stdio/HTTP)
  cliente.py     cliente HTTP: validação, chave, novas tentativas e paginação
  ratelimit.py   limites por minuto (diurno, noturno, APIs restritas)
  catalogo.py    leitura e busca no catálogo
  formatos.py    conversão de datas, meses e documentos
  config.py      variáveis de ambiente
  catalog.json   catálogo das consultas
tests/           testes com a API simulada
```

## Projetos relacionados

Este não é o único servidor MCP para a API do Portal da Transparência. Outros projetos abertos
que cobrem a mesma API (levantamento de dezembro de 2026):

- [dutradotdev/mcp-portal-transparencia](https://github.com/dutradotdev/mcp-portal-transparencia):
  em TypeScript, publicado no npm; gera as ferramentas a partir da especificação OpenAPI da API.
- [Mcp-Brasil/mcp-brasil](https://github.com/Mcp-Brasil/mcp-brasil): em Python, reúne várias
  APIs públicas brasileiras, entre elas o Portal da Transparência.

O que este projeto procura oferecer:

- ferramentas tipadas para as consultas mais comuns (fornecedores, contratos, sanções, servidores,
  despesas, viagens), com validação de CPF, CNPJ e datas antes da chamada;
- um catálogo dos 121 endpoints da API, consultável pela própria IA, e uma ferramenta genérica que
  valida os parâmetros contra esse catálogo;
- controle dos limites de requisições por minuto, incluindo a faixa da madrugada e o limite menor
  das APIs restritas, com novas tentativas automáticas em caso de erro 429 ou 5xx;
- transporte stdio e HTTP (streamable-http) no mesmo pacote, com Dockerfile para deploy.

## Uso responsável e LGPD

Os dados da API são públicos (Lei de Acesso à Informação e Decreto nº 8.777/2016), mas várias
consultas trazem dados pessoais: nome e CPF de servidores, de beneficiários de programas sociais,
de portadores de cartão e de pessoas sancionadas. Dado público continua protegido pela Lei Geral de
Proteção de Dados (Lei nº 13.709/2018, art. 7º, §§ 3º e 4º):

- use os dados só para a finalidade que justificou a consulta, como controle social, jornalismo,
  pesquisa ou verificação de fornecedores;
- não monte perfis de pessoas, não cruze bases para identificar indivíduos sem base legal e não
  republique listas com CPF;
- quem roda o servidor e quem faz as consultas responde pelo uso que faz dos dados.

O autor deste código não controla nem guarda os dados consultados; cada instalação usa a própria
chave da API.

## Contribuindo

Veja [CONTRIBUTING.md](CONTRIBUTING.md) e o [Código de Conduta](CODE_OF_CONDUCT.md). Falhas de
segurança: [SECURITY.md](SECURITY.md). Histórico de versões: [CHANGELOG.md](CHANGELOG.md).

## Licença

MIT, sem garantias (veja [LICENSE](LICENSE)).
