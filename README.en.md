# Portal da Transparência MCP Server

[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/gersonfreire/mcp-portal-transparencia/badge)](https://securityscorecards.dev/viewer/?uri=github.com/gersonfreire/mcp-portal-transparencia) [![M8ven Score](https://m8ven.ai/badge/mcp/gersonfreire-mcp-portal-transparencia-9aamyj?v=3a94649b62dce44ff82a1f2ee4960cb3)](https://m8ven.ai/mcp/gersonfreire-mcp-portal-transparencia-9aamyj?s=readme)

<!-- mcp-name: io.github.gersonfreire/mcp-portal-transparencia -->

[![PyPI](https://img.shields.io/pypi/v/mcp-portal-transparencia)](https://pypi.org/project/mcp-portal-transparencia/) [![Downloads](https://img.shields.io/pypi/dm/mcp-portal-transparencia)](https://pypi.org/project/mcp-portal-transparencia/) [![GitHub stars](https://img.shields.io/github/stars/gersonfreire/mcp-portal-transparencia)](https://github.com/gersonfreire/mcp-portal-transparencia) [![MIT license](https://img.shields.io/github/license/gersonfreire/mcp-portal-transparencia)](LICENSE)

[Português (documentação completa)](README.md) · **English (short version)**

> **Independent, unofficial project.** Not affiliated with Brazil's Office of the Comptroller
> General (CGU) or the Portal da Transparência. It only uses the public data API the CGU provides.

An MCP (Model Context Protocol) server in Python for the
[Portal da Transparência data API](https://portaldatransparencia.gov.br/api-de-dados), Brazil's
federal transparency portal. It lets an MCP client query federal spending, contracts, bids,
agreements, public servants, sanctions, parliamentary amendments, travel, payment cards, social
benefits, agencies, and records of individuals and companies.

- 47 tools in the published 0.29.0 release (44 dedicated, 3 generic) covering all **133 GET
  queries** in the API catalog, plus 9 ready-made prompts: first guided question, investigate a
  supplier, agency spending, federal money in a municipality, parliamentary amendments,
  investigate a bid, check an agreement, get the API key, and period comparison. The 4 local
  city-watch tools released in 0.26.0 bring the total to 45, and the city visual panel
  released in 0.27.0 adds no new tool, the federal-money calendar for my city
  (`calendario_dinheiro_federal_cidade`), released in 0.28.0, is the 46th tool, and
  federal supplier concentration in my city
  (`concentracao_fornecedores_cidade`), released in 0.29.0, is the 47th tool:
  query tools stay read-only, and creating/checking/removing a watch writes only the local
  watch file.
- Supplier dossier: registration, sanctions, contracts, and funds received for a CNPJ in one answer.
- Bid dossier: bid details, items, participants, related contracts, and commitments for one
  purchase by id or process number, with totals, descriptive alerts, and partial failure by
  section. Example: "Detail bid 67890: what was bid, who took part, who won, for how much, and
  how much has been committed?"
- Agreement dossier: granting agency, recipient, object, status, validity period, amounts
  (total, transfer, counterpart funding, and released, with the released percentage only when
  comparable), related parliamentary amendments, and the recipient's sanctions status, by id,
  number, original number, or process number, with multiple candidates returned instead of an
  automatic choice and partial failure by section. Example: "Check agreement 123456: who
  received it, how much of the total was released, is it still in force, and which amendment
  did it come from?" Released funds are a recorded transfer, not delivered work, and the API
  does not prove physical execution or the outcome of the accounts review.
- Municipality panorama: federal transfers, social benefit totals (Novo Bolsa Família, BPC,
  Pé-de-Meia, Gás do Povo) and top recipients for a municipality in a month, in one answer.
- Parliamentary amendments: author, destination, and execution by stage (committed, accrued,
  paid, and carryovers) in one answer, with a ranking and related agreements, partnerships, and
  documents. The API does not return the amount originally indicated, and the answer says so
  instead of swapping one stage for another. Example: "Which amendments did Representative
  Example direct to Espírito Santo in 2026, and how much was actually paid?"
- Amendments map example: "Build a map like
  <https://orcamentobrasileiro.com.br/emendas/mapa/> (external visual reference, not part
  of this project) with 2026 amendments by municipality" — the agent calls
  `panorama_emendas` with `ano=2026`, `agrupar_por="destino"`,
  `incluir_relacionados=false`, `paginas=20` and `formato="csv"`, groups the CSV
  "Emendas" section by `localidadeDoGasto` and `nomeAutor`, and sums `valorPago` for the
  bubble size, showing `valorEmpenhado` and `valorLiquidado` beside it without mixing
  stages. Locations without a municipality stay off the map, and the report cites the
  `fonte` block. Honest limits: if the answer is `parcial: true` or
  `pode_haver_mais: true`, the map covers only the records read, not the whole country;
  it is not a faithful copy of the cited map, which declares payments by beneficiary,
  while `panorama_emendas` uses spending locality and execution stages; and the API does
  not return the indicated amount, which must not be invented or swapped for the
  committed amount.
- Period comparison: agency spending between two years and municipality transfers/benefits
  between two months, with absolute and percentage change and explicit limits (an open period,
  a failed query, or missing pages omit the percentage).
- What changed in my city (`o_que_mudou_na_cidade`, 41st tool, in 0.25.0): a monthly summary
  of changes in federal transfers by group and social benefits by program, against the
  previous month and the same month a year earlier, with the largest changes, what did not
  change materially, a short shareable card (up to 700 characters, with source and project
  showcase link), and a follow-up guide for citizens, independent auditors, and organized
  civil society. Transfers and benefits are never added together, beneficiaries are summed
  within each program (one person may be in more than one), and an empty or unavailable
  section is declared as such, never as zero or stability. A monthly change does not prove
  wrongdoing, cause, or trend. Example: "What changed in Vitória-ES in October 2026?"
- Federal-money calendar for my city (`calendario_dinheiro_federal_cidade`, 46th tool,
  released in 0.28.0; issue #148): in which months of the year federal transfers
  to the municipality concentrate, month by month, with each month's share of the total
  of comparable closed months (declared formula), largest month, three largest months,
  last quarter, composition of the largest month by group, and comparison with the
  previous year only over months comparable in both years. Social benefits (Novo Bolsa
  Família, BPC, Pé-de-Meia, Gás do Povo) come as a separate series, with the total only
  in months where all four programs have data and each program's series beside it;
  transfers and benefits are never added together. An empty, failed, open, future, or
  more-pages-to-read month stays out of the total and never becomes zero; percentages
  are omitted on a zero, negative, or partial base. Shareable card of up to 700
  characters and a question guide for citizens, independent auditors, and organized
  civil society about year-end concentration, without claiming wrongdoing: a calendar
  is a fact to ask about. Markdown/CSV export with source and limits. No forecast of
  future transfers, risk score, or municipality ranking.
- Federal supplier concentration in my city
  (`concentracao_fornecedores_cidade`, 47th tool, released in 0.29.0; issue #144):
  how much of the funds received by CNPJ recipients in the municipality over a
  period (default: 12 months up to the last closed month) went to the top 5/10
  suppliers, with supplier count, HHI concentration index and declared formula,
  explicit denominator (individuals and other codes outside the denominator,
  counted in coverage), top suppliers with CNPJ for cross-checking, ties at the
  cutoff flagged, a shareable card of up to 700 characters, and a question guide
  (source fact, gap, document to request) for citizens, independent auditors, and
  organized civil society. Percentages and HHI are omitted on a zero, negative, or
  partial base (more pages to read, open period, failure, or empty section), and
  absence never becomes zero or "no concentration". The cut is the recipient's
  municipality as reported by the source, not proof of where execution happened;
  CNPJ includes companies, entities, and public bodies with a CNPJ. Markdown/CSV
  export with source and limits. No "suspects" ranking, risk score, or
  investigation recommendation against a specific company: concentration is a
  fact to ask about, not proof.
- City visual panel (MCP App; released in 0.27.0, issue #145): in clients that support
  the MCP Apps extension, `panorama_municipio` and `o_que_mudou_na_cidade` show an
  interactive panel in the conversation — municipality, state (UF), and month
  selectors, federal transfers by group and social benefits by program in separate
  sections (never added together), compared months with the percentage denominator,
  largest changes, what did not change, declared unavailable sections, visible source,
  period, and partiality, and a button to copy the shareable card exactly as returned.
  The panel reads the same fields as the text answer, with no new calculation, no
  external resource, and no tracking, and the API key is never shown or requested in
  it. Without panel support, nothing changes: the text answer stays complete. Honest
  limit: tested offline (resource and tool registration, document, and rendering over
  synthetic answers), not yet in a real MCP Apps client; no client is declared as
  tested for the panel.
- Local city watch (released in 0.26.0; `criar_vigia_cidade`,
  `listar_vigias_cidade`, `conferir_vigias_cidade`, `remover_vigia_cidade`): follow a
  municipality with no account, no sign-up, and no automatic alert. The scope (federal
  transfers by group, benefits by program — Novo Bolsa Família, BPC, Pé-de-Meia, Gás do
  Povo — and an optional change threshold in % or BRL) lives in a configurable local JSON
  file (`PORTAL_TRANSPARENCIA_VIGIAS_CIDADE`, default `dados/vigias-cidade.json`); checking
  is explicit and reports only what changed since the last stored reading, in a declared
  state: baseline (first check), news, no relevant news, or unavailable/partial. A shareable
  card of up to 700 characters comes only with news, with source, months, and showcase link.
  Nothing leaves the machine beyond queries to the official API, the API key is never written
  to the watch file, and the monthly lag of the source is declared in every answer.
  Example: "Follow Vitória-ES and tell me, when I check, if anything changed."
- Budget execution: an agency's budget (initial LOA and updated) against committed, accrued,
  and paid amounts, with a percentage per stage and a balance only when year and scope match.
  Example: "How much of its updated 2025 budget did the Ministry of Education execute?"
- Coverage and method in one tool (`cobertura_e_metodologia`, without querying the API or
  needing a key; released in 0.18.0), and a `cruzamento_sugerido`
  (suggested cross-check) block on answers scoped to a municipality or a CNPJ, mirroring the
  three sibling connectors. No server calls another.
- Money values arrive as numbers (`1234.56`, not `"1.234,56"`), with totals on every list.
- `stdio` transport for local clients and `streamable-http` for remote connectors.
- Respects the portal's rate limits, joins pages, and returns clear error messages (in Portuguese).
- The API key comes from an environment variable; nothing is written to disk by default,
  except the local city-watch file, created only when a watch is requested (deleting the
  file deletes every watch). In HTTP
  mode, each user can optionally enter their own key on a server page, outside the conversation,
  kept only in memory for the session.

## ⭐ If you download or use it, please star the repository

If this project is useful to you, **please give the GitHub repository a star**:
<https://github.com/gersonfreire/mcp-portal-transparencia>

It takes a second, costs nothing, and helps other people find the project — and lets the
maintainer know it is being used.

For people who use the connector and never come here, the server includes this request once
per session — on the fifth successful response, in a separate field (`apoio_ao_projeto`),
outside the data and the `fonte` audit block, and never inside a Markdown or CSV export.
Whether it reaches the person depends on the client passing it along, which has not yet been
verified in real clients (issue #47). Operators who do not want it can turn it off with
`PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA=0`.

## Support the maintenance on Patreon

Anyone who wants to support the maintenance with a monthly amount can do so on Patreon:
<https://www.patreon.com/gersonamorim>. Support is voluntary and no feature depends on it:
the server stays free and complete for everyone, and the star above remains the immediate way
to help.

Version 0.29.0 (2027-01-01). Young, fast-moving project: there is no published continuous-use
validation report and no independent security audit yet. See the
[full documentation in Portuguese](README.md) for project status, security notes, and deployment.

## 1. Get a free API key

Register at https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email (requires a gov.br
account at the silver (*prata*) or gold (*ouro*) level; register your email there and the key
arrives by email). Keep it secret, like a password: in local use it goes in the
`PORTAL_TRANSPARENCIA_API_KEY` environment variable; in HTTP mode with per-user keys it is
entered through `configurar_chave` (and removed with `esquecer_chave`), outside the
conversation. Without a key the server still starts: data queries reply explaining how to get
one, and asking "how do I get the key?" calls `como_obter_chave` for the full step-by-step
(in Portuguese), while `listar_endpoints`, `descrever_endpoint`, `buscar_municipio` and
`cobertura_e_metodologia` work without a key.

## 2. Install and run

Requires Python 3.10+. With [uv](https://docs.astral.sh/uv/) installed, no cloning needed:

### One-click install, by client

No hand-written JSON/TOML. First the key step (details in
[section 1](#1-get-a-free-api-key)): get the free key at
https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email (gov.br silver or gold
account; the key arrives by email), set it in the `PORTAL_TRANSPARENCIA_API_KEY` environment
variable (replace `your-key` with the key you received; treat it like a password), restart
the client so it sees the variable, and make sure [uv](https://docs.astral.sh/uv/) is
installed. The buttons below read the key from that variable — no real key is embedded in
either link (anyone who sees a link can decode it):

[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_server-0098FF?style=for-the-badge&logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522portal-transparencia%2522%252C%2522type%2522%253A%2522stdio%2522%252C%2522command%2522%253A%2522uvx%2522%252C%2522args%2522%253A%255B%2522mcp-portal-transparencia%2522%255D%252C%2522env%2522%253A%257B%2522PORTAL_TRANSPARENCIA_API_KEY%2522%253A%2522%2524%257BPORTAL_TRANSPARENCIA_API_KEY%257D%2522%257D%257D)
[![Add to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/en/install-mcp?name=portal-transparencia&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJtY3AtcG9ydGFsLXRyYW5zcGFyZW5jaWEiXSwiZW52Ijp7IlBPUlRBTF9UUkFOU1BBUkVOQ0lBX0FQSV9LRVkiOiIke2VudjpQT1JUQUxfVFJBTlNQQVJFTkNJQV9BUElfS0VZfSJ9fQ%3D%3D)

The links follow each editor's official format and are checked by an automated test that
decodes both and compares them with the configuration published below; clicking through
inside VS Code and Cursor has **not been tested yet** by this project — reports are welcome
in the issues. For the other clients, the configuration is generated for you: Claude
Desktop takes the JSON block under [Claude Desktop](#claude-desktop-stdio-tested), Claude
Code takes `claude mcp add portal-transparencia -e PORTAL_TRANSPARENCIA_API_KEY=your-key -- uvx mcp-portal-transparencia`,
and Codex takes `codex mcp add portal-transparencia --env PORTAL_TRANSPARENCIA_API_KEY=your-key -- uvx mcp-portal-transparencia`
(or the TOML block under [Codex](#codex-stdio-tested)). Running
`python scripts/gerar_instalacao.py` regenerates every link and configuration (in
Portuguese, with no real key — the script does not even accept a key as an argument); the
tests keep the READMEs and the script in sync.

### Installable `.mcpb` package (Claude Desktop), with a first guided question

For anyone who would rather not edit JSON/TOML or assemble a command: since 0.24.0,
each release also publishes `mcp-portal-transparencia-<version>.mcpb` (with its
`.sha256` checksum beside it) as a GitHub release asset. In the current release,
download `mcp-portal-transparencia-0.24.0.mcpb` from
https://github.com/gersonfreire/mcp-portal-transparencia/releases/tag/v0.24.0.
The package is built reproducibly from the version's source by
`python scripts/gerar_mcpb.py` (same input, same file, byte for byte), with no API key
embedded.

Download the `.mcpb`, check it against the `.sha256`, open it with
Claude Desktop and confirm the install — no configured Python needed, since the package
declares the `uv` server type and the client prepares Python and dependencies. Enter
**your own** free key in the protected configuration field (get it at
https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email with a gov.br silver or
gold account; it arrives by email), treat it like a password, and never paste it into the
conversation. The field may be left empty for now: without a key the server still starts,
`buscar_municipio`, `listar_endpoints`, `descrever_endpoint` and
`cobertura_e_metodologia` work, and data queries reply explaining how to get a key. Then
ask the first question through the **first guided question** prompt (`primeira_pergunta`,
available in any MCP client): give your municipality (name with state, such as
"Vitória, ES", or the IBGE code) and optionally a month; the answer declares source,
reference month and limits before the numbers. To update, install the new version's
`.mcpb` over it; to remove, uninstall the extension in the client's settings. The `uvx`,
Docker and manual-configuration paths stay equivalent — the package is not a requirement
and no tool is limited in it.

Compatibility honesty: the package was built and checked locally (structure, validated
manifest, and the unpacked server listing its tools and prompts), but a real install in
Claude Desktop has **not been tested yet** by this project — reports, including where it
gets stuck, are welcome in the issues. No other client is promised for this format.

```bash
uvx mcp-portal-transparencia                 # stdio
uvx mcp-portal-transparencia --transport http
```

Or with pip: `pip install mcp-portal-transparencia` (preferably in a virtual environment, or `pipx`).

### Docker (HTTP)

A ready image is published on every release to the GitHub Container Registry
(`ghcr.io/gersonfreire/mcp-portal-transparencia`, amd64 and arm64), so no Python install is
needed. The same image, with the same tags (version and `latest`) and architectures, is also
published to Docker Hub (`docker.io/gersonfreire/mcp-portal-transparencia`) once the secrets
described under "Publishing to Docker Hub (maintainer)" below are configured; until then, a
release publishes to GHCR only and the workflow logs a warning. It runs in HTTP mode by
default:

```bash
docker run -d -p 8000:8000 \
  -e PORTAL_TRANSPARENCIA_API_KEY=your-key \
  -e MCP_SEGREDO_URL=a-long-random-value \
  ghcr.io/gersonfreire/mcp-portal-transparencia:latest
```

Check it with `curl http://127.0.0.1:8000/health`. `MCP_SEGREDO_URL`, `MCP_TOKEN`, or OAuth 2.1
from an external provider (`MCP_OAUTH_ISSUER` + `MCP_OAUTH_RESOURCE_URL`; the server only
validates JWT access tokens against the issuer's JWKS and serves RFC 9728 resource metadata —
it issues no tokens, has no accounts and charges nothing, and local stdio stays free and
complete) is
required: without one of them the server refuses to start when listening beyond localhost. Pin a
version by replacing `latest` with the release version. For local stdio instead, run with
`-i -e MCP_TRANSPORT=stdio` and no `-p`. Deployment details and security notes are in the
[full documentation](README.md#3-deploy-http) (Portuguese).

**Publishing to Docker Hub (maintainer).** The `.github/workflows/docker.yml` workflow already
publishes to both registries; only the account and the token are missing, once:

1. Create the [Docker Hub](https://hub.docker.com/) account — preferably with the username
   `gersonfreire`, the same as on GitHub, so the address above holds — and a public repository
   named `mcp-portal-transparencia`.
2. On Docker Hub, under *Account settings → Personal access tokens*, create an access token
   with *Read & Write* permission. Copy it right away: it is shown only once.
3. On GitHub, under *Settings → Secrets and variables → Actions* in this repository, create the
   `DOCKERHUB_USERNAME` secret (the Docker Hub username) and the `DOCKERHUB_TOKEN` secret (the
   token from the previous step). No credential goes into the code.
4. On the next release, the workflow logs in to Docker Hub with those secrets and publishes the
   image with the same tags as GHCR. Without the secrets, it skips Docker Hub with a warning in
   the log and the GHCR publish proceeds as usual.

## 3. Client configuration

Tested by the project: **Claude Desktop**, **Claude Code**, and **Codex** (codex-cli
0.164.0-alpha.9, tested on 2026-12-24; see the Codex section for the exact scope). The VS Code
and Cursor snippets below follow each client's official documentation but have **not been
tested yet** — reports are welcome in the issues. In all snippets, `uvx` must be on the PATH
the client sees, and the key is read from your environment where the client supports it, so it
never lands in a file you might commit.

### Claude Desktop (stdio, tested)

In `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "portal-transparencia": {
      "command": "uvx",
      "args": ["mcp-portal-transparencia"],
      "env": { "PORTAL_TRANSPARENCIA_API_KEY": "your-key" }
    }
  }
}
```

### Claude Code (stdio, tested)

```bash
claude mcp add portal-transparencia -e PORTAL_TRANSPARENCIA_API_KEY=your-key -- uvx mcp-portal-transparencia
```

### VS Code (stdio, not tested yet)

Current VS Code reads the portable `mcpServers` format from `~/.copilot/mcp-config.json` (all
workspaces) or `.mcp.json` at the workspace root (shared with a team):

```json
{
  "mcpServers": {
    "portal-transparencia": {
      "type": "stdio",
      "command": "uvx",
      "args": ["mcp-portal-transparencia"],
      "env": { "PORTAL_TRANSPARENCIA_API_KEY": "${PORTAL_TRANSPARENCIA_API_KEY}" }
    }
  }
}
```

Older editor-managed setups use `.vscode/mcp.json` with the same entry under a `"servers"` key
instead of `"mcpServers"`; that format is deprecated in current VS Code.

### Cursor (stdio, not tested yet)

In `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project):

```json
{
  "mcpServers": {
    "portal-transparencia": {
      "command": "uvx",
      "args": ["mcp-portal-transparencia"],
      "env": { "PORTAL_TRANSPARENCIA_API_KEY": "${env:PORTAL_TRANSPARENCIA_API_KEY}" }
    }
  }
}
```

### Codex (stdio, tested)

Tested on 2026-12-24 with codex-cli 0.164.0-alpha.9 and the `config.toml` configuration below,
exactly as published: Codex started the server (version 0.13.0, via `uvx`), listed all 32
tools, and answered the local `buscar_municipio` query (Vitória/ES → IBGE code 3205309),
which needs no key; a query that needs a key (`listar_orgaos`) returned the clear
key-not-configured error. The test used Codex's own MCP client, with no real key and no
authenticated model session — a full conversation with the model has not been verified yet.

```bash
codex mcp add portal-transparencia --env PORTAL_TRANSPARENCIA_API_KEY=your-key -- uvx mcp-portal-transparencia
```

Or directly in `~/.codex/config.toml`, forwarding the key from your environment:

```toml
[mcp_servers.portal-transparencia]
command = "uvx"
args = ["mcp-portal-transparencia"]
env_vars = ["PORTAL_TRANSPARENCIA_API_KEY"]
```

## 4. Example questions

Once connected, ask things like (the data is Brazilian federal data; asking in English works,
answers may mix Portuguese field names):

- "Does this CNPJ have sanctions in CEIS or CNEP?" (supplier dossier)
- "How much did the Ministry of Health spend in 2026, committed vs. paid?"
- "Which companies received the most from this agency this year?"
- "How much federal money went to municipality 3205309 last month, including social benefits?"
- "Detail bid 67890: items, participants, related contracts, and commitments." (bid dossier)
- "Check agreement 123456: who received it, how much was released, and is it still in force?"
  (agreement dossier)
- "How much of its updated 2025 budget did the Ministry of Education commit, accrue, and pay?"

## Response cache

Repeated queries are answered from an in-memory cache, without spending the key's rate limit:
SIAFI/SIAPE agencies for 24 hours; restricted, sanctions, servants and person-document queries
for 2 minutes; everything else for 10 minutes. The cache is separated per API key, errors are
never stored, and restarting the server clears it. When a response comes from the cache, the
`fonte` (source) block carries `"cache": true` with the time of the original query. Set
`PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS` to a number of seconds to use one retention time for every
query, or to `0` to disable the cache.

## Where this project is listed

- **Project page:** https://gersonfreire.github.io/ — showcase of the four open-data MCP servers
- **Official MCP server registry:** `io.github.gersonfreire/mcp-portal-transparencia` (current published version)
- **Glama:** grade A in the directory's evaluation — https://glama.ai/mcp/servers/gersonfreire/mcp-portal-transparencia
- **M8ven:** Verified Publisher — https://m8ven.ai/mcp/gersonfreire-mcp-portal-transparencia-9aamyj

Downloads and clones include automation from directories and installers;
they are not a user count.


## Sibling projects

This project is one of four MCP servers by the same maintainer, linked by
the **IBGE municipality code** and, where it exists, the supplier or
retailer **CNPJ** (tax ID). All four cite each other; no server calls
another — the assistant does the cross-referencing, with the connectors
installed side by side.

| Project | Answers |
|---|---|
| **Portal da Transparência** (`mcp-portal-transparencia`, this one) | What the federal government paid, to whom, and with what sanctions (CGU) |
| **[Preço na Bomba](https://github.com/gersonfreire/preco-na-bomba-mcp)** | What it costs on the market, by station, city and week (ANP) |
| **[Escola da Minha Cidade](https://github.com/gersonfreire/escola-da-minha-cidade-mcp)** | How the city's schools and IDEB are doing (INEP) |
| **[SICONFI — minha cidade fiscal](https://github.com/gersonfreire/siconfi-mcp)** | How much the city hall and the state collected and spent (National Treasury) |

With the connectors installed side by side, questions none of them answers
alone become answerable:

- "Does this station sell to the government? Is it sanctioned?" (Portal +
  Preço na Bomba, by CNPJ)
- "Is the price the agency paid for diesel above the pump price in that
  city?" (Portal + Preço na Bomba)
- "How much did the federal government transfer to education in my city —
  and how is the municipal network's IDEB?" (Portal + Escola da Minha
  Cidade, by IBGE code)
- "The amendment that reached my city turned into spending on what?"
  (Portal + SICONFI)
- "How much does city hall spend per inhabitant on education — and does
  school infrastructure keep up?" (SICONFI + Escola da Minha Cidade)

In Preço na Bomba answers naming a station or retailer, the
`cruzamento_sugerido` (suggested cross-check) block carries the CNPJ and
the suggested queries on this project (supplier dossier, sanctions and
contracts). On this project, answers scoped to a municipality or a CNPJ
carry the same block: by IBGE code, the suggested queries in the three
siblings; by CNPJ, the Preço na Bomba queries, which only make sense if
the company is a fuel/LPG station or retailer. A CPF never generates a
cross-check, and the block travels inside Markdown and CSV exports.

### Installing both

Preço na Bomba needs no key, but reads a local database built from ANP's
weekly files. Build it once (and again whenever you want the latest week):

```bash
uvx --from preco-na-bomba-mcp preco-na-bomba-atualizar --destino /path/to/precos.db
```

Then, in the same client where this server is already configured (for
example, in `claude_desktop_config.json`), both side by side:

```json
{
  "mcpServers": {
    "portal-transparencia": {
      "command": "uvx",
      "args": ["mcp-portal-transparencia"],
      "env": { "PORTAL_TRANSPARENCIA_API_KEY": "your-key" }
    },
    "preco-na-bomba": {
      "command": "uvx",
      "args": ["preco-na-bomba-mcp"],
      "env": { "PRECO_NA_BOMBA_BASE": "/path/to/precos.db" }
    }
  }
}
```

## Responsible use

The API data is public under Brazil's Access to Information Law, but several queries include
personal data (names and CPF numbers of servants, benefit recipients, card holders, sanctioned
people). Public data is still protected by Brazil's LGPD: use it only for the purpose that
justified the query, do not profile people, and do not republish lists with CPF numbers. Whoever
runs the server and whoever queries it is responsible for the use. Details in the
[full documentation](README.md#uso-responsável-e-lgpd) (Portuguese).

## License

MIT, without warranties (see [LICENSE](LICENSE)).
