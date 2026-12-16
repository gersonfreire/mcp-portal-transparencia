# Roadmap

Planos para o conector do Portal da Transparência. O que já saiu está no [CHANGELOG](CHANGELOG.md).
Sugestões são bem-vindas em issues; veja também o [guia de contribuição](CONTRIBUTING.md).

## Próximas melhorias (propostas)

Nenhuma delas tem data ainda. A ordem abaixo é a sugerida, da mais simples para a mais trabalhosa.

### 1. Cache de respostas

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

### 2. Panorama do município

Uma ferramenta, `panorama_municipio`, que junta numa resposta o dinheiro federal de um município num
período, como `dossie_fornecedor` faz para um CNPJ.

- Partes: transferências da União, benefícios sociais (Novo Bolsa Família, BPC, Pé-de-Meia, Gás do
  Povo) e maiores favorecidos de recursos recebidos.
- Cada parte consultada separadamente; se uma falhar, as outras vêm mesmo assim, como no dossiê.
- Só totais dos benefícios, sem listar beneficiários, por causa dos dados pessoais.
- O roteiro "Dinheiro federal no município" passaria a usar essa ferramenta.
- Pronto quando: a ferramenta responde com as três partes e seus totais, com testes de cada parte
  e de falha parcial.

### 3. Achar o código IBGE pelo nome do município

Hoje as consultas por município pedem o código IBGE de 7 dígitos. Uma ferramenta, `buscar_municipio`,
acharia o código pelo nome e pela UF, a partir de uma lista de municípios guardada no pacote (sem
chamar outra API).

- Busca sem acento e sem diferença de maiúsculas, como `buscar_orgao`.
- Pronto quando: "Vitória, ES" e "vitoria es" devolvem 3205309.

### 4. Imagem Docker pronta

O `Dockerfile` já existe. Falta publicar a imagem no GitHub Container Registry a cada release, para
rodar o modo HTTP com um só comando (`docker run`), sem instalar Python.

- Nova rotina no GitHub Actions disparada pela release, com a tag da versão e `latest`.
- Imagem para amd64 e arm64.
- README com o comando `docker run` e as variáveis obrigatórias.
- Pronto quando: a release publica a imagem e o comando do README sobe o servidor respondendo em
  `/health`.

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
| Próxima | Roteiros prontos no menu do cliente MCP: investigar fornecedor, gastos de um órgão e dinheiro federal no município |
