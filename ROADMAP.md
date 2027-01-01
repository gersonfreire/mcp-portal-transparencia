# Roadmap

Planos para o conector do Portal da Transparência. O que já saiu está no [CHANGELOG](CHANGELOG.md).
Sugestões são bem-vindas em issues; veja também o [guia de contribuição](CONTRIBUTING.md).

Nenhum item abaixo tem data prometida. As fases 1 a 3 (issues #13 a #18) foram concluídas e
ficam registradas mais abaixo, junto das melhorias já entregues. A ordem de execução dos itens
abertos é a da tabela de prioridade a seguir, classificada em 23/12/2026 pelo valor para o
usuário e pela complexidade de implementação (escala de 1 a 5): valor alto e complexidade baixa
primeiro, e item que depende de ação manual do mantenedor mais para trás. Cada frente grande tem
uma issue própria com o detalhamento e os critérios de aceite; este arquivo guarda a visão e a
ordem. Os números dos itens são os originais e não mudam com a reordenação, para as referências
nas issues continuarem valendo.

## Prioridade atual (itens abertos)

| Ordem | Item | Tipo | Valor | Complexidade |
|---|---|---|---|---|
| 1 | 19. Imagem Docker também no Docker Hub | Adoção | 3 | 2 |
| 2 | 22. Doações pelo Patreon ligadas ao GitHub | Sustentação | 2 | 1 |
| 3 | 20. Recursos gratuitos e pagos com autenticação OAuth | Sustentação | 3 | 5 |

Em resumo: primeiro a imagem também no Docker Hub, frente rápida de
adoção que depende da conta e do token no registro; depois as doações
pelo Patreon e, por último, os recursos gratuitos e pagos com OAuth,
que dependem de um serviço hospedado.

## Itens abertos, em ordem de prioridade

Os blocos abaixo seguem a ordem da tabela de prioridade. Valor e complexidade de cada
item estão logo abaixo do título.

### 19. Imagem Docker também no Docker Hub

**Valor para o usuário:** 3/5 · **Complexidade:** 2/5 · **Tipo:** adoção

A imagem Docker é publicada no GitHub Container Registry (GHCR) a cada release (item 10,
issue #54). Publicar também no Docker Hub, o registro público padrão de imagens Docker,
gratuito para imagens públicas, facilita encontrar e baixar a imagem para quem procura por lá
primeiro, sem depender de conta no GitHub.

- ~~Conta no Docker Hub e repositório público da imagem.~~ Feito em 27/12/2026:
  repositório público `gersonfreire/mcp-portal-transparencia`.
- ~~Token de acesso do Docker Hub guardado como segredo do repositório no GitHub
  (`DOCKERHUB_USERNAME` e `DOCKERHUB_TOKEN`), sem credencial no código.~~ Feito em
  27/12/2026, com os dois segredos cadastrados.
- ~~Ajuste da rotina `docker.yml` para publicar a mesma imagem, com as mesmas tags (versão e
  `latest`) e arquiteturas (amd64 e arm64), nos dois registros.~~ Feito: sem os segredos, o
  passo do Docker Hub é pulado com aviso e o GHCR publica normal.
- ~~READMEs atualizados com os dois endereços da imagem.~~ Feito, com o passo a passo da conta
  e do token.
- Pronto quando: a release publica a imagem no GHCR e no Docker Hub, e o comando de cada
  README sobe o servidor respondendo em `/health`.

### 22. Doações pelo Patreon ligadas ao GitHub

**Valor para o usuário:** 2/5 · **Complexidade:** 1/5 · **Tipo:** sustentação

Configurar doações pelo Patreon e ligá-las ao repositório, para quem usa o conector poder
apoiar a manutenção com um valor mensal, sem que nenhuma funcionalidade dependa disso.

- ~~Conta no Patreon do mantenedor.~~ Confirmada pelo mantenedor em 26/12/2026.
- ~~Arquivo `.github/FUNDING.yml` apontando para o Patreon, para o botão Sponsor aparecer no
  repositório.~~ Feito: campo `patreon: gersonamorim` ativo.
- ~~Link de doação também nos READMEs (português e inglês).~~ Feito, com o link ativo.
- Pronto quando: depois do commit na `main`, o botão Sponsor aparece no repositório, leva à
  página do Patreon e os READMEs trazem o mesmo link. *(conferido em 27/12/2026, sem
  login: botão Sponsor visível, apontando para `patreon.com/gersonamorim`)*

### 20. Recursos gratuitos e pagos com autenticação OAuth

**Valor para o usuário:** 3/5 · **Complexidade:** 5/5 · **Tipo:** sustentação

Selecionar quais funcionalidades são gratuitas e quais exigem plano pago, com autenticação
OAuth no modo HTTP. Ressalva honesta: o modo local (stdio) roda na máquina do usuário e
continua gratuito e completo; cobrança só faz sentido num serviço hospedado, operado para
outras pessoas, e é esse serviço que o item pressupõe.

- Definir a divisão entre gratuito e pago sem quebrar quem já usa: o que hoje é aberto no
  modo local não passa a ser cobrado de quem roda o próprio servidor.
- ~~Validação OAuth no modo HTTP, complementando o token e o caminho secreto atuais.~~
  Feito sem cobrança: com `MCP_OAUTH_ISSUER` e `MCP_OAUTH_RESOURCE_URL`, o servidor valida
  access tokens JWT de um provedor externo (JWKS, emissor, audiência, validade e escopos) e
  anuncia o emissor nos metadados do recurso (RFC 9728). O token compartilhado continua
  valendo, nenhuma ferramenta ficou atrás de pagamento e o modo local segue gratuito e
  completo. Provedor real e cliente com login ainda não foram testados de ponta a ponta.
  Lançado na 0.20.0 (28/12/2026); a issue #116 foi fechada com essa limitação registrada — provedor externo real e cliente completando o login seguem sem prova.
- Verificação do plano por usuário a cada requisição e limites por plano (consultas por
  período, ferramentas combinadas, exportação), com mensagem clara quando o limite é
  atingido.
- Página de preços e assinatura, com cobrança recorrente, cancelamento e o que acontece
  com o acesso quando a assinatura vence.
- Cuidado com os termos de uso da API da CGU e com a chave de cada usuário: plano pago
  não pode significar revender a API nem usar a chave de um usuário para outro.
- Pronto quando: um usuário gratuito e um pago, autenticados por OAuth no serviço
  hospedado, recebem exatamente os recursos e limites do plano, e o modo local segue
  gratuito e completo.

## Ideias futuras (sem compromisso)

### Consulta de CNPJ com score de risco (KYB) e radar de licitações do PNCP

Referência guardada em 27/12/2026 para avaliação futura:
https://www.tabnews.com.br/rrintelligenceapis/consulta-de-cnpj-com-score-de-risco-kyb-e-radar-de-licitacoes-do-pncp-por-api-com-plano-gratuito

Ideia: avaliar integração ao portal ou um novo projeto separado na família,
cruzando CNPJ/KYB e licitações do PNCP com o que o portal já responde por
CNPJ (dossiê do fornecedor, sanções, contratos e empenhos). Sem data, sem
escopo fechado e sem implementação por enquanto; qualquer passo futuro exige
antes conferir fonte, termos de uso e o que já existe de parecido.

## Melhorias já concluídas (registro)

Itens desta lista já entregues, fora da ordem de prioridade.

### 32. Concentração de fornecedores federais na minha cidade (issue #144)

**Valor para o usuário:** 5/5 · **Complexidade:** 4/5 · **Tipo:** recurso

Pergunta pessoal, recorrente e compartilhável: quanto das compras/contratos federais
com execução local se concentra nos maiores fornecedores da cidade, com denominador,
período e limites declarados — recurso para cidadão, auditor independente e sociedade
civil organizada, sem linguagem acusatória.

- Ferramenta `concentracao_fornecedores_cidade`: município e período (padrão: 12
  meses até o último mês fechado, no máximo 24, filtro opcional por órgão superior),
  a partir dos recursos recebidos por favorecidos do município somados por CNPJ —
  a consulta de contratos da API não tem filtro de município, e o recorte é o
  município do favorecido, declarado como tal.
- Participação dos 5/10 maiores, índice de concentração HHI com fórmula declarada,
  número de fornecedores e maiores com CNPJ para cruzamento com os projetos irmãos
  (nenhum servidor chama outro); empate no corte sinalizado.
- Denominador, cobertura e parcialidade explícitos: pessoa física e outro código
  fora do denominador e contados; percentual e HHI omitidos com base zero, negativa
  ou parcial; seção vazia ou indisponível nunca vira zero nem "sem concentração".
- Cartão compartilhável de até 700 caracteres, roteiro de perguntas para
  conselho/auditoria cidadã (fato da fonte, lacuna, documento a pedir) e exportação
  Markdown/CSV com fonte e limites.
- Fora de escopo: ranking de "suspeitos", score de risco, recomendação de
  investigação contra empresa específica e dados pessoais de sócios.
- Pronto quando: testes offline de concentração alta/baixa, empate, parcialidade e
  base vazia passam, sem prova contra a API real nesta rodada.

*(Implementado na ferramenta `concentracao_fornecedores_cidade`, 47ª ferramenta,
lançado na 0.29.0; a medição honesta — visitas únicas e estrelas nas 4 semanas após
a release contra a média anterior — só existe depois de publicado.)*

### 31. Calendário do dinheiro federal na minha cidade (issue #148)

**Valor para o usuário:** 5/5 · **Complexidade:** 3/5 · **Tipo:** recurso

Pergunta pessoal, recorrente e compartilhável que o catálogo não responde: em quais
meses do ano o dinheiro federal se concentra na cidade, com fonte, período, denominador
e limites — profundidade verificável por cidade para cidadão, auditor independente e
sociedade civil organizada, sem linguagem acusatória.

- Ferramenta `calendario_dinheiro_federal_cidade`: ano (padrão: último ano fechado) e ano
  anterior mês a mês; transferências da União e benefícios sociais (Novo Bolsa Família,
  BPC, Pé-de-Meia, Gás do Povo) em séries separadas, nunca somadas, com o total de
  benefícios só nos meses em que os quatro programas têm dado e a série de cada programa
  ao lado.
- Participação de cada mês no total dos meses fechados comparáveis do mesmo ano e da
  mesma série, com fórmula declarada; concentração com maior mês, três maiores meses,
  último trimestre e composição do maior mês de transferências por grupo; comparação com
  o ano anterior só nos meses comparáveis dos dois anos.
- Período, cobertura e parcialidade explícitos: mês vazio, com falha, aberto, futuro ou
  com mais páginas por ler fica fora do total e nunca vira zero nem estabilidade;
  percentual omitido com base zero, negativa ou parcial.
- Cartão compartilhável de até 700 caracteres, roteiro de perguntas para
  conselho/auditoria cidadã sobre concentração de fim de ano e exportação Markdown/CSV
  com fonte e limites; consultas mensais idênticas agrupadas no bloco `fonte`.
- Fora de escopo: previsão de repasse futuro, score de risco e ranking de municípios.
- Pronto quando: testes offline de ano completo, ano parcial, mês ausente, base vazia,
  cartão e exportação passam, sem prova contra a API real nesta rodada.

*(Implementado na ferramenta `calendario_dinheiro_federal_cidade`, 46ª ferramenta,
lançado na 0.28.0; a medição honesta — visitas únicas, estrelas e vitrine nas 4
semanas após a release contra a média anterior, com downloads tratados como automação —
só existe depois de publicado.)*

### 30. Painel visual da cidade (MCP App) com fallback textual (issue #145)

**Valor para o usuário:** 4/5 · **Complexidade:** 3/5 · **Tipo:** recurso

Primeira experiência visual na conversa, sem virar nova fonte de verdade: o panorama
e o que mudou na cidade ganham painel interativo em clientes MCP Apps, replicando o
padrão já provado no cartão semanal do Preço na Bomba, enquanto a resposta textual
segue completa para quem não tem suporte à extensão.

- `panorama_municipio` e `o_que_mudou_na_cidade` declaram `_meta.ui.resourceUri` para
  o recurso `ui://portal-transparencia/painel-cidade.html`
  (`text/html;profile=mcp-app`, documento único e autossuficiente, sem recurso externo
  nem rastreamento), com seletores de município, UF e mês que chamam as próprias
  ferramentas pelo cliente (`tools/call`).
- O painel exibe só o que a ferramenta já declara, sem cálculo novo: transferências da
  União por grupo e benefícios sociais por programa em seções separadas, nunca
  somados; meses comparados com denominador do percentual; maiores mudanças, o que
  não mudou e seções indisponíveis; fonte, período, registros lidos e parcialidade
  visíveis; copiar usa o `cartao_compartilhavel` exatamente como veio.
- Seção vazia ou indisponível declarada como tal, nunca como zero nem como
  estabilidade; aumento/queda com palavra e sinal, nunca só por cor; sem recomendação
  nem linguagem acusatória; a chave da API nunca é exibida nem pedida no painel.
- Fallback textual completo: sem suporte a MCP Apps, a resposta em texto continua
  íntegra e testada; acessibilidade com rótulos, teclado, foco visível, contraste nos
  temas claro e escuro e aviso para leitores de tela.
- Fora de escopo: dashboard web separado, mapa, conta, sincronização e qualquer dado
  saindo da máquina além da consulta já feita.
- Pronto quando: registro do recurso e das ferramentas, documento e renderização
  passam nos testes offline (panorama, mudança, seção vazia, falha parcial, cartão e
  estado de erro), com a limitação declarada de não haver prova num cliente MCP Apps
  real.

*(Implementado no painel visual das duas ferramentas, lançado na 0.27.0; a medição
honesta — visitas únicas e estrelas nas 4 semanas após a release contra a média
anterior — só existe depois de publicado, sem atribuir causalidade a um único
recurso.)*

### 29. Vigia local de novidades da minha cidade (issue #139)

**Valor para o usuário:** 5/5 · **Complexidade:** 3/5 · **Tipo:** recurso

Acompanhamento contínuo da cidade sem conta: a pessoa cadastra o que quer acompanhar,
confere quando quiser e recebe só o que mudou desde a última conferência — o motivo de
retorno mensal que a foto pontual de `o_que_mudou_na_cidade` não dá sozinha.

- Ferramentas `criar_vigia_cidade`, `listar_vigias_cidade`, `conferir_vigias_cidade` e
  `remover_vigia_cidade`: vigia por município (código IBGE) e recorte opcional —
  transferências por grupo, benefícios por programa (Novo Bolsa Família, BPC,
  Pé-de-Meia, Gás do Povo) e limiar de variação em % ou em R$ — num arquivo JSON local
  configurável, sem nenhum dado saindo da máquina além das consultas à API oficial e
  sem a chave da API no arquivo.
- Conferência explícita contra a última leitura guardada (mês, valores, data), com
  estado declarado: linha de base na primeira conferência, novidade, sem novidade
  relevante ou indisponível/parcial; seção vazia ou com falha nunca vira zero nem
  estabilidade, percentual omitido com base zero, negativa ou parcial, e a base de uma
  seção que falhou é preservada para a conferência seguinte.
- Cartão compartilhável de até 700 caracteres só quando houver novidade, com cidade,
  meses comparados, fonte e link da vitrine, sem linguagem acusatória nem
  recomendação; roteiro de acompanhamento mensal para cidadão, auditor independente e
  sociedade civil organizada, com a defasagem mensal da fonte declarada em toda
  resposta e o documento a pedir quando algo chamar atenção.
- Transferências e benefícios nunca somados entre si; beneficiários somados dentro de
  cada programa, com o aviso de sobreposição; exportação Markdown/CSV da conferência
  com fonte e parcialidade dentro do conteúdo; vigia guardada corrompida vira bloco
  indisponível com motivo, sem derrubar a conferência das demais.
- Fora de escopo: alerta automático, notificação, e-mail, conta, sincronização e
  tempo real; variação mensal não conclui irregularidade, causa nem tendência.
- Pronto quando: criar, listar, conferir e remover funcionam offline nos testes de
  transição de estado, linha de base, limiar, parcialidade e arquivo corrompido, e os
  READMEs contam 45 ferramentas na versão publicada 0.26.0.

*(Implementado nas quatro ferramentas do vigia local, lançado na 0.26.0:
45 ferramentas na versão publicada; a medição de atração — visitas
únicas e estrelas comparadas à leitura de 30/12/2026 — só existe depois de publicado,
sem atribuir causalidade a um único recurso.)*

### 28. O que mudou na minha cidade: resumo mensal de mudanças com cartão compartilhável (issue #136)

**Valor para o usuário:** 5/5 · **Complexidade:** 4/5 · **Tipo:** recurso

Transformar o panorama mensal em resumo de mudanças que a pessoa reconhece como notícia
da própria cidade, com fonte, período, limites e faltante declarado em cada item — motivo
pessoal, recorrente e compartilhável para voltar todo mês, em vez de mais endpoints.

- Ferramenta `o_que_mudou_na_cidade`: município e mês de referência comparados ao mês
  anterior e ao mesmo mês do ano anterior, com transferências da União por grupo e
  benefícios sociais por programa (beneficiários somados dentro do programa, com o aviso
  de sobreposição entre programas), maiores mudanças, o que não mudou de forma relevante
  e critério de relevância declarado.
- Transferências e benefícios nunca somados entre si; seção vazia ou indisponível
  declarada, nunca como zero nem como estabilidade; percentual omitido com base zero,
  negativa ou parcial, com períodos e denominadores explícitos.
- `cartao_compartilhavel` de até 700 caracteres para WhatsApp/redes, com cidade, meses
  comparados, três maiores mudanças, fonte e link da vitrine, sem linguagem acusatória
  nem recomendação; roteiro de acompanhamento para cidadão, auditor independente e
  sociedade civil organizada.
- Exportação Markdown/CSV com fonte e parcialidade dentro do conteúdo; testes offline de
  mudança relevante, estabilidade, base zero, seção indisponível, cartão e exportação.
- Limite honesto: variação mensal descreve os registros lidos e não prova irregularidade,
  causa nem tendência; alertas automáticos, contas e envio de mensagens ficam fora.
- Pronto quando: a ferramenta devolve as duas comparações ou declara, por seção, por que
  ela veio vazia ou falhou, e o cartão cabe no limite testado.

*(Implementado na ferramenta `o_que_mudou_na_cidade`, 41ª ferramenta, lançado na
0.25.0; a medição de atração — visitas únicas, estrelas e relatos de uso do cartão —
segue nas semanas seguintes à release.)*

### 27. Dossiê do convênio: concedente, convenente, valores liberados, vigência e emendas relacionadas (issue #111)

**Valor para o usuário:** 5/5 · **Complexidade:** 3/5 · **Tipo:** recurso

Convênios e transferências voluntárias são um dos principais caminhos do dinheiro federal até
municípios e entidades, mas só existia a ferramenta de listagem `listar_convenios`. O catálogo
tem sete consultas do grupo de convênios (`convenios`, `convenios/id`, `convenios/numero`,
`convenios/numero-original`, `convenios/numero-processo`, `convenios/numero/emendas` e
`convenios/tipo-instrumento`), e responder "este convênio, para quem foi, quanto foi liberado
do total, está vigente, em que situação está e veio de qual emenda?" exigia cruzar as respostas
na mão, com risco de confundir valor total, repasse, contrapartida e liberado. É a mesma lacuna
que `dossie_licitacao` fechou para licitações e `panorama_emendas` para emendas.

- Entrada por id, número, número original ou número do processo, resolvendo o convênio antes
  de buscar as partes relacionadas; mais de um convênio no recorte devolve os candidatos para
  escolha, sem escolher pela pessoa.
- Seções: dados do convênio (órgão concedente, convenente, objeto, tipo de instrumento,
  situação, vigência e município/UF de destino), valores (total, repasse, contrapartida e
  liberado, com o percentual liberado sobre o total apenas quando os dois valores existirem e
  forem comparáveis), emendas relacionadas (`convenios/numero/emendas`) e situação do
  convenente nos cadastros de sanções cabíveis, reaproveitando `verificar_sancoes`.
- Alertas descritivos e verificáveis, sempre com o dado que os sustenta e sem linguagem
  acusatória: vigência encerrada com liberação parcial, convênio vigente sem nenhuma
  liberação localizada, valor liberado acima do valor total informado, convenente presente em
  cadastro de impedimento. Nenhum alerta afirma irregularidade, desvio ou prejuízo.
- Falha parcial por seção declarada, sem derrubar a resposta inteira; seção vazia vem
  declarada como vazia, nunca como zero inventado.
- Exportação em Markdown e CSV por seções, bloco `fonte` com todas as consultas feitas e
  bloco `cruzamento_sugerido` quando o recorte trouxer código IBGE do município ou CNPJ do
  convenente.
- Limite de requisições e de páginas documentado na resposta e nos READMEs, com exemplos nos
  dois idiomas e roteiro pronto de conferência de convênio.
- Limites honestos: a API informa valores e situação do instrumento; ela não prova a execução
  física do objeto nem o resultado da prestação de contas, e liberação não é obra ou serviço
  entregue. Percentual liberado só com numerador e denominador do mesmo registro; valor
  ausente ou zerado recusa o percentual mantendo os absolutos lidos. A relação com emendas
  cobre o que a consulta oficial devolve; ausência de emenda localizada não prova que o
  convênio não teve origem parlamentar.
- Pronto quando: um convênio conhecido devolve as seções ou declara, por seção, por que ela
  veio vazia ou falhou; os valores conferem com as consultas individuais nos mesmos
  parâmetros; percentual só aparece quando comparável; e nenhum alerta afirma fraude,
  favorecimento ou prejuízo. Testes com a API simulada cobrem resolução por cada
  identificador, candidatos múltiplos, falha parcial, exportação e cruzamento.

*(Entregue pela ferramenta `dossie_convenio`: entrada por id, número, número original ou
processo, com candidatos sem escolha automática, seções de dados, valores com percentual só
quando comparável, emendas relacionadas e sanções do convenente, falha parcial declarada por
seção, alertas descritivos com o dado que os motivou, exportação Markdown/CSV por seções,
cruzamento por IBGE/CNPJ, roteiro pronto e exemplos nos dois READMEs. Lançado na 0.19.0:
37 ferramentas, 7 roteiros e 190 testes.)*

### 26. Simetria com os projetos irmãos: cobertura e cruzamento sugerido

**Valor para o usuário:** 3/5 · **Complexidade:** 2/5 · **Tipo:** recurso

Os três projetos irmãos já traziam `cobertura_e_metodologia` e o bloco
estruturado `cruzamento_sugerido` nas respostas com município ou CNPJ; este
projeto era o único sem os dois, e os READMEs ainda diziam que o bloco estava
"previsto" nos projetos novos.

- Ferramenta `cobertura_e_metodologia` espelhando a dos irmãos: cobertura do
  catálogo por grupo, chave, limites, frescor, método, limitações e projetos
  irmãos, sem consultar a API nem pedir chave, exportável.
- `cruzamento_sugerido` nas respostas cujo recorte é um município (código
  IBGE) ou um CNPJ, com as consultas sugeridas nos irmãos; mais de um
  identificador traz `cruzamentos_sugeridos`, CPF nunca gera cruzamento e o
  bloco vai dentro da exportação em Markdown e CSV.
- Pronto quando: os quatro projetos têm a mesma ferramenta de cobertura e o
  mesmo bloco de cruzamento, com testes, e nenhum servidor chama o outro.

*(Lançado na 0.18.0: 36 ferramentas, 178 testes. A exibição do bloco pelos
clientes reais segue dependendo de o cliente repassá-lo, como o pedido de
estrela.)*

### 24. Dossiê da licitação ponta a ponta (issue #92)

**Valor para o usuário:** 4/5 · **Complexidade:** 3/5 · **Tipo:** recurso

As consultas de licitações permitem chegar à licitação, aos itens, aos participantes, aos
contratos relacionados e aos empenhos, mas cada parte vem separada. Para entender uma compra
pública — o que foi pedido, quem participou, quem venceu, por quanto e o que já foi empenhado —
a pessoa precisa montar a sequência sozinha e pode concluir errado a partir de uma parte
isolada. O `dossie_licitacao` junta tudo numa resposta única e auditável, sem inferir
irregularidade a partir de sinais isolados.

- Entrada por id da licitação ou por processo, resolvendo a licitação antes de buscar as partes
  relacionadas.
- Seções para dados da licitação, itens licitados, participantes, contratos relacionados e
  empenhos, cada uma com total e quantidade quando aplicável.
- Alertas descritivos e verificáveis, como participante único, contrato sem empenho localizado
  nas páginas lidas ou diferença entre valor estimado e contratado quando os dois campos
  existirem — sempre com o dado que sustenta o alerta e sem linguagem acusatória.
- Falha parcial por seção, exportação Markdown/CSV por seções, bloco `fonte` com todas as
  consultas feitas e roteiro pronto de investigação de compra.
- Limite de requisições e de páginas documentado na resposta e nos READMEs.
- Pronto quando: uma licitação conhecida devolve as cinco seções ou declara, por seção, por que
  ela veio vazia ou falhou, os totais conferem com as consultas individuais nos mesmos
  parâmetros e páginas, e nenhum alerta afirma fraude, favorecimento ou prejuízo.

*(Entregue pela ferramenta `dossie_licitacao`: entrada por id ou processo,
cinco seções (licitação, itens, participantes, contratos relacionados e
empenhos) com totais dos registros lidos, falha parcial declarada por
seção, alertas descritivos com o dado que os motivou e limite de
requisições documentado. Exportação Markdown/CSV por seções, roteiro
pronto e exemplos nos dois READMEs.)*

### 25. Execução orçamentária: previsto × executado (issue #93)

**Valor para o usuário:** 4/5 · **Complexidade:** 4/5 · **Tipo:** recurso

`despesas_por_orgao` mostra quanto um órgão empenhou, liquidou e pagou, e
`comparar_gastos_orgao` compara anos. Falta a pergunta seguinte: isso é muito ou pouco diante do
orçamento previsto para aquele órgão, função, programa ou ação? Sem o denominador, valores
absolutos enganam; com denominador errado, enganam mais. A consulta de execução orçamentária
confronta orçamento da despesa e despesa executada no mesmo recorte, declarando quando as duas
bases não forem comparáveis.

- Ferramenta por ano e órgão, com recortes opcionais por função, subfunção, programa e ação
  quando as consultas oficiais permitirem o mesmo recorte dos dois lados.
- Valores de orçamento, empenhado, liquidado e pago, com percentuais de execução por etapa e
  saldo apenas quando a comparação for válida.
- Recusa explícita do percentual quando os recortes não coincidirem, quando o orçamento vier
  zerado ou ausente, ou quando uma das consultas falhar ou vier parcial — mantendo os valores
  absolutos lidos e o motivo.
- Quebra opcional pelas maiores ações ou programas do recorte, com parcialidade declarada.
- Exportação Markdown/CSV, bloco `fonte`, método documentado e exemplos que diferenciem
  orçamento autorizado, empenho, liquidação e pagamento.
- Pronto quando: percentual só aparece com numerador e denominador do mesmo ano e recorte, os
  demais casos trazem a não comparabilidade com motivos e sem percentual inventado, e o ano
  corrente é marcado como execução em andamento.

*(Entregue pela ferramenta `execucao_orcamentaria`: orçamento da despesa
(LOA e atualizado) confrontado com empenhado, liquidado e pago, percentual
por etapa sobre o orçamento atualizado e saldo após o empenho só quando ano
e recorte coincidem, sem página faltante nem falha. Recorte funcional vem
`comparavel: false`, com motivos e sem percentual — a consulta de despesas
por funcional-programática não filtra órgão —, orçamento atualizado zero ou
ausente também recusa o percentual mantendo os absolutos, e o ano corrente
é marcado como execução em andamento. Maiores ações e programas dos
registros lidos, exportação Markdown/CSV por seções e exemplos nos dois
READMEs.)*

### 23. Emendas parlamentares: autor, destino e execução (issue #91)

**Valor para o usuário:** 5/5 · **Complexidade:** 3/5 · **Tipo:** recurso

O catálogo tem oito consultas de emendas parlamentares, mas a ferramenta dedicada atual,
`listar_emendas`, cobre só parte da pergunta mais comum: quem indicou, para onde foi, quanto
foi empenhado, liquidado e pago e se a emenda virou convênio ou parceria. Hoje responder isso
exige conhecer os endpoints genéricos e cruzar respostas manualmente, com risco de somar
registros duplicados ou confundir valor indicado com valor executado. A consulta dedicada junta
indicação, destino e execução, deixando explícito em que etapa cada valor está.

- Ferramenta dedicada com filtros combináveis por ano, autor, tipo de emenda, UF/município de
  destino e favorecido, conforme os parâmetros reais das consultas do catálogo.
- Totais separados por etapa — indicado, empenhado, liquidado e pago — sem apresentar um como
  se fosse o outro e sem somar a mesma emenda duas vezes quando ela aparecer em mais de uma
  consulta relacionada.
- Quando houver relação disponível, mostrar convênios, parcerias e documentos ligados à emenda,
  com falha parcial declarada se uma parte falhar.
- Ranking opcional por autor, município ou favorecido sobre os registros efetivamente lidos,
  declarando páginas lidas e parcialidade.
- Exportação Markdown/CSV, bloco `fonte`, roteiro pronto e exemplos nos dois READMEs.
- Pronto quando: os totais conferem com as consultas individuais equivalentes nos mesmos
  filtros e páginas, nenhuma resposta chama valor indicado de valor pago nem omite que a soma
  cobre só os registros lidos quando a paginação for parcial, e falha numa consulta relacionada
  não derruba as demais.

*(Entregue pela ferramenta `panorama_emendas`: filtros por ano, autor, tipo,
função/subfunção, destino (UF/município, recorte declarado sobre a localidade
do gasto dos registros lidos) e favorecido (interseção de códigos), totais por
etapa com cada emenda contada uma vez, ranking por autor/destino/tipo e
convênios, parcerias e documentos relacionados com falha parcial declarada.
A API não devolve o valor indicado, então ele vem vazio e explicado, nunca
substituído pelo empenhado. Exportação Markdown/CSV, roteiro pronto e exemplos
nos dois READMEs.)*

### 18. Testar VS Code, Cursor e Codex de verdade (issue #47)

**Valor para o usuário:** 3/5 · **Complexidade:** 3/5 · **Tipo:** validação

Testar de verdade os três clientes que hoje estão marcados como não testados, registrando versão e
data de cada teste, e preencher a pendência de versão e data dos clientes já testados. Pronto
quando a tabela de compatibilidade só marcar como testado o que foi efetivamente testado, com
versão e data, e nenhuma configuração publicada prometer cliente não testado.

*(Concluído com o fechamento da issue #47 em 25/12/2026: Codex testado de verdade, com versão
e data registrados na tabela de compatibilidade; VS Code e Cursor seguem marcados como não
testados, como limitação registrada, porque não sobem o servidor sem sessão logada. Versão e
data dos clientes já testados seguem a registrar no próximo teste de cada um, sem estimar de
memória.)*

### 21. Pedido de estrela na resposta do conector

**Valor para o usuário:** 2/5 · **Complexidade:** 2/5 · **Tipo:** adoção

Incluir, se possível, um aviso curto com o link do repositório pedindo uma estrela no
GitHub em respostas do servidor MCP, para quem usa o conector saber onde apoiar o projeto.

- Frequência baixa: nunca em toda resposta (por exemplo, só na primeira resposta da sessão
  ou de tempos em tempos), para não virar ruído.
- O aviso não pode poluir o dado retornado nem se misturar ao bloco `fonte`, que é a
  trilha de auditoria da consulta.
- Possibilidade de desligar por variável de ambiente, para quem opera o servidor ou usa o
  modo local não ser incomodado.
- Verificar antes se os clientes exibem esse tipo de aviso ao usuário; se o aviso só
  chegar ao modelo e não à pessoa, o item perde o sentido e deve ser repensado.
- Pronto quando: o aviso aparece com a frequência definida, some com a variável de
  desligar e os testes provam que dado e bloco `fonte` ficam intactos.

### 12. Comparação entre períodos (issue #22)

**Valor para o usuário:** 4/5 · **Complexidade:** 5/5 · **Tipo:** recurso

Agregações que comparam dois períodos — gastos de um órgão, transferências e benefícios de um
município só em totais — com variação absoluta e percentual e avisos quando a comparação é
parcial. Pronto quando os totais conferem com as consultas individuais e o número de requisições
à API é limitado e documentado.

### 8. Panorama do município (issue #52)

**Valor para o usuário:** 4/5 · **Complexidade:** 4/5 · **Tipo:** recurso

Uma ferramenta, `panorama_municipio`, que junta numa resposta o dinheiro federal de um município num
período, como `dossie_fornecedor` faz para um CNPJ.

- Partes: transferências da União, benefícios sociais (Novo Bolsa Família, BPC, Pé-de-Meia, Gás do
  Povo) e maiores favorecidos de recursos recebidos.
- Cada parte consultada separadamente; se uma falhar, as outras vêm mesmo assim, como no dossiê.
- Só totais dos benefícios, sem listar beneficiários, por causa dos dados pessoais.
- O roteiro "Dinheiro federal no município" passaria a usar essa ferramenta.
- Pronto quando: a ferramenta responde com as três partes e seus totais, com testes de cada parte
  e de falha parcial.

### 7. Cache de respostas (issue #51)

**Valor para o usuário:** 3/5 · **Complexidade:** 3/5 · **Tipo:** desempenho

**O que já existe:** desde a 0.4.1, `buscar_orgao` guarda em memória por um dia a lista completa de
órgãos SIAFI e SIAPE.

**O que falta:** guardar também, por um tempo curto, as respostas de qualquer consulta que se
repete na mesma conversa, para poupar o limite de requisições por minuto da chave.

- Tempo de guarda configurável por variável de ambiente (por exemplo `PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS`,
  com `0` para desligar).
- Só em memória, sem gravar nada em disco, e separado por chave de API quando a chave de cada
  usuário estiver ligada, para um usuário não ver respostas de outro.
- Tamanho máximo do cache, descartando as respostas mais antigas.
- Pronto quando: duas chamadas iguais seguidas fazem uma só requisição à API, e os testes provam
  que chaves diferentes não compartilham respostas.

### 10. Imagem Docker pronta (issue #54)

**Valor para o usuário:** 3/5 · **Complexidade:** 2/5 · **Tipo:** adoção

O `Dockerfile` já existe. Falta publicar a imagem no GitHub Container Registry a cada release, para
rodar o modo HTTP com um só comando (`docker run`), sem instalar Python.

- Nova rotina no GitHub Actions disparada pela release, com a tag da versão e `latest`.
- Imagem para amd64 e arm64.
- README com o comando `docker run` e as variáveis obrigatórias.
- Pronto quando: a release publica a imagem e o comando do README sobe o servidor respondendo em
  `/health`.

### 15. Endurecimento da cadeia de publicação (issue #25)

**Valor para o usuário:** 3/5 · **Complexidade:** 2/5 · **Tipo:** confiança

Atestações de procedência no PyPI, SBOM anexado à release, ações do GitHub Actions fixadas por SHA
com atualização automática e selo OpenSSF Scorecard. Pronto quando a release publica pacote,
atestação e SBOM sem passo manual novo e nenhuma ação de terceiros roda por tag móvel nas rotinas
de publicação.

### 17. Exportação nas ferramentas combinadas (issue #46)

**Valor para o usuário:** 4/5 · **Complexidade:** 3/5 · **Tipo:** recurso

Estender o parâmetro `formato` da exportação em Markdown e CSV (issue #23) a
`dossie_fornecedor`, `verificar_sancoes` e `resumir_consulta`, avaliando também
`beneficios_por_municipio`, com fonte, parâmetros e falhas parciais dentro do relatório. Pronto
quando o dossiê exportado cola direto num documento com a fonte junto e a chave nunca aparece no
conteúdo.

### 9. Achar o código IBGE pelo nome do município (issue #53)

**Valor para o usuário:** 5/5 · **Complexidade:** 2/5 · **Tipo:** usabilidade

Hoje as consultas por município pedem o código IBGE de 7 dígitos. Uma ferramenta, `buscar_municipio`,
acharia o código pelo nome e pela UF, a partir de uma lista de municípios guardada no pacote (sem
chamar outra API).

- Busca sem acento e sem diferença de maiúsculas, como `buscar_orgao`.
- Pronto quando: "Vitória, ES" e "vitoria es" devolvem 3205309.

### 11. Fonte e trilha de auditoria em cada resposta (issue #21)

Toda resposta de consulta carrega a própria trilha: consulta/endpoint, parâmetros usados (sem a
chave), data e hora, total de registros e páginas e link para a fonte no Portal. Nas ferramentas
que juntam várias consultas, listar as feitas e as que falharam. Pronto quando uma pessoa consegue
repetir a consulta fora do servidor só com o que a resposta informa, e nenhum segredo aparece em
resposta alguma.

### 13. Exportação de relatório em Markdown e CSV (issue #23)

Resultado exportável com fonte e parâmetros: Markdown estruturado para documento e CSV para
planilha, com limite de registros documentado e aviso de exportação parcial no próprio arquivo.
Pronto quando o Markdown cola direto num documento e o CSV abre com colunas e números corretos.

### 14. Descoberta e instalação em um clique (issue #24)

README curto em inglês, configurações prontas para VS Code, Cursor e Codex (marcando o que foi
testado, junto com a issue #18), tópicos e imagem social no GitHub e descrição consistente entre
GitHub, PyPI e registro MCP. Pronto quando quem chega pelo registro instala sem ler português e
nenhuma página promete cliente não testado.

## Fases concluídas (registro)

As três fases abaixo (issues #13 a #18) foram concluídas; o texto fica como registro
do que foi planejado e entregue. O histórico por versão está em "Já feito", no fim.

### Fase 1 — Provar que funciona contra a API real

#### 1. Validação contra a API real, com resultados publicados (issue #13)

**Objetivo:** sair do "testes com API simulada" para evidência pública e reproduzível de como o
servidor se comporta contra a API de verdade.

**O que já existe:** testes marcados `api_real` (órgãos SIAFI pela ferramenta genérica,
`buscar_orgao` e `dossie_fornecedor`, conferindo formato e não valores) e a rotina semanal
`Teste contra a API real` no GitHub Actions, que roda quando o segredo da chave está configurado.

**Entregáveis:**

- Uma rodada de validação documentada contra a API real, com poucas requisições e respeitando os
  limites por minuto, cobrindo uma amostra representativa das consultas: ferramentas dedicadas mais
  usadas, ferramenta genérica, paginação, valores em reais e pelo menos uma consulta restrita (ou o
  registro explícito de por que ela não pôde ser testada, por exemplo falta de autorização
  específica).
- Um relatório público no repositório (por exemplo `docs/validacao-api-real.md`) com data, versão do
  projeto, consultas testadas, taxa de erro, latência observada, limites encontrados e falhas
  conhecidas — sem chave, sem dados pessoais e sem respostas completas da API.
- Link do relatório no README, na seção de estado do projeto, substituindo qualquer afirmação
  genérica de "validado".

**Pronto quando:** quem chega ao repositório encontra o relatório, consegue ver quais consultas
foram testadas contra a API real, com que resultado e em que versão, e consegue repetir a rodada
com a própria chave seguindo as instruções.

#### 2. Testes de integração contínua contra a API (issue #14)

**Objetivo:** transformar a validação pontual em vigilância contínua, sem gastar o limite da chave
nem expor segredos.

**O que já existe:** a rotina semanal `Teste contra a API real` (segunda, com segredo do
repositório, fora de pull requests) e a conferência semanal do catálogo contra o Swagger oficial,
que abre issue quando a documentação muda.

**Entregáveis:**

- Ampliar os testes `api_real` com dados de teste estáveis (órgãos, CNPJ público, município e mês
  fechado), cobrindo mais ferramentas dedicadas e os caminhos de erro: chave recusada, limite de
  requisições (429), indisponibilidade da API (5xx/timeout) e consulta restrita sem autorização.
- Registrar no resumo da rotina (job summary) quantos testes rodaram, quantos passaram e a duração,
  para a falha ser visível sem abrir log completo.
- Definir o que acontece quando a rotina falha: issue automática ou apenas o aviso da execução,
  sem repetir alerta toda semana pelo mesmo erro.

**Pronto quando:** uma mudança na API real que quebre uma ferramenta aparece na rotina semanal (ou
na conferência de catálogo) antes de virar reclamação de usuário, e os testes de erro provam que o
servidor responde em português claro em vez de travar ou vazar a chave.

### Fase 2 — Segurança e regras de uso

#### 3. Revisão de segurança do modo HTTP e resposta a incidentes (issue #15)

**Objetivo:** revisar, com olhar crítico, as proteções de quem expõe o servidor para outras pessoas
e guarda chaves de terceiros na memória.

**O que já existe:** fora da máquina local, o servidor se recusa a iniciar sem `MCP_TOKEN`
(`Authorization: Bearer`) ou `MCP_SEGREDO_URL` (caminho secreto), salvo dispensa explícita;
`MCP_ALLOWED_HOSTS` protege contra DNS rebinding; a chave por usuário entra por link de uso único
de 10 minutos, com no máximo 3 tentativas, página sem cache e sem embutir em outro site, recusa de
envio de outra origem, guarda só na memória ligada à sessão com validade padrão de 8 horas e limite
de requisições próprio; logs de acesso e identificadores de sessão ficam fora dos logs quando há
segredo. Falhas de segurança são relatadas pelo canal privado do GitHub (veja
[SECURITY.md](SECURITY.md)).

**Entregáveis:**

- Uma revisão registrada das superfícies do modo HTTP: token e caminho secreto compartilhados,
  página de entrada da chave, `/health` aberto, sessões, limites de tentativas, logs e mensagens de
  erro, com testes automatizados para os casos que ainda não têm cobertura.
- Um plano curto de resposta a incidentes para quem opera um servidor público: como revogar token e
  caminho secreto, como apagar as chaves guardadas (reiniciar o servidor), como avisar usuários e
  como registrar o ocorrido sem expor segredos.
- Deixar explícito no README e no `SECURITY.md` o que **não** existe: OAuth próprio, contas por
  usuário e auditoria de segurança independente. Auditoria externa só entra no plano quando houver
  uso público que a justifique e quem a faça; até lá, a revisão é do mantenedor e de quem quiser
  contribuir pelo canal privado.

**Pronto quando:** os testes cobrem as proteções descritas, o plano de incidentes está publicado e
nenhum texto do projeto sugere uma garantia de segurança que o código não oferece.

#### 4. Termos de uso da API da CGU, LGPD e responsabilidade pelo uso (issue #16)

**Objetivo:** deixar claro quem responde pelo quê quando um servidor multiplica usuários sobre uma
API pública com dados pessoais.

**O que já existe:** o README declara que o projeto é independente e não oficial, sem vínculo com a
CGU, e traz a seção "Uso responsável e LGPD"; cada instalação usa a própria chave, e a chave por
usuário evita que todos dividam a chave de quem opera o servidor.

**Entregáveis:**

- Revisar os termos de uso da API de Dados da CGU e registrar, com link para a fonte oficial, os
  limites e condições que afetam um servidor compartilhado: limites por chave, consultas restritas,
  suspensão por excesso e finalidade das consultas.
- Um texto curto para quem opera um servidor para outras pessoas: a chave de cada usuário é
  responsabilidade de quem a cadastrou; quem opera não deve guardar, registrar em log nem reutilizar
  chaves alheias; consultas com dados pessoais seguem a LGPD mesmo sendo dados públicos.
- Conferir se README, página de entrada da chave e mensagens de erro dizem a mesma coisa, sem
  prometer conformidade jurídica que o projeto não pode garantir.

**Pronto quando:** um operador novo entende, só lendo o repositório, quais são os limites da API,
qual é a responsabilidade dele e a de cada usuário, e onde estão os termos oficiais da CGU.

### Fase 3 — Sustentação, adoção e compatibilidade

#### 5. Governança, manutenção e política de suporte (issue #17)

**Objetivo:** reduzir o risco de o projeto depender de uma pessoa só, sem criar burocracia que um
projeto individual não sustenta.

**O que já existe:** contribuição somente por pull request, branch `main` protegido, `CODEOWNERS`,
código de conduta, changelog e versionamento semântico; a publicação no PyPI é automática a partir
da release.

**Entregáveis:**

- Uma política de suporte publicada: quais versões recebem correção, onde relatar erro, onde relatar
  falha de segurança, tempo de resposta esperado sem promessa rígida e o que acontece se o mantenedor
  ficar indisponível.
- Atualizar a tabela de versões com suporte do `SECURITY.md` para acompanhar a versão atual.
- Registrar como outra pessoa poderia assumir a manutenção (acesso ao PyPI, ao registro MCP e às
  rotinas do GitHub Actions) e avaliar, só se houver contribuidores recorrentes, mover o projeto
  para uma organização ou formar um comitê de manutenção.

**Pronto quando:** quem depende do servidor sabe o que esperar de suporte e continuidade, e a
passagem de manutenção não depende de conhecimento que só está na cabeça do mantenedor.

#### 6. Adoção, documentação, exemplos e compatibilidade com clientes (issue #18)

**Objetivo:** facilitar o primeiro uso e deixar claro onde o servidor já foi testado.

**O que já existe:** instalação pelo PyPI com `uvx`, instruções para Claude Desktop e Claude Code
(stdio), conector personalizado no Claude (HTTP), roteiros prontos, `server.json` para o registro
oficial de servidores MCP e Dockerfile.

**Entregáveis:**

- Exemplos curtos e reais de perguntas e respostas (sem dados pessoais), cobrindo fornecedor,
  gastos de um órgão e dinheiro federal no município, ligados aos roteiros prontos.
- Uma tabela de compatibilidade com os clientes MCP testados (transporte, elicitação por URL para a
  chave por usuário e limitações conhecidas), atualizada a cada versão relevante.
- Conferir a cada release se README, `server.json`, registro MCP e página do PyPI contam a mesma
  versão e as mesmas funcionalidades.

**Pronto quando:** uma pessoa nova instala, faz a primeira consulta seguindo só o README e sabe, antes
de começar, se o cliente dela é compatível e com quais limitações.

## Já feito

| Versão | Melhoria |
|---|---|
| 0.2.0 | Proteção do modo HTTP com token ou caminho secreto |
| 0.2.0 | Pacote no PyPI (`uvx mcp-portal-transparencia`) e registro oficial de servidores MCP |
| 0.2.0 | Valores em reais como número, totais em cada lista e a ferramenta `buscar_orgao` |
| 0.3.0 | Dossiê do fornecedor por CNPJ (`dossie_fornecedor`) |
| 0.3.0 | Conferência semanal do catálogo com a documentação oficial da API |
| 0.3.0 | Testes contra a API real, rodando só com a chave |
| 0.4.0 | Chave de API de cada usuário, informada fora da conversa (`configurar_chave`) |
| 0.4.1 | `buscar_orgao` acha órgãos na API real e guarda a lista de órgãos por um dia |
| 0.5.0 | Roteiros prontos no menu do cliente MCP: investigar fornecedor, gastos de um órgão e dinheiro federal no município |
| 0.29.0 | Concentração de fornecedores federais na minha cidade (`concentracao_fornecedores_cidade`, 47ª ferramenta): período (padrão: 12 meses até o último mês fechado, no máximo 24 meses, filtro opcional por órgão superior), soma por CNPJ dos recursos recebidos por favorecidos do município, participação dos 5/10 maiores e índice de concentração HHI com fórmula declarada, denominador explícito (só favorecidos com CNPJ; pessoa física e outro código fora do denominador, contados na cobertura), maiores fornecedores com cruzamento sugerido, empate no corte sinalizado, cartão compartilhável, roteiro de perguntas e exportação Markdown/CSV; percentual e HHI omitidos com base zero, negativa ou parcial, ausência nunca vira zero nem "sem concentração"; sem ranking de "suspeitos", score de risco, recomendação de investigação contra empresa específica nem dados pessoais de sócios (issue #144) |
| 0.28.0 | Calendário do dinheiro federal na minha cidade (`calendario_dinheiro_federal_cidade`, 46ª ferramenta): ano (padrão: último ano fechado) e ano anterior mês a mês, transferências da União e benefícios sociais em séries separadas nunca somadas, participação de cada mês no total dos meses fechados comparáveis com fórmula declarada, concentração (maior mês, três maiores, último trimestre e composição do maior mês por grupo), comparação com o ano anterior só nos meses comparáveis dos dois anos, cartão compartilhável, roteiro de perguntas e exportação Markdown/CSV; mês vazio, com falha, aberto, futuro ou parcial nunca vira zero, percentual omitido com base zero, negativa ou parcial; sem previsão de repasse futuro, score de risco nem ranking de municípios (issue #148) |
| 0.27.0 | Painel visual da cidade (MCP App) em `panorama_municipio` e `o_que_mudou_na_cidade`: painel interativo em clientes MCP Apps com seletores de município, UF e mês, seções separadas nunca somadas, meses comparados com denominador, indisponível declarado e copiar o cartão exatamente como veio, com fallback textual completo; testado sem internet, ainda não num cliente MCP Apps real; nenhuma ferramenta nova, segue com 45 (issue #145) |
| 0.26.0 | Vigia local de novidades da minha cidade (`criar_vigia_cidade`, `listar_vigias_cidade`, `conferir_vigias_cidade` e `remover_vigia_cidade`, 42ª a 45ª ferramentas): acompanhamento de um município sem conta nem alerta automático, com recorte e última leitura num arquivo JSON local, conferência explícita com estado declarado, cartão só com novidade e roteiro de acompanhamento mensal (issue #139) |
| 0.25.0 | O que mudou na minha cidade (`o_que_mudou_na_cidade`, 41ª ferramenta): resumo mensal de mudanças com comparação mensal e interanual, o que não mudou, cartão compartilhável e roteiro de acompanhamento (issue #136) |
| 0.24.0 | Pacote instalável `.mcpb` com primeira pergunta guiada: geração reproduzível com soma de verificação, campo protegido para a chave do próprio usuário e asset na release a partir desta versão; instalação real no Claude Desktop ainda sem registro de teste (issue #132) |
| 0.23.0 | Instalação em um clique por cliente: botões do VS Code e do Cursor nos READMEs com o passo da chave antes dos botões (nenhuma chave real nos links, que leem a chave do ambiente) e configuração gerada para Claude Desktop, Claude Code e Codex, com `scripts/gerar_instalacao.py` como fonte única (issue #129) |
| 0.22.0 | Como obter e configurar a chave da API em linguagem natural (`como_obter_chave`, 40ª ferramenta, e roteiro *Obter a chave da API*, 8º roteiro; issue #126) |
| 0.21.0 | Trilha do recurso (emenda → convênio ou contrato → empenho → liquidação → pagamento → beneficiário final, com lacunas declaradas) e dispensas repetidas (concentração por fornecedor, distribuição em relação ao limite de dispensa por valor e objetos semelhantes, em linguagem descritiva), 38ª e 39ª ferramentas (issues #121 e #122) |
| 0.20.0 | OAuth 2.1 no modo HTTP como resource server, sem cobrança (validação de access tokens JWT de provedor externo, metadados RFC 9728, recusas RFC 6750; modo local gratuito e completo), cenário `api_real` do `dossie_convenio` com roteiro das validações reais pendentes e badges/seção "Onde o projeto aparece" nos READMEs (item 20, issues #115 e #116, fechadas com as limitações registradas) |
| 0.19.0 | Dossiê do convênio: concedente, convenente, valores com percentual liberado só quando comparável, vigência, emendas relacionadas e sanções do convenente (`dossie_convenio`, 37ª ferramenta, item 27, issue #111) |
| 0.18.0 | Simetria com os irmãos: `cobertura_e_metodologia` (36ª ferramenta), bloco `cruzamento_sugerido` por município/CNPJ e exemplo de mapa de emendas nos READMEs (item 26) |
| 0.17.0 | Execução orçamentária: orçamento previsto × empenhado, liquidado e pago (`execucao_orcamentaria`, item 25, issue #93) |
| 0.16.0 | Dossiê da licitação ponta a ponta: itens, participantes, contratos e empenhos (`dossie_licitacao`, item 24, issue #92) |
| 0.15.0 | Emendas parlamentares: autor, destino e execução por etapa (`panorama_emendas`, item 23, issue #91) |
| 0.14.0 | Pedido de estrela no GitHub na resposta do conector, uma vez por sessão e desligável |
| 0.13.0 | Comparação entre períodos (`comparar_gastos_orgao` e `comparar_periodos_municipio`) e seção "Projetos irmãos" citando o preco-na-bomba-mcp |
| 0.12.0 | Panorama do município (`panorama_municipio`): transferências, benefícios em totais e maiores favorecidos |
| 0.11.0 | Cache de respostas de consultas repetidas, só em memória e separado por chave de API |
| 0.10.0 | Imagem Docker pronta publicada a cada release no GHCR (amd64 e arm64) |
| 0.9.1 | Endurecimento da cadeia de publicação: atestações no PyPI, SBOM na release, ações fixadas por SHA e selo OpenSSF Scorecard |
| 0.9.0 | Exportação em Markdown e CSV nas ferramentas combinadas (dossiê, sanções e resumo) |
| 0.8.0 | Código IBGE pelo nome do município (`buscar_municipio`), com a lista do IBGE no pacote |
| 0.7.1 | Descrições das ferramentas mais ricas: quando usar, quando não usar e exemplo |
| 0.7.0 | Exportação de relatório em Markdown e CSV, com a fonte junto |
| 0.6.0 | Fonte e trilha de auditoria em cada resposta de consulta |
| 0.5.5 | Exemplos de perguntas, tabela de compatibilidade e checklist de conferência por release |
| 0.5.4 | Política de suporte e plano de continuidade (`SUPPORT.md`) |
| 0.5.3 | README em inglês e configurações para outros clientes, validação contra a API real publicada, revisão de segurança do modo HTTP e documento de uso responsável |
| 0.5.2 | Catálogo atualizado para 133 consultas da API oficial, com Auxílio Reconstrução e o grupo de emendas e convênios |
| 0.5.1 | README atualizado para o estado do projeto, seção "Na mídia" e roadmap em fases com o plano das considerações do artigo da ALT Digital LATAM |
