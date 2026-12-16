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
