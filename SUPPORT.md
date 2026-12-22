# Suporte e continuidade

Este é um projeto individual e de código aberto, mantido por uma pessoa, sem suporte comercial
e sem SLA. Esta página diz o que esperar de suporte e o que acontece se o mantenedor ficar
indisponível, para quem depende do servidor poder decidir com essa informação.

## Versões com correção

Correções saem só na versão mais recente publicada. A tabela de versões com suporte de
segurança está em [SECURITY.md](SECURITY.md). Antes de relatar um erro, atualize para a versão
mais recente: é possível que ele já tenha sido corrigido.

## Onde relatar

- **Erro ou sugestão:** abra uma issue neste repositório, usando os modelos disponíveis.
  Descreva o que você fez, o que esperava e o que aconteceu, sem incluir sua chave de API nem
  dados pessoais.
- **Falha de segurança:** não abra issue pública. Use o relato privado descrito em
  [SECURITY.md](SECURITY.md).
- **Problema na API ou no site do Portal da Transparência:** é com a CGU, não com este projeto,
  que apenas consulta a API pública.
- **Contribuição:** correções e melhorias são bem-vindas por pull request, como explica
  [CONTRIBUTING.md](CONTRIBUTING.md).

## Tempo de resposta esperado

Não há prazo garantido. Issues e pull requests são lidos e respondidos conforme a
disponibilidade do mantenedor, em geral em dias, não em horas; períodos de férias ou de maior
carga de trabalho podem alongar esse tempo. A única expectativa registrada é a do relato privado
de segurança, em [SECURITY.md](SECURITY.md). Se um erro estiver bloqueando o seu uso, diga isso
na issue e, se puder, proponha a correção em pull request: é o caminho mais rápido.

## Se o mantenedor ficar indisponível

- O código continua disponível sob a licença MIT, e as versões já publicadas no PyPI continuam
  instaláveis. Quem usa o servidor localmente (stdio) não depende de nenhum serviço do projeto
  para continuar consultando a API da CGU com a própria chave.
- As rotinas automáticas do repositório (testes, conferência semanal do catálogo e validação
  contra a API real) continuam rodando enquanto o repositório existir, mas ninguém publica
  correções nem novas versões sem um mantenedor.
- Qualquer pessoa pode fazer um fork e continuar o projeto a partir dele, respeitada a licença.
  Um fork que publique no PyPI precisa usar outro nome de pacote, e um servidor publicado no
  registro oficial de servidores MCP a partir de outra conta usa o nome daquela conta
  (`io.github.<conta>/...`), porque o nome atual está ligado à conta do mantenedor.

## Como outra pessoa assumiria a manutenção

Se um dia a manutenção passar para outra pessoa, a passagem envolve, nesta ordem:

1. **GitHub:** transferir o repositório ou adicionar o novo mantenedor como administrador,
   incluindo a proteção do branch `main`, o `CODEOWNERS` e os modelos de issue e pull request.
2. **Segredos e rotinas:** o novo mantenedor cadastra a própria chave do Portal da Transparência
   como segredo `PORTAL_TRANSPARENCIA_API_KEY` nas rotinas do GitHub Actions (a chave antiga é
   pessoal e não é transferida) e confere os workflows de testes, conferência do catálogo,
   validação contra a API real e publicação. A publicação no PyPI usa o ambiente `pypi` com
   publicação confiável (trusted publishing), sem token guardado: é preciso reconfigurar esse
   vínculo para o repositório ou a conta nova.
3. **PyPI:** adicionar o novo mantenedor como dono (owner) do projeto
   `mcp-portal-transparencia`, para ele poder publicar e administrar o pacote.
4. **Registro oficial de servidores MCP:** o nome `io.github.gersonfreire/mcp-portal-transparencia`
   está ligado à conta GitHub atual, como explica
   [docs/publicar-no-registro-mcp.md](docs/publicar-no-registro-mcp.md). Com a transferência do
   repositório para outra conta, o servidor passa a ser publicado com o nome da conta nova e a
   marca `mcp-name` no README precisa acompanhar a mudança.
5. **Documentação:** atualizar README, SECURITY.md e esta página com o novo mantenedor e
   registrar a passagem no CHANGELOG.

Nenhum valor de segredo faz parte desta lista de propósito: chaves são pessoais, ficam fora do
repositório e são recadastradas por quem assume.

## Quando reavaliar a governança

Hoje não há organização nem comitê: seria burocracia sem quem a sustente. Isso é reavaliado se
surgirem contribuidores recorrentes — por exemplo, mais de uma pessoa aprovando pull requests e
publicando versões de forma regular. Nesse caso, mover o repositório para uma organização e
formalizar quem pode publicar passa a fazer sentido, e esta página é atualizada.
