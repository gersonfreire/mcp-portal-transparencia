# Segurança do modo HTTP

Revisão registrada em 21/12/2026, sobre a versão 0.5.2. Este documento descreve as proteções
existentes, os limites conhecidos do desenho e o plano de resposta a incidentes para quem opera o
servidor. Ele é uma revisão do próprio projeto, **não uma auditoria de segurança independente**.

O servidor não emite tokens OAuth nem tem contas por usuário. No modo HTTP, o acesso é protegido
por um token compartilhado, por um caminho secreto compartilhado, por access tokens OAuth de um
provedor externo ou por uma combinação deles. Token e caminho secreto são compartilhados: quem
conhece um desses valores é tratado como autorizado, e o servidor não sabe qual pessoa fez cada
chamada. Com OAuth, o provedor sabe quem entrou, mas este servidor não guarda identidade, não
aplica cotas por pessoa e não cobra nada.

## Superfícies revisadas

### Token e caminho secreto

- Fora da máquina local, o servidor se recusa a iniciar sem `MCP_TOKEN` ou `MCP_SEGREDO_URL`,
  salvo se quem opera definir explicitamente `MCP_PERMITIR_SEM_AUTENTICACAO=1` por já ter outra
  proteção na frente.
- `MCP_TOKEN` exige `Authorization: Bearer <token>` no endpoint MCP. A comparação usa
  `hmac.compare_digest`. A resposta 401 não mostra o token, não guarda cache e não detalha se o
  problema foi ausência, esquema ou valor do cabeçalho.
- `MCP_SEGREDO_URL` muda o endpoint para `/mcp/<segredo>` (ou o caminho base configurado mais o
  segredo). O caminho comum responde 404. Token e caminho secreto podem ser usados juntos; nesse
  caso, os dois são exigidos.
- Valores com menos de 16 caracteres são recusados. Valores entre 16 e 31 caracteres são aceitos
  com aviso na inicialização. Para uso público, gere pelo menos 32 bytes aleatórios, por exemplo
  com `python -c "import secrets; print(secrets.token_urlsafe(32))"`, e não use palavra, nome do
  projeto ou valor reaproveitado de outro serviço.
- Não há identidade, permissão ou revogação por pessoa, nem período de sobreposição na rotação.
  Trocar o token ou o segredo e reiniciar invalida o valor antigo para todo mundo ao mesmo tempo.
- O aplicativo não limita tentativas de autenticação nem de adivinhação do caminho. A entropia do
  valor gerado é a proteção principal; quem opera um servidor público deve aplicar limite de taxa e
  alertas no proxy ou na plataforma. Não registre o cabeçalho `Authorization` nem a URL completa
  com o segredo nos logs do proxy.
- O processo serve HTTP. Em produção, termine HTTPS num proxy confiável e impeça acesso direto à
  porta do aplicativo; sem isso, token, caminho secreto, identificador de sessão e link da chave
  podem ser observados no caminho.

Verificação: `tests/test_http.py` cobre token ausente e errado, caminho secreto, uso cumulativo
dos dois, recusa de exposição sem proteção, valores curtos ou inválidos e avisos de configuração.

### OAuth de provedor externo (resource server)

Com `MCP_OAUTH_ISSUER` e `MCP_OAUTH_RESOURCE_URL` definidos, o endpoint MCP aceita
`Authorization: Bearer <access token JWT>` emitido pelo provedor configurado. A validação
confere assinatura contra o JWKS do emissor (descoberto no documento `.well-known`, com o
`issuer` do documento conferido, ou em `MCP_OAUTH_JWKS_URL`), `iss`, `aud`, validade com 30
segundos de tolerância, presença de `sub`/`client_id`/`azp` e os escopos de
`MCP_OAUTH_ESCOPOS`, quando definidos. Só algoritmos assimétricos são aceitos (padrão
`RS256,ES256`); `none` e `HS*` são recusados mesmo com o segredo certo. Token ausente ou
inválido recebe 401 e token válido sem os escopos recebe 403 `insufficient_scope`, nos dois
casos com `WWW-Authenticate` apontando o documento de metadados do recurso (RFC 9728), servido
aberto em `/.well-known/oauth-protected-resource` e com o caminho do endpoint no fim. O token
não é guardado nem registrado em log, e a resposta de recusa não o ecoa.

Configuração pela metade (escopos sem emissor, emissor sem audiência nem recurso, emissor
`http` fora da máquina local, algoritmo simétrico) impede a subida, em vez de servir sem a
proteção esperada. Ligar o OAuth não quebra o `MCP_TOKEN` já configurado: os dois valem no
mesmo cabeçalho, e o caminho secreto continua cumulativo com qualquer um deles. O modo local
(stdio) não usa OAuth e continua gratuito e completo; nenhuma ferramenta fica atrás de
pagamento.

Limites: não há emissão de tokens, contas, planos, cobrança, cotas por pessoa nem revogação
individual neste código — revogar é papel do provedor, com tokens curtos. Um provedor real e um
cliente MCP com login ainda não foram testados de ponta a ponta.

Verificação: `tests/test_oauth.py` cobre token válido, assinatura de outra chave, emissor e
audiência errados, expiração, algoritmo simétrico, escopo faltante (403), metadados abertos sem
segredo, token compartilhado ao lado do OAuth, exposição só com OAuth e configuração recusada.

### Host, Origin e DNS rebinding

Com `MCP_ALLOWED_HOSTS` definido, o SDK valida os cabeçalhos `Host` e `Origin` do endpoint MCP
contra os domínios informados e também aceita a origem `https://claude.ai`. Em `127.0.0.1`,
`localhost` ou `::1`, o SDK ativa a proteção local padrão. Fora da máquina local e sem
`MCP_ALLOWED_HOSTS`, o servidor avisa na inicialização que essa validação não está ativa; nesse
caso, ela precisa ser feita pelo proxy. A validação de `Content-Type` JSON das chamadas MCP continua
sendo feita pelo SDK.

Essa proteção não substitui token, caminho secreto nem HTTPS. Ela reduz o risco de um site ou nome
inesperado alcançar o endpoint, mas não identifica usuários.

### Página de entrada da chave

A página `/chave/<link>` só existe com `MCP_CHAVE_POR_USUARIO=1`. Nesse modo,
`MCP_URL_PUBLICA` precisa ser HTTPS sem caminho, consulta, fragmento ou credenciais embutidas;
HTTP só é aceito em `127.0.0.1` ou `localhost` para testes.

- O link é gerado com `secrets.token_urlsafe(32)`, fica ligado à sessão MCP que pediu, vale por
  10 minutos e aceita no máximo 3 envios. Pedir um link novo invalida o anterior da mesma sessão.
  Depois de salvar a chave, o link deixa de valer.
- Link inválido, expirado, já usado ou com tentativas esgotadas recebe a mesma resposta 404, sem
  dizer qual dessas situações ocorreu.
- O envio recusa `Origin` de outro site. A ausência de `Origin` é aceita porque clientes não
  navegadores podem não enviá-lo; nesses casos, o próprio link de uso único é a credencial do
  envio. Trate o link como senha temporária: ele aparece no resultado da ferramenta
  `configurar_chave` e, portanto, pode ficar no histórico da conversa ou nos registros do cliente.
  Não compartilhe o link nem peça para outra pessoa abrir.
- A página usa campo de senha, `autocomplete="off"`, limite de tamanho da chave e leitura do corpo
  com teto de 1 KiB durante o recebimento. O formato da chave é conferido antes da consulta leve de
  validação à API. A chave aceita fica só na memória, ligada à sessão; ela não entra em argumento ou
  resposta de ferramenta, disco ou mensagem de erro.
- As respostas da página levam `Cache-Control: no-store`, `Referrer-Policy: same-origin`,
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` e uma
  `Content-Security-Policy` que bloqueia scripts, enquadramento e envio para outra origem.
- Não há limite de taxa por endereço para abrir links inválidos. O token longo e aleatório torna a
  adivinhação impraticável, mas o proxy continua sendo o lugar certo para limitar varreduras e
  alertar abuso. Logs do proxy precisam mascarar `/chave/<link>`.

Verificação: `tests/test_chave_usuario.py` cobre uso único, expiração, limite de tentativas, novo
link invalidando o anterior, isolamento entre sessões, origem recusada, cabeçalhos da página, envio
grande demais, chave recusada sem ecoar a chave e apagamento com `esquecer_chave`.

### Sessões MCP e chave guardada

Com a chave por usuário ligada, o servidor mantém sessões MCP. O identificador de sessão é gerado
pelo SDK e funciona como credencial temporária: quem o conhecer e também passar pela proteção do
endpoint pode continuar aquela sessão e usar a chave guardada nela. Por isso, identificador de
sessão não deve ir para logs, capturas de tela ou mensagens de suporte.

O projeto fixa no máximo 1.000 sessões HTTP, expiração por 30 minutos de ociosidade e corpo de
requisição MCP de até 4 MiB. A chave do usuário tem validade própria, padrão de 8 horas e
configurável de 0,25 a 72 horas. Uma sessão ociosa pode expirar antes da chave; nesse caso, a chave
fica inacessível na memória até expirar, ser substituída por pressão do limite de sessões ou o
servidor reiniciar. Não há tela ou comando para listar sessões, identificar o dono de uma chave ou
apagar somente a chave de outra pessoa. `esquecer_chave` apaga a chave da própria sessão; reiniciar
o processo apaga todas as chaves e encerra todas as sessões.

O cofre em memória guarda no máximo 1.000 chaves e 1.000 links pendentes. Ao passar do limite de
chaves, a mais antiga é descartada. Isso limita consumo de memória, mas também significa que abuso
por quem já tem acesso ao endpoint pode derrubar sessões ou chaves de outras pessoas. Limite de taxa,
autenticação por usuário e cotas por identidade pertencem ao proxy quando o servidor é público.

### Rota `/health`

`GET /health` fica aberta mesmo com token e caminho secreto, para plataformas de deploy poderem
verificar o processo. Ela devolve somente status, versão, se há chave do servidor configurada e se
a chave por usuário está ligada — nunca valores de chave, token, segredo, sessão ou link. A resposta
leva `Cache-Control: no-store` e `X-Content-Type-Options: nosniff`.

Mesmo assim, ela revela a versão e parte da configuração a quem alcançar o servidor. Se isso não for
aceitável no seu ambiente, restrinja `/health` no proxy à rede da plataforma de monitoramento.

Verificação: `tests/test_http.py` confere a rota aberta com as duas proteções ligadas e a ausência
dos segredos na resposta.

### Limites de requisições

Há dois limites diferentes:

1. **Limite de saída para a API da CGU.** O cliente espera em vez de exceder os limites publicados
   do Portal, usando por padrão 90% deles. Cada chave de usuário tem seu próprio limitador,
   identificado internamente por um resumo criptográfico da chave, e as APIs restritas têm janela
   própria. Novas tentativas por 429, 5xx ou timeout também passam pelo limitador. Reiniciar o
   processo zera as janelas em memória; reiniciar repetidamente durante abuso pode, portanto,
   enfraquecer essa proteção e deve ser evitado.
2. **Limite de entrada no servidor MCP.** O aplicativo não tem cota por pessoa, endereço ou sessão,
   porque não tem contas por usuário. Ele limita sessões simultâneas, corpo das requisições, links
   pendentes, chaves guardadas, páginas por consulta e tamanho da resposta, mas isso não substitui
   limite de taxa no proxy.

Quem usa a chave compartilhada do servidor divide também a cota dela. Com chave por usuário, a cota
da API é separada por chave, mas o acesso ao endpoint continua compartilhado pelo token ou caminho
secreto.

O cache de respostas segue a mesma divisão: ele é separado por chave de API, então com chave por
usuário ninguém recebe resposta guardada com a chave de outra pessoa, e `esquecer_chave` apaga
também as respostas guardadas com aquela chave. Com a chave compartilhada do servidor, todos
dividem o mesmo balde de cache — inclusive o efeito de uma resposta marcada `"cache": true` no
bloco `fonte` indicar que a mesma consulta foi feita minutos antes por alguém. Quem opera para
outras pessoas e se preocupa com isso deve ligar a chave por usuário, encurtar o tempo de guarda
com `PORTAL_TRANSPARENCIA_CACHE_SEGUNDOS` ou desligar o cache com `0`. O cache vive só na memória
do processo e some ao reiniciar.

### Logs e mensagens de erro

- O log de acesso do Uvicorn fica desligado quando há caminho secreto ou chave por usuário, para a
  URL com segredo e os links de chave não irem ao log do processo. Com somente token e sem chave por
  usuário, o log de acesso pode ficar ligado; ele não deve registrar o cabeçalho `Authorization`.
- Com chave por usuário, os loggers do SDK que registram identificador de sessão em nível INFO são
  elevados para WARNING. No modo HTTP, um filtro mascara nos logs do SDK e do servidor valores de
  `Authorization`, `chave-api-dados`, `mcp-session-id`, links `/chave/<link>` e identificadores em
  formato UUID, inclusive em texto de exceção. O aviso de inicialização mascara o caminho secreto.
  Isso não alcança logs de proxy, plataforma ou cliente.
- O projeto não mantém trilha de auditoria de quem chamou cada ferramenta. Isso reduz exposição de
  dados, mas limita a investigação: sem logs do proxy, o operador pode não conseguir saber quem
  usou o servidor, quantas chamadas fez ou quais consultas foram feitas.
- Erros da API são resumidos em português e truncados. Se o corpo do erro ecoar exatamente a chave
  usada, ela é mascarada antes de a mensagem voltar ao cliente. Mensagens podem repetir parâmetros
  fornecidos por quem chamou a ferramenta; nunca coloque chave, token, segredo ou identificador de
  sessão como parâmetro de consulta.
- Logs de proxy, plataforma de deploy, cliente MCP e conversa estão fora do controle do projeto.
  Configure-os para mascarar `Authorization`, caminho secreto, `/chave/<link>` e
  `mcp-session-id`, e defina retenção curta para registros que possam conter esses valores.

Verificação: `tests/test_cliente.py` cobre 401/403, 429, 5xx, timeout e mascaramento da chave quando
a API a ecoa; `tests/test_http.py` cobre a máscara de credenciais e sessão nos logs. A ausência de segredos nos logs depende também da configuração do proxy e da
plataforma, que os testes do projeto não alcançam.

## O que não existe

- Emissão de tokens OAuth, contas por usuário, planos, cobrança, papéis, permissões por
  ferramenta ou revogação individual (o OAuth aqui só valida tokens de um provedor externo).
- Auditoria de segurança independente.
- Garantia de disponibilidade, de limite de abuso por pessoa ou de identificação do autor de uma
  chamada.
- Persistência das chaves de usuário: reiniciar apaga todas, e não há recuperação.
- Proteção contra quem já conhece o token, o caminho secreto, um link de chave válido ou um
  identificador de sessão válido, além dos prazos e limites descritos acima.

## Plano de resposta a incidentes

Este plano é para quem opera um servidor público ou compartilhado. Ele assume acesso ao painel ou
ambiente onde as variáveis são definidas e capacidade de reiniciar o processo. Não cole segredos em
issue, chat, captura de tela ou registro do incidente.

### Primeiros passos, em qualquer suspeita

1. **Contenha.** Se houver uso indevido em andamento, retire o servidor do ar no proxy ou restrinja
   o acesso à sua rede. Não espere identificar o autor antes de conter.
2. **Preserve o mínimo de evidência.** Guarde horário, sinais observados, versão, contagens e trechos
   de log já mascarados. Não copie token, segredo, chave, link ou identificador de sessão para o
   registro.
3. **Rotacione o acesso compartilhado.** Gere valores novos para `MCP_TOKEN` e/ou
   `MCP_SEGREDO_URL`, atualize o ambiente e reinicie. O valor antigo deixa de valer imediatamente;
   não há período de sobreposição. Atualize os clientes legítimos pelo canal já usado para
   distribuir a configuração. Com OAuth, revogue a sessão ou o cliente no provedor e, se a chave
   de assinatura vazar, rotacione-a lá: tokens já emitidos valem até expirar.
4. **Encerre sessões e chaves em memória.** Reiniciar o processo apaga links pendentes, sessões e
   chaves de usuário guardadas. Avise que cada pessoa precisará pedir um link novo se usa a própria
   chave.
5. **Verifique.** Confira `/health`, uma chamada legítima com a configuração nova e a recusa com a
   configuração antiga. Observe erros 401/404, 429 da API e volume no proxy sem registrar segredos.
6. **Avise os usuários.** Diga o que foi trocado, o que eles precisam atualizar e se devem trocar a
   própria chave da API. Não afirme que “nada foi acessado” se os logs disponíveis não permitem
   provar isso.
7. **Registre e corrija.** Anote linha do tempo, impacto conhecido, impacto desconhecido, ações,
   comunicações e a mudança que evita repetição. Falha de segurança do projeto deve ser relatada
   pelo canal privado descrito em [SECURITY.md](../SECURITY.md), não em issue pública.

### Token ou caminho secreto vazado

Trate qualquer pessoa que viu o valor como autorizada até a rotação. Gere um valor novo com pelo
menos 32 bytes aleatórios, atualize o ambiente, reinicie e redistribua somente para quem deve usar.
Se os dois mecanismos estiverem ativos e não der para saber qual vazou, troque os dois. Revise onde
o valor antigo pode ter ficado: histórico de conversa, configuração do cliente, logs do proxy,
capturas de tela, arquivos `.env` e backups. Apagar a cópia visível não substitui a rotação.

### Chave da API do servidor vazada ou suspensa

Obtenha uma chave nova pelo cadastro do Portal da Transparência, atualize
`PORTAL_TRANSPARENCIA_API_KEY`, reinicie e teste uma consulta simples. Se a chave antiga apareceu em
lugar público, considere-a comprometida mesmo depois de removê-la da página. Se o problema for
suspensão por excesso de requisições, reduza o acesso compartilhado, considere ligar a chave por
usuário e aplique limite de taxa no proxy antes de voltar ao uso normal.

### Chave de um usuário comprometida

Peça para a pessoa usar `esquecer_chave` na própria sessão e obter uma chave nova no Portal antes de
configurar de novo. Se ela não tiver mais acesso à sessão, ou se não der para saber qual sessão é
dela, o operador não consegue apagar só aquela chave: reinicie o processo para apagar todas e avise
os demais usuários. Se o link de configuração vazou, ele vale por até 10 minutos e por no máximo 3
envios; pedir um link novo na mesma sessão invalida o anterior, e reiniciar invalida todos.

### Abuso, limite estourado ou muitas sessões

Restrinja o acesso no proxy, aplique limite de taxa por endereço ou identidade do proxy e considere
trocar token/caminho secreto se o abuso vier de quem não deveria ter acesso. Evite reiniciar em
sequência: isso derruba sessões legítimas e zera as janelas do limitador de saída. Se a cota da
chave compartilhada estiver sendo consumida, ligue a chave por usuário ou coloque autenticação e
cotas por pessoa no proxy. Depois da contenção, observe 429 e volume por um período definido e
registre os números agregados, sem guardar consultas de usuários além do necessário.

### Suspeita de acesso indevido sem sinal claro

Não tente “testar” com segredos reais em canais públicos. Preserve contagens e logs mascarados,
rotacione o acesso compartilhado, reinicie para encerrar sessões e chaves em memória e avise os
usuários sobre a troca. Como o projeto não mantém trilha de auditoria por pessoa, pode ser
impossível provar quais consultas foram feitas ou se uma chave guardada foi usada. Registre essa
incerteza explicitamente em vez de concluir que não houve impacto.

## Recomendações para operar em público

- HTTPS no proxy, porta do aplicativo inacessível diretamente e `MCP_ALLOWED_HOSTS` com o domínio
  público, ou validação equivalente de Host/Origin no proxy.
- Token e/ou caminho secreto gerados com pelo menos 32 bytes aleatórios, guardados no cofre de
  segredos da plataforma e rotacionados quando alguém sair do grupo.
- Limite de taxa e alertas no proxy para o endpoint MCP, `/chave/` e tentativas de autenticação;
  restrição de `/health` quando a plataforma permitir.
- Logs sem `Authorization`, caminho secreto, link de chave e identificador de sessão, com retenção
  definida.
- Atualização rápida para versões com suporte e relato privado de vulnerabilidades pelo canal do
  [SECURITY.md](../SECURITY.md).
