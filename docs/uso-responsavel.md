# Uso responsável, termos da CGU e LGPD

Este é um projeto independente e não oficial, sem vínculo com a Controladoria-Geral da União
(CGU) nem com o Portal da Transparência. Ele apenas consulta a API de Dados que a CGU
disponibiliza. Este documento resume, com links para as fontes oficiais, os limites dessa API e
quem responde pelo quê. Ele não é parecer jurídico e não promete conformidade que o projeto não
pode garantir: em caso de dúvida, valem os textos oficiais e, se necessário, orientação jurídica
própria.

## Termos e limites da API (fonte oficial)

- A API de Dados é de livre utilização, conforme o Decreto nº 8.777/2016 — é o que diz a seção
  "Termos de uso" da página oficial: https://portaldatransparencia.gov.br/api-de-dados
- Limites por minuto, segundo a mesma página: 400 requisições das 06:00 às 23:59 e 700 das
  00:00 às 05:59 (horário de Brasília). Nas APIs restritas o limite é menor — 180 por minuto,
  como o README e o código já declaram para consultas como `despesas/documentos-por-favorecido`,
  Bolsa Família antigo, Auxílio Emergencial e Seguro Defeso por código. Exceder o limite pode
  suspender a chave; por isso o servidor espera em vez de passar do limite, usa 90% de cada
  limite por padrão e tenta de novo em HTTP 429.
- Para grandes volumes, a própria CGU recomenda as planilhas de dados abertos em vez de
  consultas pontuais em massa pela API.
- A chave é pessoal, intransferível e gratuita, obtida com conta gov.br nível prata ou ouro
  e cadastro do e-mail em
  https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email (a chave chega por e-mail;
  a ferramenta `como_obter_chave` traz o passo a passo) — guarde-a como segredo, não a
  publique em repositórios, issues ou páginas públicas e nunca a cole numa conversa.

## Quem responde pelo quê

**Quem consulta** responde pelo uso que faz dos dados: finalidade, cruzamentos, republicação e
decisões tomadas a partir deles. A chave cadastrada é responsabilidade de quem a cadastrou;
consultas feitas com ela são atribuíveis ao seu titular perante a CGU.

**Quem opera um servidor para outras pessoas** responde pela operação: manter a chave de cada
usuário só em memória e só durante a sessão, não guardar, não registrar em log e não reutilizar
chaves alheias, não compartilhar uma única chave entre vários usuários sem que eles saibam, e
deixar claro aos usuários que as consultas saem com a chave de cada um (ou, se for o caso, com a
chave do operador). Termos de uso próprios de um servidor específico são de quem opera aquela
instalação. O plano de resposta a incidentes está em
[seguranca-http.md](seguranca-http.md).

**O projeto** responde pelo código: respeitar os limites publicados, não gravar chaves em disco,
devolver erros em português claro e documentar o que não está provado. Ele não controla o que
cada instalação ou cada usuário faz com os dados.

## LGPD: dado público continua protegido

Os dados são públicos (Lei de Acesso à Informação e Decreto nº 8.777/2016), mas várias consultas
trazem dados pessoais — nome e CPF de servidores, beneficiários, portadores de cartão e pessoas
sancionadas. Pela LGPD (Lei nº 13.709/2018, art. 7º, §§ 3º e 4º), dado tornado público continua
protegido:

- use só para a finalidade que justificou a consulta (controle social, jornalismo, pesquisa,
  verificação de fornecedor etc.);
- não monte cadastros, perfis ou listas de pessoas a partir dessas consultas sem base legal
  própria;
- ao republicar, prefira o mínimo necessário e evite expor CPF/NIS quando o nome ou um recorte
  agregado basta;
- corrija ou apague o que você guardou se a finalidade acabar ou o dado se mostrar incorreto.

Nenhum texto deste projeto promete "conformidade com a LGPD" da instalação ou do uso: essa
avaliação depende da finalidade e do contexto de cada pessoa e de cada operador.
