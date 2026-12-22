# Validação contra a API real

Rodada executada em 21/12/2026 21:36:44 UTC-03:00 e concluída em 21/12/2026 21:38:44 UTC-03:00, com a versão 0.5.2 do pacote e o catálogo de 133 consultas. Todos os números abaixo foram medidos ou contados pelo script nesta rodada.

## Resumo medido

- Casos planejados e executados: 26.
- Sucessos: 24 (sendo 1 sem itens em consultas em que a amostra aceitava lista vazia). Sem itens quando a amostra esperava itens: 2. Erros: 0.
- Taxa de erro por caso: 0,0%.
- Tentativas HTTP: 28, sendo 0 com status de erro (0,0% das tentativas).
- Tentativas em consulta restrita: 3.
- Duração total da rodada: 119,2 segundos, com pausa de 0,5 segundo(s) entre casos.
- Latência das ferramentas (mínima, mediana, p95 e máxima): 126 ms, 377 ms, 1653 ms e 95348 ms.
- Latência das tentativas HTTP (mínima, mediana, p95 e máxima): 125 ms, 378 ms, 30031 ms e 30032 ms.

## Verificações específicas

- Órgãos, páginas 1 e 2: paginas_distintas, com 0 registro(s) em comum.
- Contratos, páginas 1 e 2: paginas_distintas, com 0 registro(s) em comum.
- Campos de valor em reais encontrados como número: 431; ainda como texto monetário: 0.

## Resultado por caso

| # | Grupo | Consulta | Ferramenta | Endpoint | Resultado | Itens | HTTP | Tentativas | Latência da ferramenta |
|---:|---|---|---|---|---|---:|---:|---:|---:|
| 1 | Órgãos | Órgãos SIAFI pela ferramenta dedicada | `listar_orgaos` | `/api-de-dados/orgaos-siafi` | sem_itens | 0 | 200 | 1 | 284 ms |
| 2 | Órgãos e paginação | Órgãos SIAFI, página 1, pela ferramenta genérica | `consultar_endpoint` | `/api-de-dados/orgaos-siafi` | sucesso | 15 | 200 | 1 | 126 ms |
| 3 | Órgãos e paginação | Órgãos SIAFI, página 2, pela ferramenta genérica | `consultar_endpoint` | `/api-de-dados/orgaos-siafi` | sucesso | 15 | 200 | 1 | 128 ms |
| 4 | Despesas | Despesas do Ministério da Saúde em 2026 | `despesas_por_orgao` | `/api-de-dados/despesas/por-orgao` | sucesso | 6 | 200 | 1 | 375 ms |
| 5 | Contratos e paginação | Contratos do Ministério da Saúde, página 1 | `listar_contratos` | `/api-de-dados/contratos` | sucesso | 15 | 200 | 1 | 977 ms |
| 6 | Contratos e paginação | Contratos do Ministério da Saúde, página 2 | `listar_contratos` | `/api-de-dados/contratos` | sucesso | 10 | 200 | 1 | 912 ms |
| 7 | Contratos | Contratos de um fornecedor público conhecido | `contratos_do_fornecedor` | `/api-de-dados/contratos/cpf-cnpj` | sucesso | 15 | 200 | 1 | 374 ms |
| 8 | Licitações | Licitações do Ministério da Saúde em janeiro de 2026 | `listar_licitacoes` | `/api-de-dados/licitacoes` | sem_itens | 0 | 200 | 1 | 141 ms |
| 9 | Licitações | Modalidades de licitação pela ferramenta genérica | `consultar_endpoint` | `/api-de-dados/licitacoes/modalidades` | sucesso | 14 | 200 | 1 | 393 ms |
| 10 | Convênios | Convênios no Espírito Santo em um dia fechado | `listar_convenios` | `/api-de-dados/convenios` | sucesso_sem_itens | 0 | 200 | 1 | 366 ms |
| 11 | Despesas | Transferências da União para Vitória-ES em outubro de 2026 | `transferencias` | `/api-de-dados/despesas/transferencias` | sucesso | 15 | 200 | 1 | 165 ms |
| 12 | Despesas | Recursos recebidos por um favorecido público conhecido | `recursos_recebidos` | `/api-de-dados/despesas/recursos-recebidos` | sucesso | 15 | 200 | 1 | 381 ms |
| 13 | Emendas | Emendas parlamentares de 2026 | `listar_emendas` | `/api-de-dados/emendas` | sucesso | 15 | 200 | 1 | 423 ms |
| 14 | Emendas | Relação entre emendas e convênios (consulta nova) | `consultar_endpoint` | `/api-de-dados/emendas/convenios` | sucesso | 15 | 200 | 1 | 150 ms |
| 15 | Emendas | Parcerias de emendas parlamentares (consulta nova) | `consultar_endpoint` | `/api-de-dados/emendas/parcerias` | sucesso | 15 | 200 | 1 | 135 ms |
| 16 | Emendas | Planos de trabalho das parcerias de emendas (consulta nova) | `consultar_endpoint` | `/api-de-dados/emendas/parcerias/plano-de-trabalho` | sucesso | 15 | 200 | 1 | 1653 ms |
| 17 | Benefícios | Novo Bolsa Família em Brasília-DF, outubro de 2026 | `beneficios_por_municipio` | `/api-de-dados/novo-bolsa-familia-por-municipio` | sucesso | 1 | 200 | 1 | 378 ms |
| 18 | Benefícios | Auxílio Reconstrução em Porto Alegre-RS, junho de 2024 (consulta nova) | `beneficios_por_municipio` | `/api-de-dados/auxilio-reconstrucao-por-municipio` | sucesso | 1 | 200 | 1 | 377 ms |
| 19 | Benefícios | Auxílio Brasil disponibilizado em Vitória-ES, novembro de 2022 (consulta nova) | `consultar_endpoint` | `/api-de-dados/auxilio-brasil-disponibilizado-beneficiario-por-municipio` | sucesso | 15 | 200 | 1 | 434 ms |
| 20 | Benefícios | BPC em Brasília-DF, outubro de 2026 | `beneficios_por_municipio` | `/api-de-dados/bpc-por-municipio` | sucesso | 1 | 200 | 1 | 353 ms |
| 21 | Servidores | Servidores civis agregados por órgão | `consultar_endpoint` | `/api-de-dados/servidores/por-orgao` | sucesso | 15 | 200 | 1 | 519 ms |
| 22 | Viagens | Viagens do Ministério da Saúde em janeiro de 2026 | `listar_viagens` | `/api-de-dados/viagens` | sucesso | 15 | 200 | 1 | 793 ms |
| 23 | Cartões de pagamento | Cartões de pagamento do Ministério da Saúde, extrato de janeiro de 2026 | `gastos_cartao_pagamento` | `/api-de-dados/cartoes` | sucesso | 15 | 200 | 1 | 388 ms |
| 24 | Sanções | Registros do CEIS | `listar_sancoes` | `/api-de-dados/ceis` | sucesso | 15 | 200 | 1 | 771 ms |
| 25 | Pessoas jurídicas | Cadastro de uma pessoa jurídica pública conhecida | `consultar_pessoa_juridica` | `/api-de-dados/pessoa-juridica` | sucesso | 1 | 200 | 1 | 370 ms |
| 26 | Despesas restritas | Documentos de pagamento de um favorecido público conhecido (API restrita) | `despesas_por_favorecido` | `/api-de-dados/despesas/documentos-por-favorecido` | sucesso | 15 | 200 | 3 | 95348 ms |

## Falhas e pontos de atenção conhecidos

- `orgaos-dedicada` (/api-de-dados/orgaos-siafi): sem_itens, HTTP 200 — a consulta respondeu sem itens para os filtros da amostra.
- `licitacoes` (/api-de-dados/licitacoes): sem_itens, HTTP 200 — a consulta respondeu sem itens para os filtros da amostra.

## Metodologia

A amostra tem 26 casos planejados, executados em sequência, um de cada vez. Cada caso foi desenhado para fazer uma requisição HTTP; se o cliente repetir uma chamada por falha passageira, a nova tentativa entra na contagem de tentativas HTTP do relatório.

A amostra cobre ferramentas dedicadas, a ferramenta genérica `consultar_endpoint`, paginação (páginas 1 e 2 de órgãos e de contratos), valores em reais como número, consultas novas do catálogo e uma consulta restrita. Os parâmetros são públicos e de períodos fechados; não há CPF, NIS nem outro identificador de pessoa física. O único documento usado é um CNPJ público conhecido, o mesmo dos testes contra a API real.

Entre um caso e outro há uma pausa configurável (padrão de 0,5 segundo), além do limitador de requisições do próprio servidor. Os limites publicados pelo Portal e registrados no código são 400 requisições por minuto das 06:00 às 23:59, 700 por minuto da 00:00 às 05:59 e 180 por minuto nas APIs restritas, sempre no horário de Brasília. A rodada não tenta medir nem forçar esses limites; ela apenas fica muito abaixo deles.

Para cada caso, o script confere se a ferramenta devolveu itens no formato esperado, se os campos mínimos estão presentes quando eles são conhecidos, se a paginação informada bate com a página pedida e, nas consultas com dinheiro, se os valores em reais voltaram como número. O relatório guarda contagens, status HTTP, latências e classificações. Ele não guarda a chave, cabeçalhos, respostas completas nem dados pessoais. O tempo limite de cada tentativa HTTP é de 30 segundos; falhas passageiras seguem as novas tentativas já existentes no cliente. O p95 de latência usa o método do posto mais próximo (nearest-rank).

### Amostra

| # | Grupo | Consulta | Ferramenta | Endpoint | Parâmetros públicos |
|---:|---|---|---|---|---|
| 1 | Órgãos | Órgãos SIAFI pela ferramenta dedicada | `listar_orgaos` | `/api-de-dados/orgaos-siafi` | `{"descricao": "saúde", "pagina": 1, "sistema": "siafi"}` |
| 2 | Órgãos e paginação | Órgãos SIAFI, página 1, pela ferramenta genérica | `consultar_endpoint` | `/api-de-dados/orgaos-siafi` | `{"pagina": 1}` |
| 3 | Órgãos e paginação | Órgãos SIAFI, página 2, pela ferramenta genérica | `consultar_endpoint` | `/api-de-dados/orgaos-siafi` | `{"pagina": 2}` |
| 4 | Despesas | Despesas do Ministério da Saúde em 2026 | `despesas_por_orgao` | `/api-de-dados/despesas/por-orgao` | `{"ano": 2026, "orgao_superior": "36000", "pagina": 1}` |
| 5 | Contratos e paginação | Contratos do Ministério da Saúde, página 1 | `listar_contratos` | `/api-de-dados/contratos` | `{"codigo_orgao": "36000", "data_final": "31/01/2026", "data_inicial": "01/01/2026", "pagina": 1}` |
| 6 | Contratos e paginação | Contratos do Ministério da Saúde, página 2 | `listar_contratos` | `/api-de-dados/contratos` | `{"codigo_orgao": "36000", "data_final": "31/01/2026", "data_inicial": "01/01/2026", "pagina": 2}` |
| 7 | Contratos | Contratos de um fornecedor público conhecido | `contratos_do_fornecedor` | `/api-de-dados/contratos/cpf-cnpj` | `{"cpf_cnpj": "00000000000191", "pagina": 1}` |
| 8 | Licitações | Licitações do Ministério da Saúde em janeiro de 2026 | `listar_licitacoes` | `/api-de-dados/licitacoes` | `{"codigo_orgao": "36000", "data_final": "31/01/2026", "data_inicial": "01/01/2026", "pagina": 1}` |
| 9 | Licitações | Modalidades de licitação pela ferramenta genérica | `consultar_endpoint` | `/api-de-dados/licitacoes/modalidades` | `{}` |
| 10 | Convênios | Convênios no Espírito Santo em um dia fechado | `listar_convenios` | `/api-de-dados/convenios` | `{"data_final": "02/01/2026", "data_inicial": "02/01/2026", "pagina": 1, "uf": "ES"}` |
| 11 | Despesas | Transferências da União para Vitória-ES em outubro de 2026 | `transferencias` | `/api-de-dados/despesas/transferencias` | `{"codigo_ibge": "3205309", "mes_ano": "202610", "pagina": 1}` |
| 12 | Despesas | Recursos recebidos por um favorecido público conhecido | `recursos_recebidos` | `/api-de-dados/despesas/recursos-recebidos` | `{"codigo_favorecido": "00000000000191", "mes_fim": "10/2026", "mes_inicio": "01/2026", "pagina": 1}` |
| 13 | Emendas | Emendas parlamentares de 2026 | `listar_emendas` | `/api-de-dados/emendas` | `{"ano": 2026, "pagina": 1}` |
| 14 | Emendas | Relação entre emendas e convênios (consulta nova) | `consultar_endpoint` | `/api-de-dados/emendas/convenios` | `{"pagina": 1}` |
| 15 | Emendas | Parcerias de emendas parlamentares (consulta nova) | `consultar_endpoint` | `/api-de-dados/emendas/parcerias` | `{"pagina": 1}` |
| 16 | Emendas | Planos de trabalho das parcerias de emendas (consulta nova) | `consultar_endpoint` | `/api-de-dados/emendas/parcerias/plano-de-trabalho` | `{"pagina": 1}` |
| 17 | Benefícios | Novo Bolsa Família em Brasília-DF, outubro de 2026 | `beneficios_por_municipio` | `/api-de-dados/novo-bolsa-familia-por-municipio` | `{"codigo_ibge": "5300108", "mes_ano": "202610", "programa": "novo-bolsa-familia"}` |
| 18 | Benefícios | Auxílio Reconstrução em Porto Alegre-RS, junho de 2024 (consulta nova) | `beneficios_por_municipio` | `/api-de-dados/auxilio-reconstrucao-por-municipio` | `{"codigo_ibge": "4314902", "mes_ano": "202406", "programa": "auxilio-reconstrucao"}` |
| 19 | Benefícios | Auxílio Brasil disponibilizado em Vitória-ES, novembro de 2022 (consulta nova) | `consultar_endpoint` | `/api-de-dados/auxilio-brasil-disponibilizado-beneficiario-por-municipio` | `{"codigoIbge": "3205309", "mesAno": 202211, "pagina": 1}` |
| 20 | Benefícios | BPC em Brasília-DF, outubro de 2026 | `beneficios_por_municipio` | `/api-de-dados/bpc-por-municipio` | `{"codigo_ibge": "5300108", "mes_ano": "202610", "programa": "bpc"}` |
| 21 | Servidores | Servidores civis agregados por órgão | `consultar_endpoint` | `/api-de-dados/servidores/por-orgao` | `{"pagina": 1, "tipoServidor": 1}` |
| 22 | Viagens | Viagens do Ministério da Saúde em janeiro de 2026 | `listar_viagens` | `/api-de-dados/viagens` | `{"codigo_orgao": "36000", "data_ida_ate": "31/01/2026", "data_ida_de": "01/01/2026", "data_retorno_ate": "31/01/2026", "data_retorno_de": "01/01/2026", "pagina": 1}` |
| 23 | Cartões de pagamento | Cartões de pagamento do Ministério da Saúde, extrato de janeiro de 2026 | `gastos_cartao_pagamento` | `/api-de-dados/cartoes` | `{"codigo_orgao": "36000", "mes_extrato_fim": "01/2026", "mes_extrato_inicio": "01/2026", "pagina": 1}` |
| 24 | Sanções | Registros do CEIS | `listar_sancoes` | `/api-de-dados/ceis` | `{"cadastro": "ceis", "pagina": 1}` |
| 25 | Pessoas jurídicas | Cadastro de uma pessoa jurídica pública conhecida | `consultar_pessoa_juridica` | `/api-de-dados/pessoa-juridica` | `{"cnpj": "00000000000191"}` |
| 26 | Despesas restritas | Documentos de pagamento de um favorecido público conhecido (API restrita) (restrita) | `despesas_por_favorecido` | `/api-de-dados/despesas/documentos-por-favorecido` | `{"ano": 2026, "codigo_pessoa": "00000000000191", "fase": 3, "pagina": 1}` |

## Como repetir com a própria chave

É preciso uma chave gratuita da API de Dados, obtida na página de cadastro do Portal da Transparência. Não cole a chave em conversa, issue ou arquivo do repositório.

```bash
git clone https://github.com/gersonfreire/mcp-portal-transparencia.git
cd mcp-portal-transparencia
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
export PORTAL_TRANSPARENCIA_API_KEY="sua-chave"
.venv/bin/python scripts/validar_api_real.py
```

Por padrão, o script grava `docs/validacao-api-real.md` e `docs/validacao-api-real.json`. Para gravar em outro lugar, use `--saida` e `--json`. Se algum caso terminar em erro, o script ainda grava o relatório e sai com código 1, para a falha não passar despercebida.

No GitHub, a rotina manual **Validação contra a API real** faz a mesma rodada com o segredo `PORTAL_TRANSPARENCIA_API_KEY` do repositório e publica o relatório e o JSON como artefato da execução, sem commitar automaticamente. Ela não roda em pull requests nem em agenda semanal.

## O que esta rodada não prova

- Não valida uma a uma todas as consultas do catálogo; valida a amostra acima.
- Não é teste de carga nem de uso contínuo por várias pessoas ao mesmo tempo.
- Não promete disponibilidade da API nem do servidor.
- Uma consulta sem itens pode significar apenas que os filtros da amostra não encontraram registros naquele recorte; por isso ela é relatada separadamente dos erros.
- Latências são as observadas nesta rodada, neste ambiente e neste horário; não são uma média histórica nem uma garantia para outras redes.
