# Checklist de release

Conferência para cada nova versão, para README, PyPI e registro oficial de servidores MCP
contarem a mesma versão e as mesmas funcionalidades.

## Antes do merge do PR de versão

- [ ] Versão igual nos quatro lugares: `pyproject.toml`, `server.json` (dois campos) e
      `src/portal_transparencia_mcp/__init__.py`.
- [ ] README com versão e data atualizadas nos dois pontos de versão atual, sem tocar nas
      menções históricas.
- [ ] `CHANGELOG.md` com a seção da versão e os links de comparação atualizados.
- [ ] `ROADMAP.md` com a linha da versão em "Já feito".
- [ ] `SECURITY.md` cobrindo a série da versão (ex.: 0.5.x).
- [ ] Descrição curta idêntica em `pyproject.toml` e `server.json` — é ela que vale no
      PyPI e no registro.
- [ ] Suíte completa passando; contagens citadas no README (consultas, ferramentas,
      testes) conferidas contra o código.

## Depois do merge

- [ ] Release no GitHub com a tag `vX.Y.Z`, marcada como mais recente, notas iguais à
      seção do CHANGELOG.
- [ ] Workflow "Publicar no PyPI" concluído com sucesso (recarregar a página da execução
      antes de concluir que travou: ela já exibiu "Queued" com a publicação pronta).
- [ ] Página do PyPI mostrando a nova versão e o README novo.
- [ ] Registro oficial de servidores MCP publicado com a nova versão como `latest`
      (passo a passo em [publicar-no-registro-mcp.md](publicar-no-registro-mcp.md); pede
      autorização no navegador, código válido por cerca de 15 minutos).
- [ ] Assets `.mcpb` e `.mcpb.sha256` anexados à release pela rotina de publicação e
      conferidos na lista de assets (nome com a versão da release); só então README e
      vitrine apontam para o download do pacote.
- [ ] Nenhuma página pública (GitHub, PyPI, registro) anunciando versão ou
      funcionalidade diferente das demais.
