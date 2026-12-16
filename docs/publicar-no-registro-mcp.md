# Publicar no registro oficial de servidores MCP

O [registro MCP](https://registry.modelcontextprotocol.io) lista servidores MCP para que clientes e
diretórios os encontrem. Ele guarda só os metadados (o `server.json` deste repositório). O pacote em
si continua no PyPI.

O registro confirma que o pacote é do dono do nome `io.github.gersonfreire/...` procurando esta
marca no README publicado no PyPI, que já está no topo do `README.md`:

```
mcp-name: io.github.gersonfreire/mcp-portal-transparencia
```

## Pré-requisito

A versão indicada no `server.json` precisa estar publicada no PyPI antes. Veja a seção "Versões"
do [CONTRIBUTING.md](../CONTRIBUTING.md).

## Passo a passo (Windows, PowerShell)

Rode tudo na pasta do repositório, onde está o `server.json`.

1. Instale o `mcp-publisher`:

   ```powershell
   $arch = if ([System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture -eq "Arm64") { "arm64" } else { "amd64" }; Invoke-WebRequest -Uri "https://github.com/modelcontextprotocol/registry/releases/latest/download/mcp-publisher_windows_$arch.tar.gz" -OutFile "mcp-publisher.tar.gz"; tar xf mcp-publisher.tar.gz mcp-publisher.exe; rm mcp-publisher.tar.gz
   ```

2. Entre com o GitHub:

   ```powershell
   .\mcp-publisher.exe login github
   ```

   O comando mostra um código. Abra a página de login de dispositivo do GitHub que ele indicar,
   digite o código e autorize.

3. Publique:

   ```powershell
   .\mcp-publisher.exe publish
   ```

   A resposta esperada termina com `Successfully published`.

4. Confira se o servidor aparece no registro:

   ```powershell
   Invoke-RestMethod "https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.gersonfreire/mcp-portal-transparencia"
   ```

O `mcp-publisher.exe` fica na pasta do repositório e está no `.gitignore`, para não entrar em
commits.

## Em cada nova versão

1. Publique a nova versão no PyPI (release `vX.Y.Z` no GitHub).
2. Atualize os dois campos `version` do `server.json` para o mesmo número.
3. Rode de novo `.\mcp-publisher.exe publish`. Se o login tiver expirado, repita o passo 2.

## Problemas comuns

| Mensagem | O que fazer |
|---|---|
| "Registry validation failed for package" | Confira se a versão do `server.json` já está no PyPI e se o README publicado tem a marca `mcp-name`. |
| "Invalid or expired Registry JWT token" | Rode `.\mcp-publisher.exe login github` de novo. |
| "You do not have permission to publish this server" | O login precisa ser da conta `gersonfreire`, porque o nome começa com `io.github.gersonfreire/`. |

Fonte: [Quickstart do registro MCP](https://modelcontextprotocol.io/registry/quickstart).
