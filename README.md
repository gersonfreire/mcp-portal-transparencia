# MCP do Portal da Transparência

**Português (documentação completa)** · [English (short version)](README.en.md)

<!-- mcp-name: io.github.gersonfreire/mcp-portal-transparencia -->

[![PyPI](https://img.shields.io/pypi/v/mcp-portal-transparencia)](https://pypi.org/project/mcp-portal-transparencia/) [![Downloads](https://img.shields.io/pypi/dm/mcp-portal-transparencia)](https://pypi.org/project/mcp-portal-transparencia/) [![Estrelas no GitHub](https://img.shields.io/github/stars/gersonfreire/mcp-portal-transparencia)](https://github.com/gersonfreire/mcp-portal-transparencia) [![Licença MIT](https://img.shields.io/github/license/gersonfreire/mcp-portal-transparencia)](LICENSE)

[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/gersonfreire/mcp-portal-transparencia/badge)](https://securityscorecards.dev/viewer/?uri=github.com/gersonfreire/mcp-portal-transparencia) [![M8ven Score](https://m8ven.ai/badge/mcp/gersonfreire-mcp-portal-transparencia-9aamyj?v=3a94649b62dce44ff82a1f2ee4960cb3)](https://m8ven.ai/mcp/gersonfreire-mcp-portal-transparencia-9aamyj?s=readme)

> **Projeto independente e não oficial.** Não tem vínculo com a Controladoria-Geral da União (CGU)
> nem com o Portal da Transparência. Usa apenas a API pública de dados que a CGU disponibiliza.
>
> **Versão 0.28.0 (01/01/2027).** Projeto jovem e em evolução rápida: já tem chave de API por usuário,
> roteiros prontos e uma rodada de validação contra a API real publicada, mas ainda não há
> validação em uso contínuo nem auditoria de segurança independente. Veja [Estado do projeto e validação](#estado-do-projeto-e-validação)
> e relate problemas nas issues.

Servidor MCP (Model Context Protocol) em Python para a
[API de Dados do Portal da Transparência](https://portaldatransparencia.gov.br/api-de-dados)
do Governo Federal (CGU). Com ele, o Claude (ou outro cliente MCP) consulta despesas, contratos,
licitações, convênios, servidores, sanções, emendas parlamentares, viagens, cartões de pagamento,
benefícios sociais, órgãos e dados de pessoas físicas e jurídicas.

- 46 ferramentas na versão publicada 0.28.0, sendo 43 dedicadas e 3 genéricas que cobrem as 133
  consultas GET do catálogo (a 37ª é `dossie_convenio`, lançada na 0.19.0; `trilha_do_recurso` e
  `dispensas_repetidas` saíram na 0.21.0; `como_obter_chave`, a 40ª, saiu na 0.22.0;
  `o_que_mudou_na_cidade`, a 41ª, saiu na 0.25.0; e as 4 ferramentas do vigia local de
  novidades da cidade saíram na 0.26.0; e o painel visual da cidade saiu na 0.27.0, sem
  ferramenta nova; e o calendário do dinheiro federal na cidade
  (`calendario_dinheiro_federal_cidade`), a 46ª ferramenta, saiu na 0.28.0; e a
  concentração de fornecedores federais na cidade
  (`concentracao_fornecedores_cidade`), a 47ª ferramenta, aguarda release): as de
  consulta seguem somente leitura, e criar/conferir/remover vigia gravam só o arquivo
  local de vigias. No modo HTTP com a chave
  por usuário ligada, somam-se 2 ferramentas de configuração (`configurar_chave` e
  `esquecer_chave`), totalizando até 49 ferramentas expostas.
- 9 roteiros prontos (prompts MCP) no menu do cliente: primeira pergunta guiada, investigar
  fornecedor, gastos de um órgão, dinheiro federal no município, emendas parlamentares, investigar
  licitação, conferir convênio, obter a chave da API e comparar períodos.
- Dossiê de fornecedor: cadastro, sanções, contratos e recursos recebidos de um CNPJ numa só resposta.
- Dossiê da licitação: dados, itens, participantes, contratos relacionados e empenhos de uma
  compra pelo id ou processo, com totais, alertas descritivos e falha parcial por seção.
- Dossiê do convênio: concedente, convenente, objeto, situação, vigência, valores (total,
  repasse, contrapartida e liberado, com o percentual liberado só quando comparável), emendas
  relacionadas e sanções do convenente, pelo id, número, número original ou processo, com
  candidatos sem escolha automática e falha parcial por seção.
- Trilha do recurso: emenda → convênio ou contrato → empenho → liquidação → pagamento →
  beneficiário final numa só resposta, montada só com os vínculos que as consultas oficiais
  devolvem, com linha do tempo, valores por etapa sem misturar empenhado, liquidado e pago,
  lacunas declaradas e candidato ambíguo sem escolha automática. Ausência de vínculo na consulta
  não prova ausência na realidade, e o valor indicado da emenda não é devolvido pela API.
- Dispensas repetidas: padrões de contratação sem licitação de um órgão num período — mesmo
  fornecedor repetido por dispensa ou inexigibilidade, distribuição dos valores em relação ao
  limite de referência (art. 75 da Lei 14.133/2021, valores de 2026 pelo Decreto 12.807/2025,
  substituível na chamada), frequência, intervalos e objetos semelhantes agrupados com método
  declarado, com a trilha documental de cada caso e explicações legítimas possíveis. Padrão
  repetido não prova fracionamento nem irregularidade.
- Panorama do município: transferências da União, totais de benefícios sociais e maiores
  favorecidos de um município num mês, numa só resposta.
- O que mudou na minha cidade (`o_que_mudou_na_cidade`): resumo mensal de mudanças em
  transferências da União por grupo e benefícios sociais por programa, comparado ao mês
  anterior e ao mesmo mês do ano anterior, com as maiores mudanças, o que não mudou de
  forma relevante, cartão compartilhável curto (até 700 caracteres, com fonte e link da
  vitrine dos projetos) e roteiro de acompanhamento para cidadão, auditor independente e
  sociedade civil organizada. Transferências e benefícios nunca são somados entre si,
  beneficiários são somados dentro de cada programa (uma pessoa pode estar em mais de um)
  e seção vazia ou indisponível vem declarada, nunca como zero nem como estabilidade.
  Variação mensal não prova irregularidade, causa nem tendência.
- Calendário do dinheiro federal na minha cidade (`calendario_dinheiro_federal_cidade`,
  46ª ferramenta, lançado na 0.28.0; issue #148): em quais meses do ano as
  transferências da União ao município se concentram, mês a mês, com participação de
  cada mês no total dos meses fechados comparáveis (fórmula declarada), maior mês, três
  maiores meses, último trimestre, composição do maior mês por grupo e comparação com o
  ano anterior só nos meses comparáveis dos dois anos. Benefícios sociais (Novo Bolsa
  Família, BPC, Pé-de-Meia e Gás do Povo) vêm em série separada, com o total só nos meses
  em que os quatro programas têm dado e a série de cada programa ao lado; transferências
  e benefícios nunca são somados. Mês vazio, com falha, aberto, futuro ou com mais
  páginas por ler fica fora do total e nunca vira zero; percentual é omitido com base
  zero, negativa ou parcial. Cartão compartilhável de até 700 caracteres e roteiro de
  perguntas para cidadão, auditor independente e sociedade civil organizada sobre a
  concentração de fim de ano, sem afirmar irregularidade: calendário é fato a perguntar.
  Exportação Markdown/CSV com fonte e limites. Sem previsão de repasse futuro, score de
  risco nem ranking de municípios.
- Concentração de fornecedores federais na minha cidade
  (`concentracao_fornecedores_cidade`, 47ª ferramenta, aguardando release; issue
  #144): quanto dos recursos recebidos por favorecidos com CNPJ do município num
  período (padrão: 12 meses até o último mês fechado) ficou com os 5/10 maiores
  fornecedores, com número de fornecedores, índice de concentração HHI e fórmula
  declarada, denominador explícito (pessoa física e outro código fora do
  denominador, contados na cobertura), maiores fornecedores com CNPJ para
  cruzamento, empate no corte sinalizado, cartão compartilhável de até 700
  caracteres e roteiro de perguntas (fato da fonte, lacuna, documento a pedir) para
  cidadão, auditor independente e sociedade civil organizada. Percentual e HHI são
  omitidos com base zero, negativa ou parcial (mais páginas por ler, período aberto,
  falha ou seção vazia), e ausência nunca vira zero nem "sem concentração". O recorte
  é o município do favorecido informado pela fonte, não prova do local de execução;
  CNPJ inclui empresas, entidades e entes públicos com CNPJ. Exportação
  Markdown/CSV com fonte e limites. Sem ranking de "suspeitos", score de risco nem
  recomendação de investigação contra empresa específica: concentração é fato a
  perguntar, não prova.
- Painel visual da cidade (MCP App; lançado na 0.27.0, issue #145): em clientes com
  suporte à extensão MCP Apps, `panorama_municipio` e `o_que_mudou_na_cidade` mostram
  um painel interativo na conversa — seletores de município, UF e mês, transferências
  da União por grupo e benefícios sociais por programa em seções separadas (nunca
  somados), meses comparados com denominador, maiores mudanças, o que não mudou,
  seções indisponíveis declaradas, fonte, período e parcialidade visíveis e botão de
  copiar o cartão textual exatamente como veio. O painel lê os mesmos campos da
  resposta textual, sem cálculo novo, sem recurso externo nem rastreamento, e a chave
  da API nunca é exibida nem pedida nele. Sem suporte ao painel, nada muda: a resposta
  textual continua completa. Limite honesto: testado sem internet (registro do recurso
  e das ferramentas, documento e renderização sobre respostas sintéticas), ainda não
  num cliente MCP Apps real; nenhum cliente é declarado como testado para o painel.
- Vigia local de novidades da minha cidade (lançado na 0.26.0;
  `criar_vigia_cidade`, `listar_vigias_cidade`, `conferir_vigias_cidade` e
  `remover_vigia_cidade`): acompanhar um município sem conta, sem cadastro e sem alerta
  automático. A pessoa cadastra o recorte (transferências por grupo, benefícios por
  programa — Novo Bolsa Família, BPC, Pé-de-Meia e Gás do Povo — e limiar opcional de
  variação em % ou em R$) num arquivo JSON local configurável
  (`PORTAL_TRANSPARENCIA_VIGIAS_CIDADE`, padrão `dados/vigias-cidade.json`), confere
  quando quiser e recebe só o que mudou desde a última leitura guardada, em estado
  declarado: linha de base (primeira conferência), novidade, sem novidade relevante ou
  indisponível/parcial. Cartão compartilhável de até 700 caracteres só quando houver
  novidade, com fonte, meses e link da vitrine. Nenhum dado sai da máquina além das
  consultas à API oficial, a chave nunca vai para o arquivo de vigias e a defasagem
  mensal da fonte vem declarada em toda resposta.
- Emendas parlamentares: autor, destino e execução por etapa (empenhado, liquidado, pago e
  restos) numa só resposta, com ranking e convênios, parcerias e documentos relacionados. A API
  não devolve o valor indicado da emenda, e a resposta diz isso em vez de trocar uma etapa por
  outra.
- Comparação entre períodos: gastos de um órgão entre dois anos e transferências/benefícios de
  um município entre dois meses, com variação absoluta e percentual e os limites da comparação
  explícitos (período aberto, falha ou página faltante omite o percentual).
- Execução orçamentária: orçamento de um órgão (LOA e atualizado) confrontado com empenhado,
  liquidado e pago, com percentual por etapa e saldo só quando ano e recorte coincidem.
- Chave da API sem procurar na documentação: perguntar "como obtenho a chave?" ou "como
  configuro a chave?" chama `como_obter_chave` (ou o roteiro *Obter a chave da API*), que
  devolve o passo a passo completo — cadastro em
  https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email com conta gov.br nível
  prata ou ouro, configuração local pela variável `PORTAL_TRANSPARENCIA_API_KEY` e no HTTP
  com chave por usuário por `configurar_chave`/`esquecer_chave`, o que funciona sem chave e
  os cuidados. Não consulta a API nem pede chave.
- Cobertura e método numa ferramenta só (`cobertura_e_metodologia`, sem consultar a API nem
  pedir chave) e, nas respostas com município ou CNPJ, o bloco `cruzamento_sugerido` com o
  identificador e as consultas sugeridas nos projetos irmãos — a mesma simetria dos outros três
  conectores. Nenhum servidor chama o outro.
- Valores em reais chegam como número (`1234.56`, não `"1.234,56"`), com totais em cada lista.
- Cada resposta de consulta traz o bloco `fonte`: as consultas feitas à API (endpoint,
  parâmetros, URL, data/hora e registros), incluindo as que falharam — dá para citar e repetir
  a consulta fora do servidor.
- Listas e respostas combinadas (dossiê, sanções, resumo agrupado) exportáveis em Markdown e
  CSV (`formato="markdown"` ou `"csv"`), com fonte e parâmetros no próprio conteúdo e aviso
  quando a exportação é parcial.
- Transportes `stdio` (Claude Desktop, Claude Code) e HTTP `streamable-http` (conector personalizado).
- Respeita os limites de requisição do Portal, junta páginas e devolve erros em português claro.
- Por padrão, a chave da API vem de variável de ambiente e nada é gravado em disco; a
  única exceção é o arquivo local de vigias da cidade, criado só quando a pessoa pede
  um vigia (apagar o arquivo apaga todas as vigias).
- Opcional no modo HTTP: cada usuário informa a própria chave numa página do servidor, fora da
  conversa (`configurar_chave`). A chave fica só na memória, ligada à sessão MCP, com limite de
  requisições próprio e validade padrão de 8 horas; `esquecer_chave` a apaga na hora.
- No modo HTTP, fora da própria máquina o servidor se recusa a iniciar sem uma proteção: token
  compartilhado (`Authorization: Bearer`), caminho secreto ou OAuth 2.1 de um provedor externo
  (`MCP_OAUTH_*`, só validação de access tokens, sem cobrança), salvo dispensa explícita de quem
  opera. Token e caminho secreto são compartilhados por quem os conhece — não são contas por
  usuário.

## ⭐ Se você baixar ou usar, deixe uma estrela

Se este projeto for útil para você, **dê uma estrela no repositório no GitHub**:
<https://github.com/gersonfreire/mcp-portal-transparencia>

É rápido, não custa nada e ajuda outras pessoas a encontrar o projeto — e quem mantém a saber
que ele está sendo usado.

Para quem usa pelo conector e nunca passa por aqui, o servidor inclui esse pedido uma única vez
por sessão — na quinta resposta com sucesso, num campo separado (`apoio_ao_projeto`), fora dos
dados e do bloco `fonte`, e nunca dentro de uma exportação em Markdown ou CSV. A exibição à
pessoa depende de o cliente repassar o aviso, o que ainda não foi verificado nos clientes reais
(issue #47). Quem opera o servidor ou não quer o aviso desliga com
`PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA=0`.

## Apoie a manutenção pelo Patreon

Quem quiser apoiar a manutenção com um valor mensal pode fazê-lo pelo Patreon:
<https://www.patreon.com/gersonamorim>. O apoio é voluntário e nenhuma funcionalidade depende
dele: o servidor continua gratuito e completo para quem não apoiar, e a estrela acima segue
sendo a forma imediata de ajudar.

## Estado do projeto e validação

A versão atual é a **0.28.0**, de 01/01/2027 (histórico completo no [CHANGELOG.md](CHANGELOG.md)).
Desde a primeira versão, o projeto ganhou proteção do modo HTTP, pacote no PyPI, dossiê de
fornecedor, conferência semanal do catálogo, chave de API por usuário e roteiros prontos.

O que já está coberto por testes e rotinas:

- Testes automatizados com a API simulada, sem chave nem internet, rodando no GitHub Actions em
  Python 3.10 e 3.12 a cada push na `main` e em pull requests.
- Testes contra a API real (`pytest -m api_real`), fora da rodada normal: conferem o formato das
  respostas — não os valores, que mudam com o tempo — em 12 cenários com recortes estáveis
  (órgãos, despesas, contratos, emendas, benefícios, transferências, convênios, sanções,
  pessoa jurídica, `buscar_orgao`, `dossie_fornecedor` e `dossie_convenio`), algumas dezenas de requisições por
  rodada, bem abaixo do limite por minuto. A rotina semanal `Teste contra a API real` roda
  esses testes no GitHub Actions com o segredo da chave configurado no repositório, publica um
  resumo com quantos rodaram, passaram e a duração, e não roda em pull requests. Se a rodada
  falhar, ela abre ou atualiza uma única issue de alerta, comentando só quando o conjunto de
  falhas muda, e fecha o alerta quando volta a passar.
- Conferência semanal do catálogo de 133 consultas contra a documentação oficial (Swagger) da API,
  com abertura de issue quando algo muda.
- Rodada de validação contra a API real publicada em
  [docs/validacao-api-real.md](docs/validacao-api-real.md): em 21/12/2026, com a versão 0.5.2,
  foram 26 casos executados, 24 sucessos e 0 erros (taxa de erro de 0,0%), latência mediana das
  ferramentas de 377 ms e uma consulta restrita respondida. Dois casos voltaram sem itens para os
  filtros da amostra e um caso levou 95,3 s com novas tentativas; o relatório traz a tabela
  completa, os limites observados e as instruções para repetir a rodada com a própria chave.

O que ainda **não** está provado:

- A rodada publicada é uma amostra de 26 casos em um único dia; ela não equivale a validar as
  133 consultas uma a uma nem o uso contínuo por várias pessoas ao mesmo tempo.
- Não houve auditoria de segurança independente do modo HTTP. A revisão registrada das superfícies
  do modo HTTP, seus limites e o plano de resposta a incidentes estão em
  [docs/seguranca-http.md](docs/seguranca-http.md); as proteções também estão resumidas em
  [Proteção do endpoint](#proteção-do-endpoint) e
  [Chave de cada usuário](#chave-de-cada-usuário-opcional). Falhas de segurança devem ser relatadas
  pelo canal privado descrito em [SECURITY.md](SECURITY.md).

Ou seja: dá para usar e testar, com a chave fora da conversa e os limites do Portal respeitados,
mas trate o projeto como jovem. Se algo falhar na API real, abra uma issue com a ferramenta, os
parâmetros (sem a chave) e o erro recebido.

## Ferramentas

| Ferramenta | O que faz |
|---|---|
| `listar_endpoints` | Lista as consultas do catálogo, com filtro por palavra ou grupo |
| `descrever_endpoint` | Mostra parâmetros, obrigatórios e formatos de uma consulta |
| `consultar_endpoint` | Chama qualquer GET documentado, validando os parâmetros |
| `consultar_pessoa_juridica` | Registro de um CNPJ |
| `consultar_pessoa_fisica` | Registro de um CPF ou NIS |
| `dossie_fornecedor` | Junta numa resposta o cadastro, as sanções, os contratos (vigentes, por órgão, mais recentes) e os recursos recebidos no ano de um CNPJ, com alertas |
| `panorama_municipio` | Junta numa resposta as transferências da União, os totais de Novo Bolsa Família, BPC, Pé-de-Meia e Gás do Povo e os maiores favorecidos de um município num mês (código IBGE ou nome com UF), com alertas; painel visual da cidade em clientes MCP Apps |
| `comparar_gastos_orgao` | Compara empenhado, liquidado e pago de um órgão entre dois anos, com variação absoluta e percentual |
| `comparar_periodos_municipio` | Compara transferências e totais de benefícios de um município entre dois meses, com variação absoluta e percentual |
| `o_que_mudou_na_cidade` | Resumo mensal de mudanças do município (mês anterior e mesmo mês do ano anterior): maiores mudanças, o que não mudou, cartão compartilhável e roteiro de acompanhamento; painel visual da cidade em clientes MCP Apps |
| `calendario_dinheiro_federal_cidade` | Calendário do ano do município (padrão: último ano fechado): transferências e benefícios mês a mês em séries separadas, participação de cada mês, concentração (maior mês, três maiores, último trimestre), comparação com o ano anterior, cartão e roteiro de perguntas; lançado na 0.28.0 |
| `concentracao_fornecedores_cidade` | Concentração de fornecedores federais no município num período (padrão: 12 meses fechados): participação dos 5/10 maiores com CNPJ, índice HHI com fórmula, denominador e cobertura explícitos, cartão e roteiro de perguntas; aguardando release |
| `criar_vigia_cidade` / `listar_vigias_cidade` / `conferir_vigias_cidade` / `remover_vigia_cidade` | Vigia local de novidades da cidade (lançado na 0.26.0): criar, listar, conferir e remover vigias por município e recorte num arquivo JSON local, sem conta nem alerta automático; a conferência diz só o que mudou desde a última leitura |
| `verificar_sancoes` | Procura um CPF/CNPJ em CEIS, CNEP e, conforme o tipo, CEPIM, CEAF e acordos de leniência |
| `listar_sancoes` | Consulta um cadastro de sanções com filtros |
| `listar_contratos` | Contratos por órgão, UG e período |
| `contratos_do_fornecedor` | Contratos de um CPF/CNPJ |
| `consultar_contrato` | Detalhe de um contrato, com itens, aditivos, apostilamentos e documentos |
| `listar_licitacoes` / `consultar_licitacao` | Licitações por órgão e período, ou pelo ID |
| `dossie_licitacao` | Uma licitação pelo id ou processo: itens, participantes, contratos relacionados e empenhos, com totais e alertas descritivos |
| `listar_convenios` | Convênios e transferências voluntárias |
| `dossie_convenio` | Um convênio pelo id, número, número original ou processo: dados, valores com percentual liberado só quando comparável, emendas relacionadas e sanções do convenente |
| `trilha_do_recurso` | A cadeia emenda → convênio/contrato → empenho → liquidação → pagamento → beneficiário final, só com vínculos da fonte e lacunas declaradas |
| `dispensas_repetidas` | Padrões de contratação sem licitação de um órgão: fornecedor repetido, valores perto do limite de referência, intervalos e objetos semelhantes, sem acusação |
| `despesas_por_orgao` | Despesa empenhada, liquidada e paga por órgão no ano |
| `execucao_orcamentaria` | Orçamento do órgão (LOA e atualizado) × empenhado, liquidado e pago, com percentual por etapa e saldo só no mesmo recorte |
| `despesas_por_favorecido` | Empenhos, liquidações ou pagamentos a um favorecido (API restrita) |
| `recursos_recebidos` | Recursos federais recebidos por favorecido num período |
| `transferencias` | Transferências da União num mês |
| `listar_emendas` | Emendas parlamentares |
| `panorama_emendas` | Emendas por ano, autor, tipo, destino (UF/município) e favorecido: totais por etapa, ranking e convênios, parcerias e documentos relacionados |
| `listar_servidores` / `remuneracao_servidor` | Servidores federais e remuneração mensal |
| `listar_viagens` | Viagens a serviço de um órgão |
| `gastos_cartao_pagamento` | Gastos com CPGF, CPCC e CPDC |
| `beneficios_por_municipio` | Novo Bolsa Família, BPC, Pé-de-Meia, Gás do Povo e outros por município e mês |
| `listar_orgaos` | Códigos SIAFI e SIAPE para usar nos filtros |
| `buscar_orgao` | Acha o código de um órgão pelo nome ("saúde", "polícia federal"), com e sem acento |
| `buscar_municipio` | Acha o código IBGE de um município pelo nome e UF ("Vitória, ES"), com e sem acento, numa lista do IBGE guardada no pacote |
| `resumir_consulta` | Junta várias páginas de uma consulta e soma por um campo, como "quanto cada fornecedor recebeu" |
| `notas_fiscais` | Notas fiscais emitidas contra órgãos federais |
| `cobertura_e_metodologia` | Cobertura do catálogo por grupo, chave, limites, frescor, limitações e projetos irmãos, sem consultar a API |
| `como_obter_chave` | Passo a passo para obter a chave gratuita da API (cadastro com conta gov.br prata ou ouro) e configurá-la no uso local ou no HTTP com chave por usuário, com o que funciona sem chave e os cuidados; sem consultar a API |
| `configurar_chave` / `esquecer_chave` | Guarda ou apaga a chave de API de quem está na conversa, por um link seguro (só no modo HTTP, com `MCP_CHAVE_POR_USUARIO=1`; veja [Usar a sua própria chave](#usar-a-sua-própria-chave-de-api)) |

### Roteiros prontos

Além das ferramentas, o conector oferece roteiros que aparecem no menu de comandos do cliente MCP,
como o Claude Desktop. Quem usa escolhe o roteiro, informa os dados pedidos e o roteiro já encadeia
as ferramentas certas.

| Roteiro | Pede | O que faz |
|---|---|---|
| Primeira pergunta guiada | Município (nome com UF ou código IBGE) e, se quiser, o mês | Comece por aqui: dinheiro federal no município escolhido, com fonte, mês de referência e limites declarados; sem chave, explica como obtê-la |
| Investigar fornecedor | CNPJ e, se quiser, o ano | Dossiê da empresa, detalhe das sanções e órgãos com que mais contrata |
| Gastos de um órgão | Nome ou código do órgão e, se quiser, o ano | Despesa empenhada, liquidada e paga, maiores fornecedores e cartão de pagamento |
| Dinheiro federal no município | Código IBGE (7 dígitos) e mês | Transferências da União, totais de benefícios sociais e maiores favorecidos |
| Emendas parlamentares | Parlamentar ou bancada, ano e destino opcionais | Emendas do autor no ano, com execução por etapa, principais destinos e relacionados |
| Investigar licitação | Id ou número do processo | Itens, participantes, contratos relacionados e empenhos, com totais e alertas |
| Conferir convênio | Id, número, número original ou processo | Valores liberados, vigência, situação, emendas relacionadas e sanções do convenente |
| Obter a chave da API | — | Passo a passo para obter a chave gratuita e configurá-la no uso local ou no HTTP com chave por usuário |
| Comparar períodos | Órgão ou município e dois períodos | Variação entre dois anos de um órgão ou dois meses de um município, com os limites da comparação |

### Exemplos de perguntas

Depois de conectar, dá para perguntar em linguagem comum. Exemplos, um por roteiro
pronto — troque pelos seus dados; nenhum exemplo usa dado pessoal:

- **Fornecedor:** "Investigue o CNPJ 00.000.000/0001-00: ele tem sanções no CEIS ou no
  CNEP? Com quais órgãos federais ele mais contrata?" — usa o roteiro *Investigar
  fornecedor*.
- **Gastos de um órgão:** "Quanto o Ministério da Saúde empenhou, liquidou e pagou em
  2025? Quais foram os maiores fornecedores?" — usa o roteiro *Gastos de um órgão*.
- **Dinheiro federal no município:** "Quanto a União transferiu para o município de
  código IBGE 3205309 em novembro de 2026, e quanto foi de benefícios sociais?" — usa o
  roteiro *Dinheiro federal no município*.
- **Emendas:** "Quais emendas o deputado Exemplo indicou em 2026 para o Espírito Santo?
  Quanto foi empenhado, liquidado e pago, e o que virou convênio?" — usa o roteiro *Emendas
  parlamentares*.
- **Licitação:** "Detalhe a licitação 67890: o que foi licitado, quem participou, quem
  venceu, por quanto e quanto já foi empenhado?" — usa o roteiro *Investigar licitação*.
- **Convênio:** "Confira o convênio 123456: para quem foi, quanto foi liberado do total,
  está vigente, em que situação está e veio de qual emenda?" — usa o roteiro *Conferir
  convênio*.
- **Comparar períodos:** "O Ministério da Educação gastou mais em 2025 ou em 2024? E
  Vitória-ES recebeu mais transferências em outubro de 2026 ou de 2025?" — usa o roteiro
  *Comparar períodos*.
- **O que mudou:** "O que mudou em Vitória-ES em outubro de 2026?" — usa
  `o_que_mudou_na_cidade`, com cartão compartilhável e o que não mudou.
- **Calendário do dinheiro federal:** "Em quais meses Vitória-ES recebeu mais
  transferências da União em 2026? E os benefícios se concentram no fim do ano?" — usa
  `calendario_dinheiro_federal_cidade`, com as séries separadas e o cartão.
- **Vigia da cidade:** "Acompanhe Vitória-ES, só o FPM e o Novo Bolsa Família, e me
  avise quando eu conferir se variar mais de 10%" — usa `criar_vigia_cidade`; depois,
  uma vez por mês, "Tem novidade nas cidades que acompanho?" usa
  `conferir_vigias_cidade`.
- **Execução orçamentária:** "O Ministério da Educação executou quanto do orçamento
  atualizado de 2025? Quanto foi empenhado, liquidado e pago, e qual o saldo após o
  empenho?" — usa `execucao_orcamentaria`.
- **Mapa de emendas:** "Monte um mapa parecido com o de
  <https://orcamentobrasileiro.com.br/emendas/mapa/> (referência visual externa, não faz
  parte deste projeto) com as emendas de 2026 por município" — o agente chama
  `panorama_emendas` com `ano=2026`, `agrupar_por="destino"`,
  `incluir_relacionados=false`, `paginas=20` e `formato="csv"`, agrupa a seção "Emendas"
  do CSV por `localidadeDoGasto` e `nomeAutor` e soma `valorPago` para o tamanho das
  bolhas, mostrando `valorEmpenhado` e `valorLiquidado` ao lado, sem misturar etapas.
  Localidade sem município fica fora do mapa, e o relatório cita o bloco `fonte`.
  Repetindo com `formato="markdown"`, sai o relatório com totais, ranking e fonte.
  Limites honestos: se a resposta vier `parcial: true` ou `pode_haver_mais: true`, o mapa
  cobre só os registros lidos, não o país inteiro; `uf_destino` e `municipio_destino`
  recortam os registros já lidos e não ampliam a leitura; não é cópia fiel do mapa citado
  — aquele declara pagamentos por favorecido, com a bolha no município de quem recebeu,
  enquanto `panorama_emendas` usa a localidade do gasto e as etapas de execução; e a API
  não devolve o valor indicado da emenda, que não deve ser inventado nem trocado pelo
  empenhado.

As respostas vêm da API de Dados do Portal da Transparência no momento da pergunta; o
servidor não copia nem guarda a base. Se uma consulta voltar vazia ou parcial, a resposta
diz isso — confira sempre na fonte oficial antes de publicar um número.

Formatos aceitos nas ferramentas dedicadas: datas `DD/MM/AAAA` ou `AAAA-MM-DD`; mês `AAAAMM`,
`AAAA-MM` ou `MM/AAAA` (o servidor converte para o que cada consulta exige); CPF e CNPJ com ou sem
pontuação. Na ferramenta genérica os parâmetros vão com os nomes e formatos da própria API.

Listas: cada página da API traz um bloco de registros. O parâmetro `paginas` (até 20) junta várias
páginas seguidas. Quando `proxima_pagina` vem preenchida, pode haver mais resultados.

Valores: campos de dinheiro (`valor`, `empenhado`, `pago`, `remuneracao...` etc.) que a API manda como
texto no formato brasileiro são convertidos para número. Cada lista traz `totais` com a soma desses
campos nos itens devolvidos (não no total da consulta, quando há mais páginas). Para receber o texto
original, defina `PORTAL_TRANSPARENCIA_VALORES_NUMERICOS=0`.

Fonte: toda resposta de consulta traz o bloco `fonte`, com o link da documentação oficial da API e
a lista das consultas feitas para montar aquela resposta — endpoint, parâmetros (nunca a chave, que
vai só no cabeçalho), URL completa, data/hora e quantos registros cada uma devolveu. Páginas
seguidas da mesma consulta viram uma entrada só, com a página inicial e quantas foram lidas. Nas
ferramentas que juntam várias consultas, como o dossiê de fornecedor e a verificação de sanções, as
que falharam aparecem na lista com o erro, e o bloco traz o total em `falhas`: falha parcial não
fica escondida. Com o que o bloco informa dá para repetir a consulta fora do servidor, com a
própria chave.

Exportação: as ferramentas de lista e as combinadas (`dossie_fornecedor`, `verificar_sancoes`,
`resumir_consulta`, `panorama_municipio`, `panorama_emendas`, `dossie_licitacao`,
`dossie_convenio`, `trilha_do_recurso`, `dispensas_repetidas`,
`comparar_gastos_orgao`, `comparar_periodos_municipio`, `o_que_mudou_na_cidade`,
`calendario_dinheiro_federal_cidade`, `concentracao_fornecedores_cidade`,
`conferir_vigias_cidade`, `execucao_orcamentaria` e
`cobertura_e_metodologia`) aceitam `formato="markdown"` ou `formato="csv"` (o padrão é
`"json"`, sem mudança). O texto exportável vai no campo `conteudo`, pronto para salvar como
arquivo, e o bloco `fonte` continua na resposta. O Markdown é um relatório com título, parâmetros
da consulta, fonte, totais e a tabela de registros — cola direto num documento. Nas combinadas,
cada parte da resposta vira uma seção com a própria tabela (alertas, cadastro, cada cadastro de
sanções, contratos, recursos; grupos e totais no resumo), e falha de uma parte aparece como seção
com o erro e no aviso de parcialidade. O CSV tem
cabeçalho estável (objetos aninhados viram colunas com ponto, como `orgao.nome`), separador
vírgula e números crus, sem formatação de moeda (decimal em ponto); nas combinadas é uma tabela
só, com a coluna `secao` dizendo de onde cada registro veio. As linhas começadas por `#`
no topo trazem a fonte e podem ser apagadas ou ignoradas na leitura (ex.:
`pandas.read_csv(..., comment="#")`). A exportação traz os registros das páginas lidas: quando
pode haver mais páginas (`proxima_pagina`) ou o limite de tamanho da resposta
(`PORTAL_TRANSPARENCIA_MAX_CARACTERES`, padrão 60.000 caracteres) corta registros, a resposta traz
`parcial: true` e o aviso vai dentro do próprio conteúdo, dizendo quantos registros entraram.
Comparação entre períodos: `comparar_gastos_orgao` faz uma consulta por ano (até `paginas`
páginas cada, no máximo 40 requisições) e `comparar_periodos_municipio` faz, por mês, uma
consulta de transferências (até `paginas` páginas) e uma por programa (no máximo 48
requisições); o limitador do servidor respeita o limite por minuto da chave. A variação
percentual não é calculada sobre base zero nem sobre amostra parcial (período aberto, consulta
que falhou ou página faltante): nesses casos ela vem vazia, com o motivo, e a variação absoluta
continua disponível sobre os registros lidos.
O que mudou na cidade: `o_que_mudou_na_cidade` consulta três meses (referência, anterior e
mesmo mês do ano anterior), por mês uma consulta de transferências (até `paginas` páginas) e
uma por programa (no máximo 72 requisições com o padrão de 5 páginas). Mudança relevante é
variação de pelo menos 5% sobre a base e pelo menos R$ 1.000,00 (ou 10 beneficiários somados);
abaixo disso a linha vai para "o que não mudou". O cartão compartilhável tem no máximo 700
caracteres, traz cidade, meses comparados, as três maiores mudanças, fonte e link da vitrine,
sem linguagem acusatória e sem recomendação. Limite honesto: a comparação mensal descreve os
registros lidos e não prova irregularidade, causa nem tendência — pode refletir calendário de
pagamento, revisão de valores ou mudança de metodologia que a API não sinaliza.
Calendário do dinheiro federal: `calendario_dinheiro_federal_cidade` consulta dois anos
mês a mês (meses futuros não são consultados), por mês uma consulta de transferências (até
`paginas` páginas) e uma por programa — no máximo 216 requisições com o padrão de 5 páginas;
o limitador do servidor respeita o limite por minuto da chave. A participação de cada mês é
o valor do mês dividido pelo total dos meses fechados comparáveis do mesmo ano e da mesma
série; se algum mês fechado veio vazio, com falha ou com mais páginas por ler, a base é
parcial e todo percentual da série é omitido, mantidos os valores absolutos lidos. A
comparação com o ano anterior usa só os meses comparáveis dos dois anos e o percentual do
período só aparece quando eles cobrem todos os meses fechados do ano pedido. Consultas
mensais idênticas são agrupadas numa entrada só do bloco `fonte` (meses consultados e URL
com `{mesAno}`), para a trilha de 120 consultas não estourar o limite de tamanho da
resposta; falha continua individual. Limite honesto: concentração mensal descreve os
registros lidos e não prova irregularidade, causa nem tendência, nem prevê repasse futuro.
Concentração de fornecedores: `concentracao_fornecedores_cidade` faz uma consulta de
recursos recebidos do período (até `paginas` páginas, padrão 10) com filtro pelo
município do favorecido e soma por CNPJ; o denominador é essa soma, com pessoa física
e outro código contados fora dele. Participação dos 5/10 maiores e HHI só aparecem
com a base completa e positiva: mais páginas por ler, período aberto, falha, seção
vazia, valor negativo ou registro sem valor omitem percentual e índice, mantidos os
valores absolutos lidos. Limite honesto: a consulta de contratos não tem filtro de
município, então o recorte é o município do favorecido, não o local de execução; e
CNPJ inclui entidades e entes públicos, que a fonte não separa de fornecedor.
Painel visual da cidade (MCP App, lançado na 0.27.0, issue #145): em clientes com
suporte à extensão MCP Apps (`io.modelcontextprotocol/ui`), `panorama_municipio` e
`o_que_mudou_na_cidade` declaram `_meta.ui.resourceUri` para o recurso
`ui://portal-transparencia/painel-cidade.html` (`text/html;profile=mcp-app`, documento
único e autossuficiente, sem recurso externo nem rastreamento). O painel mostra, dentro
da conversa, seletores de município, UF e mês; no panorama, transferências da União por
grupo e por órgão, benefícios por programa (Novo Bolsa Família, BPC, Pé-de-Meia e Gás
do Povo, com beneficiários somados dentro de cada programa) e maiores favorecidos; no
que mudou, as comparações contra o mês anterior e contra o mesmo mês do ano anterior,
com denominador do percentual, maiores mudanças, o que não mudou e seções
indisponíveis. Fonte, período, registros lidos e parcialidade ficam visíveis;
transferências e benefícios aparecem em seções separadas e nunca são somados no
painel; seção vazia ou indisponível é declarada como tal, nunca como zero nem como
estabilidade; aumento/queda sempre com palavra e sinal, nunca só por cor; e o botão de
copiar usa o `cartao_compartilhavel` exatamente como veio, quando a resposta o traz.
Os seletores chamam as próprias ferramentas pelo cliente (`tools/call`) e o painel lê
os mesmos campos da resposta textual (`structuredContent`), sem cálculo novo e sem
número que a ferramenta não declare; a chave da API nunca é exibida nem pedida no
painel. Acessibilidade: rótulos nos campos, navegação por teclado, foco visível,
contraste nos temas claro e escuro e aviso para leitores de tela. Sem suporte ao
painel, nada muda: a resposta textual continua completa. Limite honesto: o painel foi
testado sem internet (registro do recurso e das ferramentas, documento e renderização
sobre respostas sintéticas com seção vazia, falha parcial e cartão), mas **ainda não
foi testado num cliente MCP Apps real**; nenhum cliente é declarado como testado para
o painel.
Vigia local da cidade: `criar_vigia_cidade` guarda município, recorte (grupos de
transferência e/ou programas; omitir um dos dois acompanha todos, lista vazia exclui a
seção) e limiar opcional (percentual e/ou em reais; sem limiar vale o critério padrão
de 5% e R$ 1.000,00, ou 10 beneficiários somados) num arquivo JSON local —
`PORTAL_TRANSPARENCIA_VIGIAS_CIDADE` ou o parâmetro `arquivo_vigias`, padrão
`dados/vigias-cidade.json`. `conferir_vigias_cidade` busca o mês mais recente com
dados localizados (procurando até 3 meses para trás, ou o mês informado), compara com
a última leitura guardada e declara o estado: `linha_de_base` na primeira conferência,
`novidade`, `sem_novidade_relevante` ou `indisponivel_parcial`; seção vazia ou com
falha nunca vira zero nem estabilidade, percentual é omitido com base zero, negativa
ou parcial, e a base de uma seção que falhou é preservada para a conferência seguinte.
Vigia guardada corrompida aparece como bloco indisponível com motivo, sem derrubar a
conferência das demais; arquivo inteiro ilegível não é sobrescrito. O cartão
compartilhável (até 700 caracteres) só sai com novidade. O vigia foi desenhado para
o uso local (`stdio`); no modo HTTP o arquivo fica no servidor de quem opera,
compartilhado entre sessões, e o caminho só vem da configuração de quem opera — o
parâmetro `arquivo_vigias` é recusado nesse modo. Roteiro de acompanhamento
mensal: crie o vigia uma vez, confira uma vez por mês (a fonte é mensal, com
defasagem declarada — conferir toda semana não traz mês novo), leia variação sem
concluir irregularidade, causa ou tendência, confira fonte e meses em
`panorama_municipio`/`o_que_mudou_na_cidade` e, quando algo chamar atenção, peça o
documento correspondente ao órgão responsável (ouvidoria ou Lei de Acesso à
Informação) e publique a resposta ao lado do número. A resposta traz esse roteiro
para cidadão, auditor independente e sociedade civil organizada, e aceita
`formato="markdown"` ou `"csv"` com fonte e parcialidade dentro do conteúdo.
Execução orçamentária: `execucao_orcamentaria` faz uma consulta de orçamento da despesa e
uma de despesas (até `paginas` páginas cada, no máximo 40 requisições). O denominador é o
orçamento atualizado — o autorizado após créditos e remanejamentos —, não a LOA inicial, que
vem ao lado para contexto: empenho reserva o dinheiro, liquidação reconhece a entrega e
pagamento é a saída do caixa, e o campo `executado` da consulta de orçamento não é liquidado
nem pago. Percentual por etapa e saldo após o empenho só aparecem quando orçamento e despesa
cobrem o mesmo ano e o mesmo recorte, sem página faltante nem falha; com recorte por função,
subfunção, programa ou ação a resposta vem `comparavel: false`, com os motivos e sem
percentual, porque a consulta de despesas por funcional-programática não filtra órgão (a
despesa lida cobre todos os órgãos). Orçamento atualizado zero ou ausente também recusa o
percentual, mantendo os valores absolutos lidos. O ano corrente é marcado como execução em
andamento. As maiores ações e programas são a quebra dos registros de orçamento lidos,
parcial quando há mais páginas.
Dossiê da licitação: `dossie_licitacao` resolve a licitação pelo id ou processo e lê até
`paginas` páginas de itens, participantes e empenhos, mais uma consulta de contratos
relacionados (no máximo 3 × `paginas` + 2 requisições; com o padrão de 5 páginas, 17). Se uma
seção falhar, vier vazia ou tiver mais páginas, a resposta declara isso por seção, e os alertas
(participante único, contrato sem empenho localizado nas páginas lidas, diferença entre valor
estimado e contratado) apontam o dado que os motivou, sem concluir nada sobre a compra.
Dossiê do convênio: `dossie_convenio` resolve o convênio por um único identificador (id,
número, número original ou processo) e lê até `paginas` páginas na resolução (pelo id, uma
consulta) e nas emendas relacionadas, mais até 3 páginas de cada cadastro de sanções cabível
ao documento do convenente (no máximo `paginas` + 13 requisições pelo id e 2 × `paginas` + 12
pelos outros identificadores; com o padrão de 5 páginas, 18 e 22). Mais de um convênio no
recorte — ou página por ler na resolução — devolve os candidatos, sem escolher pela pessoa.
O percentual liberado é o valor liberado sobre o valor total (ou celebrado, quando é esse o
campo do registro, declarado em `valores.campos`) e só aparece quando os dois valores existem
no mesmo registro e são comparáveis; valor ausente ou zerado recusa o percentual mantendo os
absolutos lidos, e seção vazia vem declarada como vazia, nunca como zero inventado. Alertas
(vigência encerrada com liberação parcial, vigente sem liberação registrada, liberado acima
do total, convenente em cadastro de sanções) apontam o dado que os motivou. Limites honestos:
a API informa valores e situação do instrumento, mas não prova a execução física do objeto
nem o resultado da prestação de contas — liberação registrada não é obra ou serviço entregue —
e ausência de emenda relacionada localizada não prova que o convênio não teve origem
parlamentar. Quando o registro traz o código IBGE do município ou o CNPJ do convenente, a
resposta traz o `cruzamento_sugerido` correspondente.

Nenhum relatório é guardado no servidor, e a chave nunca aparece no conteúdo exportado.
`beneficios_por_municipio` também aceita o parâmetro: exporta só os totais do programa no
município e mês (valor e quantidade de beneficiários), nunca a lista de beneficiários.

## 1. Obter a chave da API (gratuita)

1. Acesse https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email
2. Entre com sua conta gov.br nível prata ou ouro e cadastre o seu e-mail.
3. A chave chega por e-mail.

Guarde a chave como segredo, tratando-a como senha: ela é pessoal e intransferível e não deve
ser publicada em repositórios, issues ou páginas públicas. No uso local, ela vai na variável
`PORTAL_TRANSPARENCIA_API_KEY` e é enviada à API no cabeçalho `chave-api-dados`; no uso HTTP
com chave por usuário, ela é informada pela ferramenta `configurar_chave` (e removida com
`esquecer_chave`), fora da conversa. Sem a chave o servidor sobe normalmente: as consultas de
dados respondem explicando como obtê-la, e `como_obter_chave`, `listar_endpoints`,
`descrever_endpoint`, `buscar_municipio` e `cobertura_e_metodologia` funcionam sem chave. Na
conversa, basta perguntar "como obtenho a chave?" ou "como configuro a chave?".

### Limites da API

Segundo a página oficial: 400 requisições por minuto das 06:00 às 23:59, 700 por minuto das 00:00
às 05:59 (horário de Brasília) e 180 por minuto nas APIs restritas (por exemplo
`despesas/documentos-por-favorecido`, Bolsa Família antigo, Auxílio Emergencial e Seguro Defeso por
código). Exceder pode suspender a chave, então o servidor espera em vez de passar do limite e usa
90% de cada limite por padrão (`PORTAL_TRANSPARENCIA_FATOR_LIMITE`). Em HTTP 429 ele espera e tenta
de novo.

### Cache de respostas

Consultas repetidas são respondidas de um cache só em memória, sem gastar o limite da chave:
órgãos SIAFI/SIAPE por 24 horas; consultas restritas, de sanções, de servidores e com documento
de pessoa por 2 minutos; as demais por 10 minutos. O cache é separado por chave de API, erros
nunca são guardados e reiniciar o servidor apaga tudo. Quando a resposta vem do cache, o bloco
`fonte` traz `"cache": true` e o horário da consulta original. Para mudar o tempo de guarda de
todas as consultas, defina `PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS` com um número de segundos;
`0` desliga o cache.

## 2. Instalar e rodar localmente

Requer Python 3.10 ou mais novo.

### Instalação em um clique, por cliente

Sem montar JSON/TOML à mão. Antes dos botões, o passo da chave (detalhes na
[seção 1](#1-obter-a-chave-da-api-gratuita)):

1. Obtenha a chave gratuita em
   https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email (conta gov.br nível prata
   ou ouro; a chave chega por e-mail). Trate-a como senha: pessoal, intransferível e fora de
   repositórios, issues e páginas públicas.
2. Deixe a chave na variável `PORTAL_TRANSPARENCIA_API_KEY` do seu sistema, trocando
   `sua-chave` pela chave recebida — Windows (PowerShell):
   `$env:PORTAL_TRANSPARENCIA_API_KEY = "sua-chave"`; Linux/macOS:
   `export PORTAL_TRANSPARENCIA_API_KEY="sua-chave"`. Feche e reabra o cliente para ele
   enxergar a variável. Os botões abaixo leem a chave dessa variável: nenhuma chave real vai
   dentro do link (quem vê o link consegue decodificá-lo).
3. Com o [uv](https://docs.astral.sh/uv/) instalado (é o `uvx` que sobe o servidor), clique
   no botão do seu cliente e confirme a instalação na tela que ele abre:

[![Instalar no VS Code](https://img.shields.io/badge/VS_Code-Instalar_servidor-0098FF?style=for-the-badge&logo=visualstudiocode&logoColor=white)](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522portal-transparencia%2522%252C%2522type%2522%253A%2522stdio%2522%252C%2522command%2522%253A%2522uvx%2522%252C%2522args%2522%253A%255B%2522mcp-portal-transparencia%2522%255D%252C%2522env%2522%253A%257B%2522PORTAL_TRANSPARENCIA_API_KEY%2522%253A%2522%2524%257BPORTAL_TRANSPARENCIA_API_KEY%257D%2522%257D%257D)
[![Adicionar ao Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/en/install-mcp?name=portal-transparencia&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJtY3AtcG9ydGFsLXRyYW5zcGFyZW5jaWEiXSwiZW52Ijp7IlBPUlRBTF9UUkFOU1BBUkVOQ0lBX0FQSV9LRVkiOiIke2VudjpQT1JUQUxfVFJBTlNQQVJFTkNJQV9BUElfS0VZfSJ9fQ%3D%3D)

Os links seguem o formato oficial de cada editor e são conferidos por teste automatizado, que
decodifica os dois e compara com a configuração publicada abaixo; o clique dentro do VS Code e
do Cursor ainda **não foram testados** neste projeto (ver
[Compatibilidade](#compatibilidade)) — se usar, conte o resultado nas issues. Sem a chave
definida, o servidor sobe mesmo assim e as consultas de dados respondem explicando como
obtê-la; na conversa, perguntar "como obtenho a chave?" chama `como_obter_chave`.

Para os demais clientes, a configuração já vem gerada — é só copiar (trocando `sua-chave`
pela sua chave onde ela aparece):

| Cliente | Como instalar |
|---|---|
| Claude Desktop | Cole o bloco JSON de [Claude Desktop (stdio)](#claude-desktop-stdio) no `claude_desktop_config.json` e reinicie o aplicativo |
| Claude Code | Rode `claude mcp add portal-transparencia -e PORTAL_TRANSPARENCIA_API_KEY=sua-chave -- uvx mcp-portal-transparencia` |
| Codex | Rode `codex mcp add portal-transparencia --env PORTAL_TRANSPARENCIA_API_KEY=sua-chave -- uvx mcp-portal-transparencia` ou cole o bloco TOML de [Outros clientes](#outros-clientes-vs-code-cursor-e-codex) em `~/.codex/config.toml` |

Quem preferir gerar tudo de novo no terminal (links e configurações, sem chave real — o
script nem aceita chave como argumento): `python scripts/gerar_instalacao.py` (ou
`--cliente vscode|cursor|claude-desktop|claude-code|codex`). É esse script que gera os
links acima; os testes garantem que README e script não divergem.

### Pacote instalável `.mcpb` (Claude Desktop), com primeira pergunta guiada

Para quem não quer editar JSON/TOML nem montar comando: desde a 0.24.0, cada
release publica também o arquivo `mcp-portal-transparencia-<versão>.mcpb` (com o
`.sha256` ao lado, para conferir a soma de verificação) como asset da release no GitHub.
Na release atual, baixe `mcp-portal-transparencia-0.24.0.mcpb` em
https://github.com/gersonfreire/mcp-portal-transparencia/releases/tag/v0.24.0.
O pacote é gerado de forma reproduzível a partir do código da versão
por `python scripts/gerar_mcpb.py` (mesma entrada, mesmo arquivo, byte a byte), sem
nenhuma chave de API embutida.

O caminho é:

1. Baixe o `.mcpb` da release e confira a soma com o arquivo `.sha256` publicado ao lado.
2. Abra o arquivo com o Claude Desktop (duplo clique) e confirme a instalação na tela
   que ele abre. Não é preciso Python configurado: o pacote declara o tipo `uv` e o
   cliente prepara Python e dependências.
3. Na tela de configuração, informe a **sua** chave gratuita no campo protegido (obtenha
   em https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email, com conta gov.br
   nível prata ou ouro; a chave chega por e-mail). Trate-a como senha e nunca a cole na
   conversa. Pode deixar o campo vazio por enquanto: sem chave o servidor sobe,
   `buscar_municipio`, `listar_endpoints`, `descrever_endpoint` e
   `cobertura_e_metodologia` funcionam, e as consultas de dados respondem explicando como
   obter a chave (perguntar "como obtenho a chave?" chama `como_obter_chave`).
4. Faça a primeira pergunta pelo roteiro **Primeira pergunta guiada** no menu de comandos
   do cliente: informe o seu município (nome com UF, como "Vitória, ES", ou o código
   IBGE) e, se quiser, o mês. A resposta declara fonte, mês de referência e limites antes
   dos números. Em qualquer cliente MCP, o mesmo roteiro está disponível como
   `primeira_pergunta`.

Para atualizar, instale o `.mcpb` da versão nova por cima; para remover, desinstale a
extensão nas configurações do cliente (a chave guardada no campo protegido sai junto).
Os caminhos por `uvx`, Docker e configuração manual continuam equivalentes: o pacote não
é requisito e nenhuma ferramenta fica limitada nele.

Honestidade de compatibilidade: o pacote foi gerado e conferido localmente (estrutura,
manifest validado e servidor descompactado listando as ferramentas e os roteiros), mas a
instalação de verdade no Claude Desktop ainda **não foi testada** neste projeto — se
instalar, conte o resultado nas issues, inclusive se travar: é assim que o cliente entra
na tabela de compatibilidade. Outros clientes não são prometidos para este formato.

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

### Compatibilidade

Clientes efetivamente testados pelo projeto:

| Cliente | Transporte | Versão e data do teste | Chave por usuário (link seguro) | Limitações conhecidas |
|---|---|---|---|---|
| Claude Desktop | stdio | a registrar | Não se aplica (chave no ambiente) | — |
| Claude Code | stdio | a registrar | Não se aplica (chave no ambiente) | — |
| Claude (conector personalizado) | HTTP `streamable-http` | a registrar | Sim, com `MCP_CHAVE_POR_USUARIO=1` | Depende de o cliente abrir o link de configuração fora da conversa |
| Codex | stdio | codex-cli 0.164.0-alpha.9, 24/12/2026 | Não se aplica (chave no ambiente) | Teste sem chave e sem sessão autenticada do modelo (ver abaixo) |

A versão e a data do teste dos clientes Claude ainda não estão registradas nesta tabela —
pendência a preencher no próximo teste de cada um, sem estimar de memória.

VS Code e Cursor têm configuração pronta abaixo, seguindo a documentação oficial de cada
um, mas ainda **não foram testados** e por isso não entram na tabela. Se você usar um
deles, conte o resultado nas issues: é assim que um cliente entra na tabela.

### Outros clientes (VS Code, Cursor e Codex)

Em todas as configurações abaixo, o `uvx` precisa estar no PATH que o cliente enxerga, e a
chave é lida do ambiente onde o cliente permite, para não parar em arquivo que possa ser
versionado. As do VS Code e do Cursor seguem a documentação oficial de cada cliente, mas
ainda **não foram testadas** — se usar, conte o resultado nas issues.

**VS Code (stdio, não testado).** O VS Code atual lê o formato portátil `mcpServers` de
`~/.copilot/mcp-config.json` (todos os espaços de trabalho) ou de `.mcp.json` na raiz do projeto
(compartilhável com a equipe):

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

Configurações antigas gerenciadas pelo editor usam `.vscode/mcp.json` com a mesma entrada sob a
chave `"servers"` em vez de `"mcpServers"`; esse formato está depreciado no VS Code atual.

**Cursor (stdio, não testado).** Em `~/.cursor/mcp.json` (todos os projetos) ou
`.cursor/mcp.json` (um projeto):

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

**Codex (stdio, testado).** Testado em 24/12/2026 com o codex-cli 0.164.0-alpha.9 e a
configuração `config.toml` abaixo, exatamente como publicada: o Codex subiu o servidor
(versão 0.13.0, via `uvx`), listou as 32 ferramentas e respondeu à consulta local
`buscar_municipio` (Vitória/ES → código IBGE 3205309), que não exige chave; uma consulta
que exige chave (`listar_orgaos`) respondeu o erro claro de chave não configurada. O teste
foi feito pelo cliente MCP do próprio Codex, sem chave real e sem sessão autenticada do
modelo — uma conversa completa com o modelo ainda não foi verificada.

```bash
codex mcp add portal-transparencia --env PORTAL_TRANSPARENCIA_API_KEY=sua-chave -- uvx mcp-portal-transparencia
```

Ou direto em `~/.codex/config.toml`, repassando a chave do seu ambiente:

```toml
[mcp_servers.portal-transparencia]
command = "uvx"
args = ["mcp-portal-transparencia"]
env_vars = ["PORTAL_TRANSPARENCIA_API_KEY"]
```

## 3. Deploy (HTTP)

Por padrão o servidor HTTP é *stateless* e responde JSON, o que funciona bem atrás de proxy e em
plataformas como Render, Railway, Fly.io, Cloud Run ou uma VPS com Docker. Com a chave por usuário
ligada (veja abaixo), ele passa a manter sessões.

A imagem pronta é publicada a cada release no GitHub Container Registry
(`ghcr.io/gersonfreire/mcp-portal-transparencia`, para amd64 e arm64), então não é preciso
clonar nem instalar Python. A mesma imagem, com as mesmas tags (versão e `latest`) e
arquiteturas, também é publicada no Docker Hub
(`docker.io/gersonfreire/mcp-portal-transparencia`) assim que os segredos descritos em
"Publicação no Docker Hub (mantenedor)", abaixo, estiverem configurados; até lá, a release
publica só no GHCR e a rotina avisa no log.

```bash
docker run -d -p 8000:8000 \
  -e PORTAL_TRANSPARENCIA_API_KEY=sua-chave \
  -e MCP_SEGREDO_URL=um-valor-longo-e-aleatorio \
  -e MCP_ALLOWED_HOSTS=mcp.seudominio.com.br \
  ghcr.io/gersonfreire/mcp-portal-transparencia:latest
```

Confira se subiu com `curl http://127.0.0.1:8000/health`. Para fixar uma versão, troque `latest`
pela versão da release (por exemplo, `:0.9.1`). A imagem roda em modo HTTP por padrão; para o modo
stdio local, rode com `-i -e MCP_TRANSPORT=stdio` e sem `-p`, repassando a chave com
`-e PORTAL_TRANSPARENCIA_API_KEY=sua-chave`.

Quem preferir construir a própria imagem a partir do código:

```bash
docker build -t mcp-portal-transparencia .
```

Gere valores aleatórios com `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

**Publicação no Docker Hub (mantenedor).** A rotina `.github/workflows/docker.yml` já publica
nos dois registros; falta só a conta e o token, uma única vez:

1. Crie a conta no [Docker Hub](https://hub.docker.com/) — de preferência com o usuário
   `gersonfreire`, o mesmo do GitHub, para o endereço acima valer — e um repositório público
   chamado `mcp-portal-transparencia`.
2. No Docker Hub, em *Account settings → Personal access tokens*, crie um token de acesso com
   permissão de leitura e escrita (*Read & Write*). Copie o token na hora: ele só aparece uma
   vez.
3. No GitHub, em *Settings → Secrets and variables → Actions* deste repositório, crie os
   segredos `DOCKERHUB_USERNAME` (o usuário do Docker Hub) e `DOCKERHUB_TOKEN` (o token do
   passo anterior). Nenhuma credencial vai para o código.
4. Na release seguinte, a rotina entra no Docker Hub com esses segredos e publica a imagem com
   as mesmas tags do GHCR. Sem os segredos, ela pula o Docker Hub com um aviso no log e a
   publicação no GHCR segue normal.

### Proteção do endpoint

Quem souber a URL do servidor usa a sua chave da API e consome o seu limite. Por isso, quando o
servidor escuta fora da própria máquina (`MCP_HOST` diferente de `127.0.0.1`), ele **se recusa a
iniciar** sem uma destas proteções:

- `MCP_SEGREDO_URL`: o endpoint passa a ser `/mcp/<segredo>`. É o que funciona no conector
  personalizado do Claude, que não envia cabeçalhos de autenticação próprios. Trate a URL completa
  como uma senha.
- `MCP_TOKEN`: exige o cabeçalho `Authorization: Bearer <token>`. Serve para clientes que permitem
  configurar cabeçalhos (Claude Code, scripts, outros clientes MCP).
- OAuth 2.1 de um provedor externo (`MCP_OAUTH_ISSUER` + `MCP_OAUTH_RESOURCE_URL`): o servidor
  valida o access token JWT de quem chama contra o JWKS do emissor — assinatura, emissor,
  audiência, validade e escopos (`MCP_OAUTH_ESCOPOS`) — e anuncia o emissor no documento de
  metadados `/.well-known/oauth-protected-resource`, para o cliente MCP descobrir o login
  sozinho. O servidor não emite tokens nem tem contas ou cobrança: quem emite é o provedor de
  quem opera o serviço. Ligar o OAuth não quebra o `MCP_TOKEN` já configurado; os dois valem no
  mesmo cabeçalho. Nenhuma ferramenta fica atrás de pagamento, e o modo local (stdio) continua
  gratuito e completo, sem OAuth.

As duas podem ser usadas juntas; nesse caso, as duas são exigidas. Cada valor precisa ter pelo
menos 16 caracteres, mas para uso público gere pelo menos 32 bytes aleatórios — valores mais
curtos geram aviso na inicialização. Com `MCP_SEGREDO_URL` definido, o log de acesso do processo
fica desligado para o segredo não ir parar nos logs; logs de proxy e plataforma continuam sendo
responsabilidade de quem opera. O aplicativo não limita tentativas de autenticação: aplique limite
de taxa e alertas no proxy.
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
| `MCP_OAUTH_ISSUER` | vazio | Emissor OAuth externo; liga a validação de access tokens JWT |
| `MCP_OAUTH_RESOURCE_URL` | vazio | URL pública do endpoint; audiência esperada e recurso dos metadados |
| `MCP_OAUTH_AUDIENCE` | a do recurso | Audiência (`aud`) esperada, se diferente da URL do recurso |
| `MCP_OAUTH_JWKS_URL` | descoberta | Endereço das chaves do emissor, se a descoberta não servir |
| `MCP_OAUTH_ESCOPOS` | vazio | Escopos exigidos no token, separados por espaço ou vírgula |
| `MCP_OAUTH_ALGORITMOS` | `RS256,ES256` | Algoritmos de assinatura aceitos (só assimétricos) |
| `MCP_PERMITIR_SEM_AUTENTICACAO` | vazio | `1` para aceitar expor o servidor sem as duas acima |

Coloque HTTPS na frente (o provedor costuma fazer isso, ou um Nginx/Caddy).

Se for abrir o servidor para outras pessoas, prefira o OAuth de um provedor externo (acima) ou
autenticação num proxy na frente: o segredo na URL e o token são compartilhados por todos que os
conhecem. O servidor valida tokens OAuth, mas não emite tokens, não tem contas, planos ou
cobrança, e não houve auditoria de segurança independente dessas proteções. Um provedor real e
um cliente MCP com login ainda não foram testados de ponta a ponta; os testes do projeto cobrem
a validação com tokens assinados localmente.
Quem opera um servidor público também responde por mantê-lo atualizado, proteger os segredos do
deploy e acompanhar os logs sem expor chaves — o log de acesso é desligado quando há caminho
secreto ou chave por usuário justamente para segredos não irem parar nos logs. A revisão completa,
os limites conhecidos e o plano de resposta a incidentes estão em
[docs/seguranca-http.md](docs/seguranca-http.md).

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
sessões ficam fora dos logs do processo. O link em si é uma credencial temporária e aparece no
resultado da ferramenta, então trate-o como senha e não o compartilhe. Sem chave do usuário, vale a
chave do ambiente, se houver. Detalhes e limites em [docs/seguranca-http.md](docs/seguranca-http.md).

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
4. Deixe a autenticação em branco (neste caminho, quem protege é o segredo na URL) e salve. Não
   compartilhe essa URL.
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
| `PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS` | — | Tempo de guarda do cache de respostas, em segundos, para todas as consultas; `0` desliga. Sem a variável, vale a tabela por tipo de dado (órgãos 24 h; restritas, sanções, servidores e documento de pessoa 2 min; demais 10 min) |
| `PORTAL_TRANSPARENCIA_PEDIDO_ESTRELA` | `1` | `0` desliga o pedido de estrela no GitHub que aparece uma vez por sessão, na quinta resposta com sucesso, fora dos dados e do bloco `fonte` |
| `PORTAL_TRANSPARENCIA_VIGIAS_CIDADE` | `dados/vigias-cidade.json` | Arquivo JSON local das vigias de novidades da cidade (lançado na 0.26.0); apagar o arquivo apaga todas as vigias, e a chave da API nunca é gravada nele |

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

Os testes contra a API real conferem formato, não valores, em 12 cenários com recortes
estáveis reaproveitados da amostra de validação. Eles ainda não cobrem as 133
consultas nem carga com vários usuários. A amostra mais ampla de validação, com uma consulta
restrita, resultados da rodada de 21/12/2026 e instruções para repetir com a própria chave,
está em [docs/validacao-api-real.md](docs/validacao-api-real.md). Veja
[Estado do projeto e validação](#estado-do-projeto-e-validação).

## Estrutura

```
src/portal_transparencia_mcp/
  server.py      ferramentas MCP e inicialização (stdio/HTTP)
  roteiros.py    roteiros prontos (prompts MCP) que encadeiam as ferramentas
  cliente.py     cliente HTTP: validação, chave, novas tentativas e paginação
  fonte.py       limitações declaradas e cruzamento_sugerido para os projetos irmãos
  ratelimit.py   limites por minuto (diurno, noturno, APIs restritas)
  catalogo.py    leitura e busca no catálogo
  formatos.py    conversão de datas, meses e documentos
  valores.py     valores em reais para número, totais e agrupamentos
  exportacao.py  exportação de listas em Markdown e CSV, com a fonte
  servidor_http.py  app HTTP com token, caminho secreto e OAuth
  oauth.py         validação de access tokens JWT (resource server)
  chave_usuario.py  chave de cada usuário: link de uso único, página e guarda na memória
  config.py      variáveis de ambiente
  municipios.py  busca do código IBGE pelo nome, na lista guardada no pacote
  catalog.json   catálogo das consultas
  municipios.json lista de municípios do IBGE (fonte e data dentro do arquivo)
scripts/
  gerar_municipios.py  regenera a lista de municípios a partir da API de localidades do IBGE
  conferir_catalogo.py  compara o catálogo com o Swagger oficial
  validar_api_real.py   valida uma amostra contra a API real e gera o relatório público
  resumo_api_real.py    resume a rodada semanal de testes contra a API real
docs/
  validacao-api-real.md metodologia e resultados da validação contra a API real
  validacoes-reais.md   roteiro das validações reais pendentes (issue #115)
tests/           testes com a API simulada (e test_api_real.py, com a API real)
```

## Onde o projeto aparece

- **Página dos projetos:** https://gersonfreire.github.io/ — vitrine dos quatro servidores MCP de dados abertos
- **Registro oficial de servidores MCP:** `io.github.gersonfreire/mcp-portal-transparencia` (versão atual publicada)
- **Glama:** nota A na avaliação do diretório — https://glama.ai/mcp/servers/gersonfreire/mcp-portal-transparencia
- **M8ven:** Verified Publisher — https://m8ven.ai/mcp/gersonfreire-mcp-portal-transparencia-9aamyj

Downloads e clones incluem automação de diretórios e instaladores;
não são contagem de usuários.


## Projetos irmãos

Este projeto faz parte de um conjunto de quatro servidores MCP do mesmo
mantenedor, ligados pelo **código IBGE do município** e, onde existe, pelo
**CNPJ** do fornecedor ou da revenda. Os quatro citam-se mutuamente;
nenhum servidor chama o outro — quem cruza é o assistente, com os
conectores instalados lado a lado.

| Projeto | Responde |
|---|---|
| **Portal da Transparência** (`mcp-portal-transparencia`, este) | Quanto o governo federal pagou, a quem, e com que sanções (CGU) |
| **[Preço na Bomba](https://github.com/gersonfreire/preco-na-bomba-mcp)** | Quanto custa no mercado, por posto, cidade e semana (ANP) |
| **[Escola da Minha Cidade](https://github.com/gersonfreire/escola-da-minha-cidade-mcp)** | Como estão as escolas e o IDEB da cidade (INEP) |
| **[SICONFI — minha cidade fiscal](https://github.com/gersonfreire/siconfi-mcp)** | Quanto a prefeitura e o estado arrecadaram e gastaram (Tesouro Nacional) |

Com os conectores instalados lado a lado, dá para responder perguntas que
nenhum deles responde sozinho:

- "Esse posto vende para o governo? Está sancionado?" (Portal + Preço na
  Bomba, pelo CNPJ)
- "O preço que o órgão pagou pelo diesel está acima do preço da bomba na
  cidade?" (Portal + Preço na Bomba)
- "Quanto a União repassou para a educação da minha cidade — e como está
  o IDEB da rede municipal?" (Portal + Escola da Minha Cidade, pelo código
  IBGE)
- "A emenda que chegou à minha cidade virou gasto em quê?" (Portal +
  SICONFI)
- "A prefeitura gasta quanto por habitante com educação — e a
  infraestrutura das escolas acompanha?" (SICONFI + Escola da Minha Cidade)

Nas respostas do Preço na Bomba com posto ou revenda, o bloco
`cruzamento_sugerido` traz o CNPJ e as consultas sugeridas neste projeto
(dossiê do fornecedor, sanções e contratos). Neste projeto, as respostas
cujo recorte é um município ou um CNPJ trazem o mesmo bloco: pelo código
IBGE, as consultas sugeridas nos três irmãos (raio-x da cidade, raio-x da
educação, panorama fiscal e dinheiro federal na cidade); pelo CNPJ, as
consultas no Preço na Bomba (`consultar_posto_cnpj` e `dossie_posto`), que
só fazem sentido se a empresa for posto ou revenda. Mais de um
identificador no recorte traz também `cruzamentos_sugeridos`, CPF nunca
gera cruzamento e o bloco vai dentro da exportação em Markdown e CSV.

### Instalação conjunta

O Preço na Bomba não pede chave, mas lê uma base local gerada a partir dos
arquivos semanais da ANP. Gere a base uma vez (e de novo quando quiser a
semana mais recente):

```bash
uvx --from preco-na-bomba-mcp preco-na-bomba-atualizar --destino /caminho/para/precos.db
```

Depois, no mesmo cliente em que este servidor já está configurado (por
exemplo, no `claude_desktop_config.json`), os dois lado a lado:

```json
{
  "mcpServers": {
    "portal-transparencia": {
      "command": "uvx",
      "args": ["mcp-portal-transparencia"],
      "env": { "PORTAL_TRANSPARENCIA_API_KEY": "sua-chave" }
    },
    "preco-na-bomba": {
      "command": "uvx",
      "args": ["preco-na-bomba-mcp"],
      "env": { "PRECO_NA_BOMBA_BASE": "/caminho/para/precos.db" }
    }
  }
}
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
- um catálogo dos 133 endpoints da API, consultável pela própria IA, e uma ferramenta genérica que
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
chave da API. Os termos e limites da API, quem responde pelo quê — quem consulta, quem opera um
servidor para outras pessoas e o projeto — e o cuidado com dado pessoal público estão em
[docs/uso-responsavel.md](docs/uso-responsavel.md), com links para as fontes oficiais.

## Na mídia

- ALT Digital LATAM, 17/12/2026: ["Servidor MCP abre 121 consultas do Portal da Transparência para
  agentes de IA"](https://altdigitallatam.org/pt/artigos/mcp-portal-transparencia-servidor-agentes-ia/).
  O artigo descreve o desenho do servidor (consulta no servidor, sem copiar a base e com a chave fora
  da conversa) e também aponta o que ainda falta provar: validação publicada contra a API real,
  revisão de segurança do modo HTTP, termos de uso e governança. Essas frentes estão no
  [ROADMAP.md](ROADMAP.md).

## Contribuindo

Veja [CONTRIBUTING.md](CONTRIBUTING.md) e o [Código de Conduta](CODE_OF_CONDUCT.md). Suporte e
continuidade do projeto: [SUPPORT.md](SUPPORT.md). Falhas de segurança: [SECURITY.md](SECURITY.md). Histórico de versões: [CHANGELOG.md](CHANGELOG.md). Conferência de cada
release: [docs/checklist-de-release.md](docs/checklist-de-release.md). Próximos
passos: [ROADMAP.md](ROADMAP.md).

## Licença

MIT, sem garantias (veja [LICENSE](LICENSE)).
