# 1. Visão geral

## O que precisa passar de um turno pro outro

Imagine que o sistema de notas fiscais caiu às 8h. Alguém avisou no WhatsApp, outra pessoa já começou a verificar o problema e, quando o próximo atendente chega, o sistema ainda está fora do ar. Ele tem que achar a conversa certa antes de conseguir ajudar.

Usei esse cenário pra definir o que guardar em cada chamado. Quem abriu o pedido consegue consultar o andamento pelo número. O atendente vê o responsável, o prazo e os comentários. Quem acompanha a equipe pode filtrar os atrasados e consultar o tempo médio de resolução.

## O que a API faz sozinha

Na abertura, a API usa a categoria e o texto para definir a prioridade se ninguém a informou. A partir dela, calcula o prazo em horas corridas. Uma rotina separada procura chamados vencidos e fecha os que continuam resolvidos depois do período de espera.

O histórico permite distinguir uma mudança feita por alguém da equipe de uma mudança feita pela rotina. É por isso que o registro da automação tem `autor_id` nulo.

## Limites da demonstração

A entrada dos pedidos é pela API. O WhatsApp e o e-mail fazem parte do cenário, sem integração com o sistema. Para testar no navegador, uso o Swagger em `/docs`.

Os usuários têm papéis cadastrados, mas a API ainda recebe o ID do autor na requisição e não autentica quem está enviando o pedido. Uso apenas dados fictícios. Login e controle de acesso seriam os primeiros passos antes de colocar a API à disposição de uma equipe.

[Requisitos e regras de negócio](02-requisitos.md) · [Voltar ao projeto](../README.md)
