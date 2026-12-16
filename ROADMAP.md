# Roadmap

Planos para o conector do Portal da Transparência. O que já saiu está no [CHANGELOG](CHANGELOG.md).
Sugestões são bem-vindas em issues; veja também o [guia de contribuição](CONTRIBUTING.md).

## Próximas melhorias (propostas)

Nenhuma delas tem data ainda.

### 1. Roteiros prontos

Comandos como "investigar fornecedor" ou "gastos de um órgão" que aparecem no menu do cliente MCP
e já encadeiam as ferramentas certas. Ficam disponíveis como
*prompts* do protocolo MCP.

### 2. Cache de respostas

Guardar por um tempo as respostas que mudam pouco, como a lista de órgãos SIAFI e SIAPE, para poupar
o limite de requisições por minuto da chave. O tempo de guarda será configurável por variável de
ambiente, e o cache fica só na memória, sem gravar nada em disco.

### 3. Panorama do município

Uma ferramenta que junta numa resposta as transferências da União, as emendas parlamentares e os
benefícios sociais de um município num período, como `dossie_fornecedor` faz para um CNPJ.

### 4. Imagem Docker pronta

Publicar a imagem no GitHub Container Registry a cada release, para rodar o modo HTTP com um só
comando (`docker run`), sem instalar Python.

### 5. Chave de API fornecida pelo próprio usuário

Hoje a chave vem só da variável de ambiente do servidor, então todos que usam o mesmo servidor HTTP
dividem a mesma chave e o mesmo limite de requisições. A ideia é uma ferramenta, por exemplo
`configurar_chave`, para cada usuário usar a própria chave, com estes cuidados:

- **A chave nunca passa pela conversa.** Ela não entra como argumento da ferramenta nem aparece em
  resposta, porque argumentos e respostas ficam no histórico da conversa e podem ir parar nos
  registros do cliente MCP e do provedor do modelo.
- **Entrada fora da conversa.** A ferramenta usa a elicitação por URL do protocolo MCP: o cliente
  abre no navegador uma página do próprio servidor, por HTTPS, onde o usuário cola a chave, e a
  conversa recebe só "chave configurada". A elicitação por formulário não serve, porque a
  especificação do MCP não permite pedir dados sensíveis por ela.
- **Link de uso único.** O endereço da página vale uma vez, expira em poucos minutos e fica ligado à
  sessão MCP que o pediu. A página tem proteção contra CSRF e responde com `Cache-Control: no-store`.
- **Só na memória.** A chave fica ligada à sessão, com prazo de validade, e nunca vai para disco,
  logs ou mensagens de erro. Ela é apagada quando a sessão termina ou quando o usuário chama
  `esquecer_chave`.
- **Chave conferida.** Antes de aceitar, o servidor faz uma consulta leve à API e só confirma se a
  chave funcionar.
- **Sem atalho inseguro.** Se o cliente não suportar a elicitação por URL, a ferramenta explica como
  definir a variável de ambiente e nunca sugere colar a chave na conversa.
- **O resto continua igual.** A chave do ambiente segue como padrão, e o modo local (stdio) continua
  lendo só a variável de ambiente, que ali já é o caminho mais seguro.

Esta melhoria não muda quem pode usar o servidor: no modo HTTP, o token ou o caminho secreto
continuam sendo a proteção de acesso.

## Já feito

| Versão | Melhoria |
|---|---|
| 0.2.0 | Proteção do modo HTTP com token ou caminho secreto |
| 0.2.0 | Pacote no PyPI (`uvx mcp-portal-transparencia`) e registro oficial de servidores MCP |
| 0.2.0 | Valores em reais como número, totais em cada lista e a ferramenta `buscar_orgao` |
| 0.3.0 | Dossiê do fornecedor por CNPJ (`dossie_fornecedor`) |
| 0.3.0 | Conferência semanal do catálogo com a documentação oficial da API |
| 0.3.0 | Testes contra a API real, rodando só com a chave |
