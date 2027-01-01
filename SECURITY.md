# Política de segurança

## Versões com suporte

| Versão | Suporte |
| ------ | ------- |
| 0.28.x | Sim     |
| < 0.28 | Não     |

## Como relatar uma vulnerabilidade

Não abra issue pública para falhas de segurança.

Use o relato privado do GitHub (vulnerability disclosure):
<https://github.com/gersonfreire/mcp-portal-transparencia/security/advisories/new>
— ou, na aba **Security** do repositório, clique em **Report a vulnerability**.
Descreva o problema, como reproduzi-lo e o impacto possível.

Prazos (disclosure timeline): a resposta inicial deve vir em até 7 dias. Se a falha for
confirmada, a correção sai em uma nova versão e o relato é creditado a quem o enviou, se essa
pessoa quiser. Pedimos que a divulgação pública espere a correção publicada.

## Modo HTTP

O servidor não emite tokens OAuth nem tem contas por usuário: no modo HTTP ele pode validar
access tokens JWT de um provedor externo (`MCP_OAUTH_*`), e token compartilhado e caminho
secreto continuam compartilhados por quem os conhece. Não houve auditoria de segurança
independente dessas proteções. A revisão registrada das superfícies do modo HTTP, os limites conhecidos e o plano de
resposta a incidentes para quem opera um servidor público estão em
[docs/seguranca-http.md](docs/seguranca-http.md).

## Chave da API

- A chave do Portal da Transparência é pessoal e fica só na variável `PORTAL_TRANSPARENCIA_API_KEY`
  ou, com `MCP_CHAVE_POR_USUARIO=1`, na memória do servidor, informada pela página de link único.
  Nunca cole a chave na conversa com o assistente.
- Nunca inclua a chave em código, issues, pull requests ou logs.
- Se a sua chave vazar, cadastre-se de novo no Portal da Transparência para obter outra e apague a
  antiga de onde ela apareceu.

## Alertas do OpenSSF Scorecard

A aba **Security** mostra os alertas do Scorecard. Os corrigíveis foram tratados:
dependências das rotinas e da imagem fixadas por versão e hash
(`requirements.txt` e `requirements-dev.txt`), imagem base fixada por digest,
análise estática com CodeQL e fuzzing com ClusterFuzzLite nos conversores.

Quatro alertas são critérios da avaliação, não falhas no código, e ficam como
limitação declarada de um projeto de mantenedor único:

- **Code-Review** e **Branch-Protection**: a `main` exige pull request e bloqueia
  force push, mas não exige revisor aprovado — com um só mantenedor, exigir
  revisão travaria o projeto sem acrescentar um segundo olhar de verdade.
- **Maintained**: mede idade e ritmo de commits do repositório; só o tempo e a
  manutenção contínua mudam esse número.
- **CII-Best-Practices**: o projeto não está inscrito no programa de selo
  OpenSSF Best Practices; inscrever-se é uma decisão do mantenedor, não uma
  correção de código.

## Escopo

Este projeto apenas consulta a API pública da CGU. Problemas na própria API ou no site do Portal da
Transparência devem ser relatados à CGU, não aqui.
