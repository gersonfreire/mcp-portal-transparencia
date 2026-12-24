# Política de segurança

## Versões com suporte

| Versão | Suporte |
| ------ | ------- |
| 0.10.x | Sim     |
| < 0.10 | Não     |

## Como relatar uma vulnerabilidade

Não abra issue pública para falhas de segurança.

Use o relato privado do GitHub: na aba **Security** do repositório, clique em
**Report a vulnerability**. Descreva o problema, como reproduzi-lo e o impacto possível.

A resposta inicial deve vir em até 7 dias. Se a falha for confirmada, a correção sai em uma nova
versão e o relato é creditado a quem o enviou, se essa pessoa quiser.

## Modo HTTP

O servidor não implementa OAuth próprio nem contas por usuário. Token e caminho secreto do modo HTTP
são compartilhados por quem os conhece, e não houve auditoria de segurança independente dessas
proteções. A revisão registrada das superfícies do modo HTTP, os limites conhecidos e o plano de
resposta a incidentes para quem opera um servidor público estão em
[docs/seguranca-http.md](docs/seguranca-http.md).

## Chave da API

- A chave do Portal da Transparência é pessoal e fica só na variável `PORTAL_TRANSPARENCIA_API_KEY`
  ou, com `MCP_CHAVE_POR_USUARIO=1`, na memória do servidor, informada pela página de link único.
  Nunca cole a chave na conversa com o assistente.
- Nunca inclua a chave em código, issues, pull requests ou logs.
- Se a sua chave vazar, cadastre-se de novo no Portal da Transparência para obter outra e apague a
  antiga de onde ela apareceu.

## Escopo

Este projeto apenas consulta a API pública da CGU. Problemas na própria API ou no site do Portal da
Transparência devem ser relatados à CGU, não aqui.
