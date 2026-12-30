# Validações reais — estado e roteiro (issue #115, fechada)

Este roteiro prepara tudo o que dá para preparar sem login e deixa o passo
manual exato de cada conferência que depende de uma pessoa com acesso.
Nada aqui é resultado: enquanto um item não for executado e registrado com
data, ele continua **não provado** — e os READMEs continuam dizendo isso.

Estado em 30/12/2026: a rodada contra a API real com os 12 cenários,
incluindo o do `dossie_convenio`, foi executada com sucesso em 28/12/2026
(execução nº 8 da rotina `Teste contra a API real`); o botão Sponsor foi
conferido visualmente deslogado, apontando para `patreon.com/gersonamorim`;
e a issue #115 foi fechada com as limitações registradas. O que continua
**não provado** é VS Code e Cursor com login real — o roteiro da seção 2
segue valendo para quando esse teste for feito.

## 1. Rodada contra a API real (12 cenários)

Pré-requisito já pronto: a rotina `Teste contra a API real`
(`.github/workflows/api-real.yml`) roda às segundas, 10h de Brasília, e
também à mão. A chave é o segredo do repositório
`PORTAL_TRANSPARENCIA_API_KEY`; sem o segredo, a rotina pula sem falhar.
Os testes `api_real` nunca rodam em pull requests.

Passo manual (quem tem acesso ao repositório, no navegador):

1. Abrir a aba **Actions** do repositório.
2. Escolher **Teste contra a API real** na lista da esquerda.
3. Clicar em **Run workflow**, manter a branch `main` e confirmar.
4. Esperar terminar e abrir o resumo da execução: ele lista quantos
   cenários rodaram, passaram, falharam e foram pulados.
5. Registrar data, link da execução e os números do resumo (na issue de
   alerta, se algum cenário falhar — a própria rotina abre ou atualiza
   essa issue).

Alternativa sem navegador, para quem tem a chave no próprio ambiente
(nunca cole a chave em issue, chat ou arquivo versionado):

```bash
PORTAL_TRANSPARENCIA_API_KEY=<sua-chave> pytest -m api_real -v
```

## 2. VS Code e Cursor com login real

As configurações publicadas nos READMEs seguem a documentação oficial de
cada cliente e são conferidas offline (JSON válido, mesmo servidor e
mesma variável de chave) em `tests/test_validacoes_pendentes.py`. Isso
prova o texto, não o cliente. Para provar o cliente:

1. Instalar/abrir o cliente logado na conta de uso normal e anotar a
   versão exata (menu de ajuda/sobre).
2. Colar a configuração do README sem editar nada além de ter
   `PORTAL_TRANSPARENCIA_API_KEY` no ambiente e `uvx` no PATH.
3. Confirmar que o cliente lista as ferramentas do servidor.
4. Fazer uma consulta sem chave (ex.: `buscar_municipio` de Vitória/ES,
   código IBGE 3205309) e uma com chave (ex.: `listar_orgaos`), numa
   conversa de verdade com o modelo do cliente.
5. Registrar cliente, versão, data, sistema operacional e
   o resultado de cada passo. Só então a tabela de compatibilidade dos
   READMEs ganha a linha do cliente — com a versão e a data registradas,
   sem estimar de memória.

## 3. Botão Sponsor como visitante

O arquivo `.github/FUNDING.yml` na `main` aponta para
`patreon: gersonamorim`. Isso prova o arquivo, não o botão: o botão
também depende da opção Sponsorships nas configurações do repositório.

Conferido deslogado em 28/12/2026: o botão **Sponsor** aparece e o destino
é `patreon.com/gersonamorim`. Para reconferir: abrir a página do
repositório deslogado (janela anônima) e confirmar botão e destino. Se o
botão não aparecer, ativar em **Settings → General → Features →
Sponsorships** e conferir de novo deslogado antes de declarar pronto.

## O que continua pendente

VS Code e Cursor com login real (seção 2). A issue #115 foi fechada com
essa limitação registrada; quando o teste for feito, o registro de
cliente, versão e data entra na tabela de compatibilidade dos READMEs.
