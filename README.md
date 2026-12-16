# MCP do Portal da Transparência

<!-- mcp-name: io.github.gersonfreire/mcp-portal-transparencia -->

> **Projeto independente e não oficial.** Não tem vínculo com a Controladoria-Geral da União (CGU)
> nem com o Portal da Transparência. Usa apenas a API pública de dados que a CGU disponibiliza.
>
> **Versão inicial (0.2).** Os testes usam a API simulada; o servidor ainda não foi validado em uso
> contínuo com a API real. Relate problemas nas issues.

Servidor MCP (Model Context Protocol) em Python para a
[API de Dados do Portal da Transparência](https://portaldatransparencia.gov.br/api-de-dados)
do Governo Federal (CGU). Com ele, o Claude (ou outro cliente MCP) consulta despesas, contratos,
licitações, convênios, servidores, sanções, emendas parlamentares, viagens, cartões de pagamento,
benefícios sociais, órgãos e dados de pessoas físicas e jurídicas.

- 28 ferramentas somente leitura, sendo 25 dedicadas e 3 genéricas que cobrem as 121 consultas GET do catálogo.
- Dossiê de fornecedor: cadastro, sanções, contratos e recursos recebidos de um CNPJ numa só resposta.
- Valores em reais chegam como número (`1234.56`, não `"1.234,56"`), com totais em cada lista.
- Transportes `stdio` (Claude Desktop, Claude Code) e HTTP `streamable-http` (conector personalizado).
- Respeita os limites de requisição do Portal, junta páginas e devolve erros em português claro.
- A chave da API vem de variável de ambiente. Nada é gravado em disco.
- Opcional no modo HTTP: cada usuário informa a própria chave numa página do servidor, fora da
  conversa (`configurar_chave`).
- No modo HTTP, exige senha (token) ou caminho secreto antes de aceitar conexões de fora.

## Ferramentas

| Ferramenta | O que faz |
|---|---|
| `listar_endpoints` | Lista as consultas do catálogo, com filtro por palavra ou grupo |
| `descrever_endpoint` | Mostra parâmetros, obrigatórios e formatos de uma consulta |
| `consultar_endpoint` | Chama qualquer GET documentado, validando os parâmetros |
| `consultar_pessoa_juridica` | Registro de um CNPJ |
| `consultar_pessoa_fisica` | Registro de um CPF ou NIS |
| `dossie_fornecedor` | Junta numa resposta o cadastro, as sanções, os contratos (vigentes, por órgão, mais recentes) e os recursos recebidos no ano de um CNPJ, com alertas |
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
| `buscar_orgao` | Acha o código de um órgão pelo nome ("saúde", "polícia federal"), com e sem acento |
| `resumir_consulta` | Junta várias páginas de uma consulta e soma por um campo, como "quanto cada fornecedor recebeu" |
| `notas_fiscais` | Notas fiscais emitidas contra órgãos federais |
| `configurar_chave` / `esquecer_chave` | Guarda ou apaga a chave de API de quem está na conversa, por um link seguro (só no modo HTTP, com `MCP_CHAVE_POR_USUARIO=1`; veja [Usar a sua própria chave](#usar-a-sua-própria-chave-de-api)) |

### Roteiros prontos

Além das ferramentas, o conector oferece roteiros que aparecem no menu de comandos do cliente MCP,
como o Claude Desktop. Quem usa escolhe o roteiro, informa os dados pedidos e o roteiro já encadeia
as ferramentas certas.

| Roteiro | Pede | O que faz |
|---|---|---|
| Investigar fornecedor | CNPJ e, se quiser, o ano | Dossiê da empresa, detalhe das sanções e órgãos com que mais contrata |
| Gastos de um órgão | Nome ou código do órgão e, se quiser, o ano | Despesa empenhada, liquidada e paga, maiores fornecedores e cartão de pagamento |
| Dinheiro federal no município | Código IBGE (7 dígitos) e mês | Transferências da União, totais de benefícios sociais e maiores favorecidos |

Formatos aceitos nas ferramentas dedicadas: datas `DD/MM/AAAA` ou `AAAA-MM-DD`; mês `AAAAMM`,
`AAAA-MM` ou `MM/AAAA` (o servidor converte para o que cada consulta exige); CPF e CNPJ com ou sem
pontuação. Na ferramenta genérica os parâmetros vão com os nomes e formatos da própria API.

Listas: cada página da API traz um bloco de registros. O parâmetro `paginas` (até 20) junta várias
páginas seguidas. Quando `proxima_pagina` vem preenchida, pode haver mais resultados.

Valores: campos de dinheiro (`valor`, `empenhado`, `pago`, `remuneracao...` etc.) que a API manda como
texto no formato brasileiro são convertidos para número. Cada lista traz `totais` com a soma desses
campos nos itens devolvidos (não no total da consulta, quando há mais páginas). Para receber o texto
original, defina `PORTAL_TRANSPARENCIA_VALORES_NUMERICOS=0`.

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

### Pelo PyPI (mais simples)

Com o [uv](https://docs.astral.sh/uv/) instalado, não é preciso clonar nada:

```bash
uvx mcp-portal-transparencia                 # stdio
uvx mcp-portal-transparencia --transport http
```

Ou com pip: `pip install mcp-portal-transparencia` (de preferência num ambiente virtual, ou com `pipx`).

### A partir do código-fonte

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

No `claude_desktop_config.json`, com o uv:

```json
{
  "mcpServers": {
    "portal-transparencia": {
      "command": "uvx",
      "args": ["mcp-portal-transparencia"],
      "env": { "PORTAL_TRANSPARENCIA_API_KEY": "sua-chave" }
    }
  }
}
```

Ou apontando para o ambiente virtual do código-fonte:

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
claude mcp add portal-transparencia -e PORTAL_TRANSPARENCIA_API_KEY=sua-chave -- uvx mcp-portal-transparencia
```

## 3. Deploy (HTTP)

Por padrão o servidor HTTP é *stateless* e responde JSON, o que funciona bem atrás de proxy e em
plataformas como Render, Railway, Fly.io, Cloud Run ou uma VPS com Docker. Com a chave por usuário
ligada (veja abaixo), ele passa a manter sessões.

```bash
docker build -t mcp-portal-transparencia .
docker run -d -p 8000:8000 \
  -e PORTAL_TRANSPARENCIA_API_KEY=sua-chave \
  -e MCP_SEGREDO_URL=um-valor-longo-e-aleatorio \
  -e MCP_ALLOWED_HOSTS=mcp.seudominio.com.br \
  mcp-portal-transparencia
```

Gere valores aleatórios com `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

### Proteção do endpoint

Quem souber a URL do servidor usa a sua chave da API e consome o seu limite. Por isso, quando o
servidor escuta fora da própria máquina (`MCP_HOST` diferente de `127.0.0.1`), ele **se recusa a
iniciar** sem uma destas proteções:

- `MCP_SEGREDO_URL`: o endpoint passa a ser `/mcp/<segredo>`. É o que funciona no conector
  personalizado do Claude, que não envia cabeçalhos de autenticação próprios. Trate a URL completa
  como uma senha.
- `MCP_TOKEN`: exige o cabeçalho `Authorization: Bearer <token>`. Serve para clientes que permitem
  configurar cabeçalhos (Claude Code, scripts, outros clientes MCP).

As duas podem ser usadas juntas. Cada valor precisa ter pelo menos 16 caracteres. Com
`MCP_SEGREDO_URL` definido, o log de acesso fica desligado para o segredo não ir parar nos logs.
Se você já protege o servidor de outro jeito (OAuth num proxy, rede privada), defina
`MCP_PERMITIR_SEM_AUTENTICACAO=1` para dispensar a verificação. A rota `/health` continua aberta e
nunca mostra a chave.

Variáveis do modo HTTP:

| Variável | Padrão | Uso |
|---|---|---|
| `MCP_TRANSPORT` | `stdio` | `http` para servir via HTTP (o Dockerfile já define) |
| `MCP_HOST` | `127.0.0.1` | Use `0.0.0.0` em contêiner |
| `PORT` ou `MCP_PORT` | `8000` | Porta |
| `MCP_HTTP_PATH` | `/mcp` | Caminho do endpoint MCP |
| `MCP_ALLOWED_HOSTS` | vazio | Domínios aceitos no cabeçalho Host (proteção contra DNS rebinding) |
| `MCP_SEGREDO_URL` | vazio | Segredo no caminho: o endpoint vira `/mcp/<segredo>` |
| `MCP_TOKEN` | vazio | Exige `Authorization: Bearer <token>` |
| `MCP_PERMITIR_SEM_AUTENTICACAO` | vazio | `1` para aceitar expor o servidor sem as duas acima |

Coloque HTTPS na frente (o provedor costuma fazer isso, ou um Nginx/Caddy).

Se for abrir o servidor para outras pessoas, prefira autenticação OAuth num proxy na frente: o
segredo na URL e o token são compartilhados por todos que os conhecem.

### Chave de cada usuário (opcional)

Por padrão, todos que usam o servidor dividem a chave de `PORTAL_TRANSPARENCIA_API_KEY` e o limite de
requisições dela. Com `MCP_CHAVE_POR_USUARIO=1`, cada pessoa pode usar a própria chave, sem que ela
passe pela conversa:

1. Na conversa, o usuário pede para configurar a chave. A ferramenta `configurar_chave` devolve um
   link de uso único, que vale por 10 minutos e fica ligado à sessão MCP de quem pediu. Clientes
   com elicitação por URL abrem o link direto.
2. O usuário abre o link no navegador, cola a chave numa página do próprio servidor e salva.
3. O servidor confere a chave com uma consulta leve à API e a guarda **só na memória**, ligada à
   sessão. As consultas dessa sessão passam a usá-la, com limite de requisições próprio.
4. `esquecer_chave` apaga a chave na hora. Ela também some quando o prazo acaba
   (`MCP_CHAVE_HORAS`, padrão 8 horas) ou quando o servidor reinicia.

Cuidados que o servidor toma: a chave nunca entra em argumento ou resposta de ferramenta, nem em
disco, logs ou mensagens de erro; a página não guarda cache, não pode ser embutida em outro site e
recusa envios de outra origem; cada link aceita 3 tentativas; o log de acesso e o identificador das
sessões ficam fora dos logs. Sem chave do usuário, vale a chave do ambiente, se houver.

| Variável | Padrão | Uso |
|---|---|---|
| `MCP_CHAVE_POR_USUARIO` | vazio | `1` liga `configurar_chave`, `esquecer_chave` e a página `/chave/<link>` |
| `MCP_URL_PUBLICA` | — | Obrigatória com a opção acima: endereço público em HTTPS, como `https://mcp.seudominio.com.br` |
| `MCP_CHAVE_HORAS` | `8` | Por quanto tempo a chave de um usuário fica guardada (0,25 a 72) |

A chave por usuário não muda quem pode usar o servidor: o token ou o caminho secreto continuam
sendo a proteção de acesso. Ela só existe no modo HTTP; no uso local (stdio), a variável de ambiente
já é o caminho mais seguro.

## 4. Adicionar como conector personalizado no Claude

1. Com o servidor publicado em HTTPS, abra **Configurações > Conectores** no Claude.
2. Clique em **Adicionar conector personalizado**.
3. Dê um nome (por exemplo "Portal da Transparência") e cole a URL completa, com o segredo, como
   `https://mcp.seudominio.com.br/mcp/<MCP_SEGREDO_URL>`.
4. Deixe a autenticação em branco (o servidor não usa OAuth) e salve. Não compartilhe essa URL.
5. Numa conversa, ative o conector e pergunte, por exemplo: "Esse CNPJ tem sanções no CEIS ou CNEP?".

### Usar a sua própria chave de API

Se o servidor tiver a chave por usuário ligada (veja [Chave de cada usuário](#chave-de-cada-usuário-opcional)),
cada pessoa pode consultar com a própria chave, sem colá-la na conversa:

1. Peça na conversa, por exemplo: "Quero usar a minha chave do Portal da Transparência". O assistente
   chama a ferramenta `configurar_chave` e mostra um link (alguns clientes abrem o link sozinhos).
2. Abra o link no navegador em até 10 minutos. Confira se o endereço é o do servidor que você
   configurou no conector.
3. Cole a chave na página e clique em salvar. A página diz se a chave foi aceita pela API.
4. Volte à conversa e faça as consultas. Elas passam a usar a sua chave até o fim do prazo
   configurado no servidor (8 horas por padrão) ou até a sessão acabar.
5. Para apagar a chave antes disso, peça "Esqueça a minha chave" (ferramenta `esquecer_chave`).

Nunca cole a chave na conversa: o link é o único lugar para ela. Se o link vencer, peça um novo.

## Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `PORTAL_TRANSPARENCIA_API_KEY` | — | Chave da API (obrigatória para consultar) |
| `PORTAL_TRANSPARENCIA_FATOR_LIMITE` | `0.9` | Fração dos limites oficiais usada |
| `PORTAL_TRANSPARENCIA_TIMEOUT` | `60` | Tempo máximo por requisição, em segundos |
| `PORTAL_TRANSPARENCIA_MAX_CARACTERES` | `60000` | Tamanho máximo da resposta de uma ferramenta; acima disso a lista é cortada com aviso |
| `PORTAL_TRANSPARENCIA_MAX_PAGINAS` | `20` | Teto do parâmetro `paginas` |
| `PORTAL_TRANSPARENCIA_VALORES_NUMERICOS` | `1` | `0` mantém os valores em reais como texto, como a API envia |

Veja `.env.example`.

## Sobre o catálogo

`src/portal_transparencia_mcp/catalog.json` lista as consultas GET, com parâmetros e formatos.
Foi montado em 16/12/2026 a partir do Swagger oficial (`https://api.portaldatransparencia.gov.br/v3/api-docs`).
As consultas de acordos de leniência, Auxílio Brasil, Auxílio Emergencial, Bolsa Família antigo, BPC e
cartões vieram de uma cópia do mesmo Swagger de 24/11/2026, porque a leitura do documento oficial
parou antes delas. Se a CGU mudar a API, atualize o catálogo e rode `pytest`.

Toda segunda-feira, a rotina `Conferir catálogo com a API oficial` (GitHub Actions) baixa o Swagger
oficial e compara com o catálogo. Se aparecer consulta nova, sumir alguma ou mudar parâmetro, ela abre
uma issue com o relatório. Para conferir na sua máquina:

```bash
curl -fsSL https://api.portaldatransparencia.gov.br/v3/api-docs -o espec.json
python scripts/conferir_catalogo.py espec.json
```

## Testes

`pytest` roda os testes com a API simulada, sem chave. Há também testes contra a API real, que ficam
fora da rodada normal e só rodam com a chave na variável de ambiente:

```bash
pytest -m api_real
```

No GitHub, a rotina `Teste contra a API real` roda esses testes toda segunda e quando acionada à mão,
usando o segredo `PORTAL_TRANSPARENCIA_API_KEY` do repositório (Settings > Secrets and variables >
Actions). Sem o segredo, ela não faz nada. Ela não roda em pull requests, para a chave não ficar
exposta a código de terceiros.

## Estrutura

```
src/portal_transparencia_mcp/
  server.py      ferramentas MCP e inicialização (stdio/HTTP)
  roteiros.py    roteiros prontos (prompts MCP) que encadeiam as ferramentas
  cliente.py     cliente HTTP: validação, chave, novas tentativas e paginação
  ratelimit.py   limites por minuto (diurno, noturno, APIs restritas)
  catalogo.py    leitura e busca no catálogo
  formatos.py    conversão de datas, meses e documentos
  valores.py     valores em reais para número, totais e agrupamentos
  servidor_http.py  app HTTP com token e caminho secreto
  chave_usuario.py  chave de cada usuário: link de uso único, página e guarda na memória
  config.py      variáveis de ambiente
  catalog.json   catálogo das consultas
scripts/
  conferir_catalogo.py  compara o catálogo com o Swagger oficial
tests/           testes com a API simulada (e test_api_real.py, com a API real)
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
segurança: [SECURITY.md](SECURITY.md). Histórico de versões: [CHANGELOG.md](CHANGELOG.md). Próximos
passos: [ROADMAP.md](ROADMAP.md).

## Licença

MIT, sem garantias (veja [LICENSE](LICENSE)).
