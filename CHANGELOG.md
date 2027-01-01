# Changelog

Todas as mudanças relevantes deste projeto ficam registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

## [0.29.0] - 2027-01-01

### Adicionado

- Ferramenta `concentracao_fornecedores_cidade` (issue #144): concentração de
  fornecedores federais na cidade num período (padrão: 12 meses até o último mês
  fechado, no máximo 24 meses, com filtro opcional por órgão superior). A partir dos
  recursos recebidos por favorecidos do município (filtro `codigoIBGE`), soma por CNPJ
  e mostra número de fornecedores, participação dos 5/10 maiores e índice de
  concentração HHI com fórmula declarada, denominador explícito (só favorecidos com
  CNPJ; pessoa física e outro código fora do denominador, contados na cobertura),
  maiores fornecedores com CNPJ e cruzamento sugerido, empate no corte sinalizado,
  cartão compartilhável de até 700 caracteres, roteiro de perguntas (fato da fonte,
  lacuna, documento a pedir) para cidadão, auditor independente e sociedade civil
  organizada e exportação Markdown/CSV com fonte e limites. Percentual e HHI são
  omitidos com base zero, negativa ou parcial (mais páginas por ler, período aberto,
  falha ou seção vazia), e ausência nunca vira zero nem "sem concentração". O recorte
  é o município do favorecido informado pela fonte, não prova do local de execução;
  CNPJ inclui empresas, entidades e entes públicos com CNPJ. Sem ranking de
  "suspeitos", score de risco, recomendação de investigação contra empresa específica
  nem dados pessoais de sócios. O servidor passa a 47 ferramentas.

## [0.28.0] - 2027-01-01

### Adicionado

- Ferramenta `calendario_dinheiro_federal_cidade` (issue #148): calendário do dinheiro
  federal de um município num ano (padrão: último ano fechado), com o ano anterior para
  comparação. Transferências da União e benefícios sociais (Novo Bolsa Família, BPC,
  Pé-de-Meia e Gás do Povo) vêm mês a mês em séries separadas, nunca somadas: o total de
  benefícios só aparece nos meses em que os quatro programas têm dado, com a série de
  cada programa ao lado e beneficiários somados dentro de cada programa. Cada mês traz
  valor, estado (com dados, vazio, erro, aberto ou futuro) e participação no total dos
  meses fechados comparáveis do mesmo ano e da mesma série, com a fórmula declarada;
  concentração com maior mês, três maiores meses, último trimestre e composição do maior
  mês de transferências por grupo. Mês vazio, com falha, aberto, futuro ou com mais
  páginas por ler fica fora do total comparável e nunca vira zero nem estabilidade;
  percentual é omitido com base zero, negativa ou parcial. A comparação com o ano
  anterior usa só os meses comparáveis dos dois anos, e o percentual do período só
  aparece quando eles cobrem todos os meses fechados do ano pedido. Cartão compartilhável
  de até 700 caracteres (cidade, ano, maior mês de cada série, último trimestre, fonte e
  link da vitrine, sem linguagem acusatória nem recomendação), roteiro de perguntas para
  cidadão, auditor independente e sociedade civil organizada sobre concentração de fim de
  ano e exportação Markdown/CSV com fonte, período e limites dentro do conteúdo. Sem
  previsão de repasse futuro, score de risco nem ranking de municípios. Consultas mensais
  idênticas passam a ser agrupadas numa entrada só do bloco `fonte` (meses consultados,
  total de registros e URL com `{mesAno}`; falha continua individual), para a trilha das
  120 consultas do calendário não estourar o limite de tamanho da resposta. O servidor
  passa a 46 ferramentas.

## [0.27.0] - 2026-12-31

### Adicionado

- Painel visual da cidade (MCP App, issue #145): `panorama_municipio` e
  `o_que_mudou_na_cidade` declaram `_meta.ui.resourceUri` para o recurso
  `ui://portal-transparencia/painel-cidade.html` (`text/html;profile=mcp-app`,
  documento único e autossuficiente, sem recurso externo nem rastreamento), no mesmo
  padrão do cartão semanal do Preço na Bomba. Em cliente com suporte à extensão MCP
  Apps, o painel mostra seletores de município, UF e mês; transferências da União por
  grupo e benefícios sociais por programa em seções separadas, nunca somados; meses
  comparados (mês anterior e mesmo mês do ano anterior) com denominador do
  percentual; maiores mudanças, o que não mudou e seções indisponíveis; fonte,
  período, registros lidos e parcialidade visíveis; e botão de copiar o cartão
  textual exatamente como veio, quando a resposta o traz. O painel lê os mesmos campos
  da resposta textual, sem cálculo novo; seção vazia ou indisponível é declarada como
  tal, nunca como zero nem como estabilidade; aumento/queda sempre com palavra e
  sinal, nunca só por cor; sem recomendação nem linguagem acusatória; e a chave da API
  nunca é exibida nem pedida no painel. Sem suporte a MCP Apps, a resposta textual
  continua completa. Limite honesto: testado sem internet (registro do recurso e das
  ferramentas, documento e renderização sobre respostas sintéticas), ainda não num
  cliente MCP Apps real; nenhum cliente é declarado como testado para o painel. A
  medição honesta — visitas únicas e estrelas nas 4 semanas após a release contra a
  média anterior — só existe depois de publicado. Nenhuma ferramenta nova: o servidor
  segue com 45 ferramentas.

## [0.26.0] - 2026-12-31

### Adicionado

- Vigia local de novidades da minha cidade (issue #139): ferramentas
  `criar_vigia_cidade`, `listar_vigias_cidade`, `conferir_vigias_cidade` e
  `remover_vigia_cidade` para acompanhar um município sem conta, sem cadastro e sem
  alerta automático em segundo plano. O recorte (transferências da União por grupo,
  benefícios por programa — Novo Bolsa Família, BPC, Pé-de-Meia e Gás do Povo, com
  beneficiários somados dentro de cada programa e o aviso de que uma pessoa pode estar
  em mais de um — e limiar opcional de variação em % ou em R$) e a última leitura ficam
  num arquivo JSON local configurável (`PORTAL_TRANSPARENCIA_VIGIAS_CIDADE` ou
  parâmetro `arquivo_vigias`, padrão `dados/vigias-cidade.json`); nenhum dado sai da
  máquina além das consultas à API oficial e a chave da API nunca é gravada no arquivo.
  A conferência é explícita: busca o mês mais recente com dados localizados (até 3
  meses para trás, ou o mês informado), compara com a última leitura guardada e declara
  o estado — linha de base na primeira conferência, novidade, sem novidade relevante
  ou indisponível/parcial — com valores anterior/atual, variação e período. Seção
  vazia ou com falha nunca vira zero nem estabilidade, percentual é omitido com base
  zero, negativa ou parcial, a base de uma seção que falhou é preservada, e vigia
  guardada corrompida vira bloco indisponível com motivo, sem derrubar a conferência
  das demais. Cartão compartilhável de até 700 caracteres só quando houver novidade,
  com cidade, meses, fonte e link da vitrine, sem linguagem acusatória nem
  recomendação; roteiro de acompanhamento mensal para cidadão, auditor independente e
  sociedade civil organizada; defasagem mensal da fonte declarada em toda resposta;
  exportação Markdown/CSV da conferência com fonte e parcialidade dentro do conteúdo.
  Transferências e benefícios nunca são somados entre si, e variação mensal não prova
  irregularidade, causa nem tendência. O servidor passa a 45 ferramentas.

## [0.25.0] - 2026-12-30

### Adicionado

- Ferramenta `o_que_mudou_na_cidade` (issue #136): resumo mensal de mudanças de um
  município — transferências da União por grupo e benefícios sociais por programa
  (Novo Bolsa Família, BPC, Pé-de-Meia e Gás do Povo, com beneficiários somados dentro
  de cada programa e o aviso de que uma pessoa pode estar em mais de um) comparados ao
  mês anterior e ao mesmo mês do ano anterior, com períodos e denominadores explícitos,
  maiores mudanças, o que não mudou de forma relevante, cartão compartilhável de até
  700 caracteres (cidade, meses comparados, três maiores mudanças, fonte e link da
  vitrine, sem linguagem acusatória nem recomendação) e roteiro de acompanhamento para
  cidadão, auditor independente e sociedade civil organizada. Transferências e
  benefícios nunca são somados entre si; seção vazia ou indisponível vem declarada,
  nunca como zero nem como estabilidade; percentual é omitido com base zero, negativa
  ou parcial. Exportação Markdown/CSV com fonte e parcialidade dentro do conteúdo.
  Variação mensal não prova irregularidade, causa nem tendência. O servidor passa a
  41 ferramentas.

## [0.24.0] - 2026-12-30

### Adicionado

- Pacote instalável `.mcpb` com primeira pergunta guiada (issue #132):
  `scripts/gerar_mcpb.py` gera de forma reproduzível (mesma entrada, mesmo arquivo, com
  soma `.sha256` ao lado) o pacote para o Claude Desktop a partir do código da versão —
  manifest `0.4` do tipo `uv` (o cliente prepara Python e dependências, sem Python
  configurado), campo protegido `user_config.api_key` (`sensitive: true`, opcional) para a
  chave gratuita do próprio usuário, com o link de obtenção
  https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email e nenhuma chave real
  embutida, e o código da versão dentro do pacote. A rotina de publicação passa a gerar o
  `.mcpb` e o `.sha256` e anexá-los à release; os READMEs só apontam para download depois
  de o asset existir, e a instalação de verdade no Claude Desktop continua sem registro
  de teste, declarado nos READMEs. `uvx`, Docker e as configurações por cliente seguem
  equivalentes.
- Roteiro *Primeira pergunta guiada* (`primeira_pergunta`), 9º roteiro: o município
  escolhido pela pessoa (nome com UF ou código IBGE) e mês opcional (padrão: mês
  anterior), confirmando o município sem escolha automática, chamando `panorama_municipio`
  e respondendo com fonte, período e limites declarados antes dos números, sem somar as
  três partes. Sem chave, o roteiro chama `como_obter_chave` e explica o que continua
  funcionando, sem pedir a chave na conversa.

## [0.23.0] - 2026-12-29

### Adicionado

- Instalação em um clique por cliente (issue #129): botões do VS Code e do Cursor nos
  READMEs (formatos oficiais de cada editor, com o passo de obter a chave gratuita e
  deixá-la na variável `PORTAL_TRANSPARENCIA_API_KEY` antes dos botões; nenhuma chave real
  vai dentro dos links, que leem a chave do ambiente) e configuração gerada para Claude
  Desktop, Claude Code e Codex. `scripts/gerar_instalacao.py` é a fonte única dos links e
  das configurações (sem aceitar chave como argumento) e os testes decodificam os links
  publicados e comparam com o script. O clique dentro do VS Code e do Cursor continua sem
  registro de teste, como já declarado na tabela de compatibilidade.

## [0.22.0] - 2026-12-29

### Adicionado

- Ferramenta `como_obter_chave` e roteiro *Obter a chave da API* (issue #126): perguntas em
  linguagem natural como "como obtenho a chave?", "qual chave é essa?" ou "como configuro a
  chave?" devolvem o passo a passo completo em português simples — o que é a chave (gratuita,
  pessoal e intransferível), o cadastro em
  https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email com conta gov.br nível
  prata ou ouro e a chave chegando por e-mail, a configuração no uso local pela variável
  `PORTAL_TRANSPARENCIA_API_KEY` e no uso HTTP com chave por usuário por
  `configurar_chave`/`esquecer_chave`, o que funciona sem chave, o que exige chave e os
  cuidados (tratar como senha, não publicar em repositórios, issues ou páginas públicas). As
  mensagens de erro por falta de chave apontam para esse caminho, com o mesmo link. O servidor
  passa a 40 ferramentas e 8 roteiros.

## [0.21.0] - 2026-12-29

### Adicionado

- Ferramenta `trilha_do_recurso` (issue #121): a cadeia emenda → convênio ou contrato →
  empenho → liquidação → pagamento → beneficiário final numa só resposta, montada só com os
  vínculos que as consultas oficiais devolvem (convênios e documentos por código da emenda,
  documentos relacionados e favorecidos finais por código do documento), com linha do tempo,
  valores por etapa sem misturar empenhado, liquidado e pago, lacunas explicitamente
  declaradas, candidato ambíguo sem escolha automática, falha parcial por etapa e exportação
  Markdown/CSV por seções. O valor indicado da emenda não é devolvido pela API e nunca é
  substituído pelo empenhado; ausência de vínculo na consulta não prova ausência na realidade.
- Ferramenta `dispensas_repetidas` (issue #122): padrões descritivos de contratação sem
  licitação de um órgão num período — concentração por fornecedor, distribuição dos valores em
  relação ao limite de referência de dispensa por valor (art. 75 da Lei 14.133/2021, valores de
  2026 pelo Decreto 12.807/2025, substituível na chamada), frequência e intervalos entre
  contratações, objetos semelhantes agrupados com método declarado, trilha documental de cada
  caso, explicações legítimas possíveis, parcialidade declarada e exportação Markdown/CSV com
  fonte e cruzamento sugerido quando há CNPJ. Padrão repetido não prova fracionamento nem
  irregularidade. O servidor passa a 39 ferramentas.

## [0.20.0] - 2026-12-28

### Adicionado

- Cenário `api_real` para `dossie_convenio` (issue #115): a rodada semanal passa a conferir a
  ferramenta nova contra a API real a partir de um convênio da listagem de um mês fechado, com
  uma página por seção, conferindo formato e seções, nunca valores. São 12 cenários no total.
- Roteiro das validações reais pendentes em `docs/validacoes-reais.md` (issue #115), com o
  passo manual exato da rodada contra a API real, do teste de VS Code/Cursor com login e da
  conferência visual do botão Sponsor; testes offline conferem os 12 cenários e as
  configurações de cliente publicadas. Nada disso substitui o registro com data de cada
  conferência, que continua pendente.
- OAuth 2.1 no modo HTTP como resource server (issue #116), sem cobrança: com
  `MCP_OAUTH_ISSUER` e `MCP_OAUTH_RESOURCE_URL`, o servidor valida access tokens JWT de um
  provedor externo contra o JWKS do emissor (assinatura, emissor, audiência, validade e
  escopos de `MCP_OAUTH_ESCOPOS`), serve os metadados do recurso (RFC 9728) e recusa com
  401/403 no formato da RFC 6750. O servidor não emite tokens nem tem contas ou planos; o
  `MCP_TOKEN` já configurado continua valendo ao lado do OAuth, nenhuma ferramenta ficou atrás
  de pagamento e o modo local (stdio) continua gratuito e completo. Provedor real e cliente
  MCP com login ainda não foram testados de ponta a ponta.
- Badges e seção "Onde o projeto aparece" nos dois READMEs: PyPI, downloads, estrelas,
  licença, OpenSSF Scorecard e M8ven no topo, e os endereços do registro oficial de
  servidores MCP, do Glama (nota A) e do M8ven (Verified Publisher), com o aviso de que
  downloads e clones incluem automação e não são contagem de usuários.

## [0.19.0] - 2026-12-27

### Adicionado

- Ferramenta `dossie_convenio` (issue #111): um convênio pelo id, número, número original ou
  número do processo numa resposta só, com dados do convênio (órgão concedente, convenente,
  objeto, tipo de instrumento, situação, vigência e município/UF de destino), valores (total,
  repasse, contrapartida e liberado, cada um com o campo de origem declarado), emendas
  relacionadas e situação do convenente nos cadastros de sanções cabíveis ao documento. Mais
  de um convênio no recorte — ou página por ler na resolução — devolve os candidatos, sem
  escolha automática. O percentual liberado só aparece quando numerador e denominador existem
  no mesmo registro e são comparáveis; valor ausente ou zerado recusa o percentual mantendo os
  absolutos lidos, e seção vazia vem declarada como vazia, nunca como zero inventado. Alertas
  descritivos e verificáveis — vigência encerrada com liberação parcial, convênio vigente sem
  liberação registrada, liberado acima do total informado, convenente em cadastro de sanções —
  sempre com o dado que os sustenta e sem conclusão sobre o convênio. Falha parcial por seção
  declarada, exportação em Markdown e CSV por seções, bloco `fonte` com todas as consultas e
  `cruzamento_sugerido` quando o registro traz o código IBGE do município ou o CNPJ do
  convenente. Limites declarados na resposta e nos READMEs: a API não prova a execução física
  do objeto nem o resultado da prestação de contas, liberação registrada não é obra ou serviço
  entregue e ausência de emenda localizada não prova que o convênio não teve origem
  parlamentar. Novo roteiro pronto "Conferir convênio". O servidor passa a 37 ferramentas
  (34 dedicadas e 3 genéricas) e 7 roteiros.

## [0.18.0] - 2026-12-27

### Adicionado

- Simetria com os projetos irmãos (preco-na-bomba-mcp, escola-da-minha-cidade-mcp e
  siconfi-mcp): nova ferramenta `cobertura_e_metodologia` — cobertura do catálogo de 133
  consultas por grupo, consultas restritas e descontinuadas, lista de municípios do pacote,
  chave, limites de requisições, frescor, método, limitações declaradas e projetos irmãos, sem
  consultar a API nem pedir chave, exportável em Markdown e CSV — e bloco estruturado
  `cruzamento_sugerido` nas respostas cujo recorte é um município (código IBGE, com as
  consultas sugeridas nos três irmãos) ou um CNPJ (consultas no Preço na Bomba, que só fazem
  sentido para posto ou revenda). Mais de um identificador no recorte traz também
  `cruzamentos_sugeridos`, CPF nunca gera cruzamento, identificador inválido não vira
  sugestão e o bloco vai dentro da exportação. O servidor passa a 36 ferramentas (33 dedicadas
  e 3 genéricas; até 38 no modo HTTP com a chave por usuário).

- Exemplo de uso nos READMEs (português e inglês) para montar, a partir do
  `panorama_emendas` exportado em CSV (`ano=2026`, `agrupar_por="destino"`,
  `incluir_relacionados=false`, `paginas=20`), um mapa de emendas por município parecido
  com a referência visual externa <https://orcamentobrasileiro.com.br/emendas/mapa/>,
  agrupando por `localidadeDoGasto` e `nomeAutor` e somando `valorPago` para as bolhas,
  com `valorEmpenhado` e `valorLiquidado` ao lado, sem misturar etapas. Os limites vão
  declarados no exemplo: resposta parcial cobre só os registros lidos, não é cópia fiel
  do mapa citado (pagamentos por favorecido × localidade do gasto e etapas de execução)
  e o valor indicado não é devolvido pela API nem deve ser inventado.
- Correção dos alertas corrigíveis do OpenSSF Scorecard: dependências das rotinas
  do GitHub Actions e da imagem Docker fixadas por versão e hash
  (`requirements-dev.txt` e `requirements.txt`, instaladas com
  `pip install --require-hashes`), imagem base `python:3.12-slim` fixada por
  digest e pacote rodando do código-fonte copiado na imagem, análise estática
  com CodeQL (`codeql.yml`) e fuzzing com ClusterFuzzLite sobre os conversores
  puros (`fuzz/valores_fuzzer.py`). A política de segurança ganha o endereço
  direto do relato privado e os prazos de divulgação. Os alertas de critério
  (Code-Review, Maintained, Branch-Protection e CII-Best-Practices) ficam
  documentados no `SECURITY.md` como limitação de projeto de mantenedor único.
- Publicação da imagem Docker também no Docker Hub (item 19 do roadmap): a rotina
  `docker.yml` passa a publicar a mesma imagem, com as mesmas tags (versão e `latest`) e
  arquiteturas (amd64 e arm64), no GHCR e no Docker Hub, entrando neste último com os segredos
  `DOCKERHUB_USERNAME` e `DOCKERHUB_TOKEN` do repositório. Sem os segredos, o passo do Docker
  Hub é pulado com aviso no log e a publicação no GHCR segue normal. Os READMEs trazem os dois
  endereços da imagem e o passo a passo da conta e do token para o mantenedor.
- Apoio pelo Patreon ativado (item 22 do roadmap): arquivo `.github/FUNDING.yml` com o campo
  `patreon: gersonamorim`, para o botão Sponsor aparecer no repositório. Os READMEs (português
  e inglês) trazem a seção de apoio com o link da página e o registro de que o apoio é
  voluntário e nenhuma funcionalidade depende dele.

## [0.17.0] - 2026-12-26

### Adicionado

- Ferramenta `execucao_orcamentaria` (issue #93): orçamento da despesa de um órgão num ano
  (LOA inicial e orçamento atualizado) confrontado com empenhado, liquidado e pago, com
  percentual por etapa sobre o orçamento atualizado e saldo após o empenho apenas quando ano
  e recorte coincidem dos dois lados, sem página faltante nem falha. Recorte por função,
  subfunção, programa ou ação vem `comparavel: false`, com os motivos e sem percentual nem
  saldo — a consulta de despesas por funcional-programática não filtra órgão —, e orçamento
  atualizado zero ou ausente também recusa o percentual, mantendo os valores absolutos lidos.
  O ano corrente é marcado como execução em andamento, as maiores ações e programas do
  recorte vêm dos registros de orçamento lidos e o campo `executado` da consulta de
  orçamento não é apresentado como liquidado nem pago. Aceita `formato="markdown"` ou
  `"csv"`, com seções de resumo, orçamento, despesas e maiores ações/programas. O servidor
  passa a 35 ferramentas (32 dedicadas e 3 genéricas).

## [0.16.0] - 2026-12-25

### Adicionado

- Ferramenta `dossie_licitacao` (issue #92): uma licitação pelo id ou pelo número do processo
  numa resposta só, com dados da licitação, itens licitados, participantes, contratos
  relacionados e empenhos, cada seção com registros, páginas lidas e totais dos registros
  lidos. Falha, seção vazia ou mais páginas por ler vêm declarados por seção, sem derrubar as
  outras. Alertas descritivos e verificáveis — participante único, contrato sem empenho
  localizado nas páginas lidas e diferença entre valor estimado e contratado quando os dois
  campos existem — sempre com o dado que os motivou e sem conclusão sobre a compra. O número
  máximo de requisições é limitado e documentado (3 × `paginas` + 2). Aceita
  `formato="markdown"` ou `"csv"`, com uma seção por parte. Novo roteiro pronto "Investigar
  licitação". O servidor passa a 34 ferramentas (31 dedicadas e 3 genéricas) e 6 roteiros.

## [0.15.0] - 2026-12-25

### Adicionado

- Ferramenta `panorama_emendas` (issue #91): emendas parlamentares por ano, autor, número,
  código, tipo, função/subfunção, destino (UF/município) e favorecido, com totais separados
  por etapa da execução (empenhado, liquidado, pago e restos), ranking por autor, destino ou
  tipo e convênios, parcerias e documentos relacionados, com falha parcial declarada. Cada
  emenda conta uma única vez nos totais, mesmo repetida entre páginas ou consultas. A API não
  devolve o valor indicado da emenda: ele vem vazio e explicado, nunca substituído por outra
  etapa. O recorte por destino é feito sobre a localidade do gasto dos registros lidos e o de
  favorecido por interseção de códigos, porque as consultas do catálogo não combinam esses
  filtros; os dois recortes vêm declarados na resposta. Aceita `formato="markdown"` ou `"csv"`,
  com seções por etapa, ranking, emendas e relacionados. Novo roteiro pronto "Emendas
  parlamentares". O servidor passa a 33 ferramentas (30 dedicadas e 3 genéricas) e 5 roteiros.

## [0.14.0] - 2026-12-24

### Alterado

- Compatibilidade: Codex testado de verdade em 24/12/2026 (codex-cli 0.164.0-alpha.9),
  seguindo exatamente a configuração `config.toml` publicada no README — o Codex subiu o
  servidor 0.13.0 via `uvx`, listou as 32 ferramentas, respondeu à consulta local
  `buscar_municipio` sem chave e devolveu o erro claro de chave não configurada numa
  consulta que exige chave. O teste foi pelo cliente MCP do próprio Codex, sem chave real e
  sem sessão autenticada do modelo. VS Code e Cursor seguem marcados como não testados, e a
  versão/data dos clientes Claude continua a registrar (issue #47).

## [0.14.0] - 2026-12-24

### Adicionado

- Pedido de estrela no GitHub na resposta do conector (item 21 do roadmap): uma única vez por
  sessão, na quinta resposta com sucesso, num campo separado (`apoio_ao_projeto`), fora dos
  dados e do bloco `fonte`, e nunca dentro de uma exportação em Markdown ou CSV — exportações
  e erros nem contam para a frequência. `PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA=0` desliga. A
  exibição à pessoa depende de o cliente repassar o aviso, ainda não verificado nos clientes
  reais (issue #47).

## [0.13.0] - 2026-12-24

### Adicionado

- Ferramentas de comparação entre períodos (`comparar_gastos_orgao` e
  `comparar_periodos_municipio`): gastos de um órgão entre dois anos
  (empenhado, liquidado e pago) e transferências/benefícios de um município
  entre dois meses (só totais, sem listar beneficiários), com variação
  absoluta e percentual por indicador. Período aberto, consulta que falhou ou
  página faltante vem em alertas e omite o percentual, que também não é
  calculado sobre base zero. Aceitam `formato="markdown"` ou `"csv"`, com
  seção de comparação, e o número máximo de requisições é limitado e
  documentado. Novo roteiro pronto "Comparar períodos".
- Seção "Projetos irmãos" nos dois READMEs, citando o
  [preco-na-bomba-mcp](https://github.com/gersonfreire/preco-na-bomba-mcp) —
  os preços de combustíveis e GLP da pesquisa semanal da ANP — como projeto
  irmão deste: tabela mercado × Estado, as perguntas que a dupla responde
  pelo CNPJ do fornecedor/revenda e a instalação conjunta dos dois
  conectores. É a seção espelhada da que já existia nos READMEs do projeto
  irmão, agora que o MVP dele está publicado.

## [0.12.0] - 2026-12-24

### Adicionado

- Ferramenta `panorama_municipio`: junta numa resposta o dinheiro federal de um município num
  mês — transferências da União (total, por tipo e por órgão), totais de Novo Bolsa Família,
  BPC, Pé-de-Meia e Gás do Povo (só totais, sem listar beneficiários) e maiores favorecidos de
  recursos recebidos. Aceita o código IBGE ou o nome com a UF, o mês é opcional (padrão: mês
  anterior) e cada parte é consultada separadamente: se uma falhar, as outras vêm, com a falha
  nos alertas e na trilha de auditoria. Aceita `formato="markdown"` ou `"csv"`, com uma seção
  por parte. O roteiro "Dinheiro federal no município" passou a usar essa ferramenta.

## [0.11.0] - 2026-12-24

### Adicionado

- Cache de respostas de consultas repetidas, só em memória e separado por chave de API, para não
  gastar o limite de requisições da chave: órgãos SIAFI/SIAPE por 24 horas; consultas restritas,
  de sanções, de servidores e com documento de pessoa por 2 minutos; as demais por 10 minutos.
  Erros nunca são guardados. O bloco `fonte` marca `"cache": true` com o horário da consulta
  original, inclusive na exportação em Markdown/CSV. `PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS`
  define um tempo único para todas as consultas e `0` desliga o cache.

## [0.10.0] - 2026-12-24

### Adicionado

- Imagem Docker pronta publicada a cada release no GitHub Container Registry
  (`ghcr.io/gersonfreire/mcp-portal-transparencia`, amd64 e arm64, tags da versão e `latest`),
  para rodar o modo HTTP com um só `docker run`, sem instalar Python. A imagem roda com usuário
  não-root e traz verificação de saúde em `/health`.

## [0.9.1] - 2026-12-24

### Segurança

- Endurecimento da cadeia de publicação: atestações de procedência no PyPI, SBOM anexado à
  release, ações do GitHub Actions fixadas por SHA com atualização automática pelo Dependabot
  e selo OpenSSF Scorecard no README.

## [0.9.0] - 2026-12-23

### Adicionado

- Exportação em Markdown e CSV nas ferramentas combinadas: `dossie_fornecedor`,
  `verificar_sancoes` e `resumir_consulta` aceitam `formato="markdown"` ou `"csv"`, com uma
  seção por parte da resposta (no CSV, uma tabela só com a coluna `secao`), fonte, parâmetros
  e falhas parciais dentro do próprio conteúdo. `beneficios_por_municipio` também aceita o
  parâmetro, exportando só os totais do programa no município e mês.

## [0.8.0] - 2026-12-23

### Adicionado

- Ferramenta `buscar_municipio`: acha o código IBGE de 7 dígitos pelo nome e pela UF
  ("Vitória, ES", "vitoria es"), com e sem acento, numa lista de municípios do IBGE
  guardada no pacote (fonte e data no arquivo, regenerável por
  `scripts/gerar_municipios.py`), sem consultar a API. Nome repetido devolve os
  candidatos com a UF, sem escolher um.

## [0.7.1] - 2026-12-23

### Alterado

- Descrições das 28 ferramentas de consulta mais ricas: cada uma diz o que a ferramenta faz,
  quando usar, quando não usar (apontando a ferramenta vizinha) e um exemplo de pergunta, sem
  mudança de comportamento, de parâmetros ou de esquema.

## [0.7.0] - 2026-12-22

### Adicionado

- Exportação de relatório em Markdown e CSV: parâmetro `formato` em 17 ferramentas de
  lista, com fonte e parâmetros dentro do relatório e aviso quando a exportação é
  parcial (próxima página presente ou corte pelo limite de tamanho da resposta). O
  padrão continua JSON, sem mudança nas respostas atuais, e a chave de API nunca aparece
  no conteúdo exportado.

## [0.6.0] - 2026-12-22

### Adicionado

- Bloco `fonte` com trilha de auditoria em cada resposta de consulta: endpoint, parâmetros
  sem a chave, URL para repetir a consulta fora do servidor, horário, registros e, nas
  ferramentas que combinam várias consultas, as falhas parciais listadas. A chave de API
  nunca aparece no bloco nem nas mensagens de erro.

## [0.5.5] - 2026-12-22

### Adicionado

- Exemplos de perguntas e tabela de compatibilidade no README: três exemplos em linguagem
  comum ligados aos roteiros prontos e tabela só com os clientes efetivamente testados
  (Claude Desktop, Claude Code e Claude por conector personalizado), com transporte, chave
  por usuário por link seguro e limitações; VS Code, Cursor e Codex seguem como não
  testados. Versão e data do teste de cada cliente ficam como pendência explícita a
  preencher no próximo teste.
- Checklist de conferência por release em `docs/checklist-de-release.md`, cobrindo README,
  `server.json`, PyPI e registro oficial de servidores MCP antes e depois do merge do PR
  de versão.

## [0.5.4] - 2026-12-22

### Adicionado

- Política de suporte e plano de continuidade publicados em `SUPPORT.md`: versões com
  correção, onde relatar erro, sugestão e falha de segurança, tempo de resposta esperado sem
  prazo garantido, o que acontece se o mantenedor ficar indisponível, o passo a passo de
  passagem de manutenção e o critério para reavaliar a governança. O README linka o documento
  na seção "Contribuindo".

## [0.5.3] - 2026-12-22

### Adicionado

- README curto em inglês (`README.en.md`) e configurações prontas para VS Code, Cursor e
  Codex, marcadas como não testadas; Claude Desktop e Claude Code seguem como os clientes
  testados. Descrição curta unificada do pacote e do registro de servidores MCP.
- Relatório de validação contra a API real publicado em `docs/validacao-api-real.md`, com
  resumo estruturado em `docs/validacao-api-real.json`: rodada de 21/12/2026 com 26 casos,
  24 sucessos e nenhum erro, incluindo uma consulta restrita respondida. A amostra não
  equivale a validar as 133 consultas uma a uma.
- Revisão de segurança do modo HTTP registrada em `docs/seguranca-http.md`, com os limites
  conhecidos do desenho atual e um plano de resposta a incidentes para quem opera um servidor
  para outras pessoas. README e `SECURITY.md` deixam explícito que não há OAuth próprio,
  contas por usuário nem auditoria de segurança independente.
- Documento de uso responsável em `docs/uso-responsavel.md`: termos e limites da API de
  Dados da CGU com link para a fonte oficial, responsabilidades de quem consulta, de quem
  opera um servidor para outras pessoas e do projeto, e o cuidado com dado pessoal público
  pela LGPD, sem promessa de conformidade jurídica.

### Alterado

- Rotina semanal contra a API real ampliada para 11 testes, com resumo da rodada publicado
  e um único alerta quando ela falha, sem repetir o aviso toda semana.
- Endurecimentos no modo HTTP e nas mensagens de erro, com testes novos para as proteções
  descritas no README.

## [0.5.2] - 2026-12-21

### Adicionado

- Catálogo atualizado para a especificação oficial atual da API: de 121 para 133 consultas.
  Entraram Auxílio Brasil "disponibilizado" (beneficiário por município e por CPF/NIS),
  Auxílio Reconstrução (por município, beneficiário por município e por CPF/NIS — incluindo
  o programa `auxilio-reconstrucao` em `beneficios_por_municipio`) e o grupo de emendas e
  convênios (apoios, convênios, favorecido, parcerias, planos de trabalho e a relação
  convênio → emendas), cada consulta com resumo próprio.

### Alterado

- Parâmetros conforme a especificação oficial: em `/bpc-por-cpf-ou-nis`, `codigo` passou a
  opcional e entrou `codigoRepresentanteLegal`; `/convenios/numero` ganhou `pagina`
  obrigatório; `/emendas/documentos/{codigo}` ganhou os filtros opcionais `codigoApoiador`,
  `codigoFavorecido`, `localidadeGasto` e `numeroConvenio`.
- Contagens de consultas atualizadas no README e nos testes. A conferência do catálogo contra
  a API oficial não encontra diferenças.

## [0.5.1] - 2026-12-19

### Adicionado

- Seção "Na mídia" no README, com o link do artigo da ALT Digital LATAM de 17/12/2026,
  "Servidor MCP abre 121 consultas do Portal da Transparência para agentes de IA".
- Roadmap em fases com o plano para atender as considerações do artigo — validação contra a API
  real com resultados publicados, testes de integração contínua, revisão de segurança do modo
  HTTP, termos de uso da CGU e LGPD, governança e suporte, adoção e compatibilidade — com uma
  issue para cada frente (#13 a #18).

### Alterado

- README atualizado para o estado atual do projeto: versão, contagem de ferramentas (28 de
  consulta e, no modo HTTP com a chave por usuário, 2 de configuração) e a nova seção "Estado do
  projeto e validação", separando o que os testes e as rotinas cobrem do que ainda não está
  provado. A validação ampla contra a API real, com relatório publicado, continua sendo a
  issue #13.
- Verificação com a API real executada com sucesso em 19/12/2026 pela rotina
  `Teste contra a API real`, com a chave guardada como segredo do repositório.
- Tabela de versões com suporte do `SECURITY.md` atualizada para a linha 0.5.x.

## [0.5.0] - 2026-12-16

### Adicionado

- Roteiros prontos no menu do cliente MCP (prompts do protocolo): "Investigar fornecedor", "Gastos de
  um órgão" e "Dinheiro federal no município". Cada um pede os dados necessários e encadeia as
  ferramentas certas.
- Roadmap detalhado, com o que já existe e quando cada melhoria fica pronta.

## [0.4.1] - 2026-12-16

### Corrigido

- `buscar_orgao` não achava órgãos na API real: o filtro de descrição da API não encontra parte do
  nome (como "saúde"). Agora a ferramenta tenta também em maiúsculas e, se nada aparecer, procura na
  lista completa de órgãos do sistema, que fica guardada em memória por um dia.

### Alterado

- Rotinas do GitHub Actions nas versões das ações que rodam em Node.js 24 (`checkout@v5`,
  `setup-python@v6`, `upload-artifact@v6`, `download-artifact@v7`).

## [0.4.0] - 2026-12-16

### Adicionado

- Chave de API de cada usuário no modo HTTP (`MCP_CHAVE_POR_USUARIO=1`): as ferramentas
  `configurar_chave` e `esquecer_chave` e a página de entrada da chave, com link de uso único. A
  chave não passa pela conversa, fica só na memória ligada à sessão MCP e é conferida na API antes de
  ser aceita.
- Limite de requisições separado para cada chave de usuário.
- `/health` informa se a chave por usuário está ligada.
- `ROADMAP.md` com as próximas melhorias propostas e o que já foi feito.
- `glama.json` com o mantenedor do projeto, para confirmar a autoria do conector no diretório Glama.

### Alterado

- Com a chave por usuário ligada, o modo HTTP mantém sessões e responde por SSE; sem ela, continua
  *stateless* com respostas JSON.

## [0.3.0] - 2026-12-16

### Adicionado

- Guia `docs/publicar-no-registro-mcp.md` para publicar no registro oficial de servidores MCP.
- Ferramenta `dossie_fornecedor`: cadastro, sanções, contratos e recursos recebidos de um CNPJ numa
  só resposta, com alertas (sanção encontrada, mais páginas, parte que falhou).
- `scripts/conferir_catalogo.py` e a rotina semanal `Conferir catálogo com a API oficial`, que abre
  uma issue quando o Swagger oficial muda.
- Testes contra a API real (`pytest -m api_real`) e a rotina semanal `Teste contra a API real`, que
  usa o segredo `PORTAL_TRANSPARENCIA_API_KEY` do repositório e não faz nada sem ele.

## [0.2.0] - 2026-12-16

### Adicionado

- Valores em reais que a API manda como texto (`"1.234,56"`) passam a vir como número, e cada
  lista traz `totais` com a soma dos campos de dinheiro. `PORTAL_TRANSPARENCIA_VALORES_NUMERICOS=0`
  volta ao comportamento anterior.
- Ferramenta `buscar_orgao`: acha o código SIAFI ou SIAPE de um órgão pelo nome, com e sem acento.
- Ferramenta `resumir_consulta`: junta várias páginas de uma consulta e soma por um campo.
- Proteção do modo HTTP: `MCP_SEGREDO_URL` (endpoint em `/mcp/<segredo>`) e `MCP_TOKEN`
  (`Authorization: Bearer`). Fora de `127.0.0.1` o servidor não inicia sem uma delas, a menos que
  `MCP_PERMITIR_SEM_AUTENTICACAO=1`.
- Publicação no PyPI pelo GitHub Actions (trusted publishing) e `server.json` para o registro
  oficial de servidores MCP. Instalação com `uvx mcp-portal-transparencia`.
- Documentação de projeto: `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`,
  modelos de issue e de pull request.
- Regras de contribuição somente por pull request, `CODEOWNERS` e testes automáticos no GitHub
  Actions (Python 3.10 e 3.12).
- README: avisos de projeto não oficial e de versão inicial, seção "Uso responsável e LGPD" e seção
  "Projetos relacionados".

### Alterado

- Deploys HTTP já existentes fora de `127.0.0.1` precisam definir `MCP_SEGREDO_URL` ou `MCP_TOKEN`.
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

[Não lançado]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.29.0...HEAD
[0.29.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.28.0...v0.29.0
[0.28.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.27.0...v0.28.0
[0.27.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.26.0...v0.27.0
[0.26.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.25.0...v0.26.0
[0.25.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.9.1...v0.10.0
[0.9.1]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.5.5...v0.6.0
[0.5.5]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.5.4...v0.5.5
[0.5.4]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.5.3...v0.5.4
[0.5.3]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.4.1...v0.5.0
[0.4.1]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/gersonfreire/mcp-portal-transparencia/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/gersonfreire/mcp-portal-transparencia/releases/tag/v0.2.0
[0.1.0]: https://github.com/gersonfreire/mcp-portal-transparencia/releases/tag/v0.1.0
