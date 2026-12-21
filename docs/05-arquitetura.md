# 5. Decisões de arquitetura

## Onde eu mudaria o prazo de um chamado

Se a equipe decidir que o prazo da prioridade alta passa de oito para seis horas, basta mudar a tabela `SLA_HORAS` em [regras.py](../app/regras.py) e ajustar o [teste de prazos](../tests/test_regras.py). Tanto a abertura quanto o escalonamento usam a mesma função, `calcular_prazo`. Os prazos já salvos no banco continuam valendo.

Separei essas regras das rotas pra conseguir testar casos como “um chamado crítico atrasou de novo” sem precisar fazer uma requisição HTTP.

## O caminho de um pedido

1. A [rota](../app/rotas/chamados.py) recebe o pedido. O FastAPI e os [esquemas do Pydantic](../app/esquemas.py) validam os campos e montam os exemplos de `/docs`.
2. Em [servicos.py](../app/servicos.py), a função `abrir_chamado` procura o solicitante, consulta as regras e grava a abertura no histórico.
3. Os [modelos do SQLAlchemy](../app/modelos.py) ligam o chamado ao solicitante, ao atendente, aos comentários e ao histórico. Escolhi SQLite pra conseguir rodar o exemplo no PC sem instalar um servidor de banco.
4. A [rotina de SLA](../app/automacao.py) usa os mesmos modelos. Posso rodar pelo terminal, pelo endpoint de automação ou pelo serviço separado do [Docker Compose](../docker-compose.yml).

## O que o indicador de prazo mede

Um chamado que passou do prazo às 12h e foi escalonado às 12h15 recebe um novo prazo a partir das 12h15. Se a nova prioridade é crítica, ele vence às 16h15. O indicador de resolução no prazo usa o **prazo mais recente** e considera os registros com `resolvido_em` preenchido. Por isso, uma solução às 15h pode entrar como pontual mesmo depois de um atraso.

O histórico mostra que houve escalonamento. Pra medir também o cumprimento do primeiro prazo, eu guardaria esse valor em outro campo, sem alterar o cálculo atual.

As datas são gravadas em UTC, sem indicação de fuso no valor retornado. O cálculo usa horas corridas, inclusive em fins de semana.

## Configuração local

| Variável | Padrão | Uso |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./chamados.db` | Endereço do banco usado pela API e pela automação. Para testar PostgreSQL, também é preciso instalar o driver correspondente. |
| `HORAS_FECHAMENTO_AUTOMATICO` | `72` | Tempo que um pedido precisa permanecer resolvido antes do fechamento automático. |

[Diagramas](04-modelagem.md) · [Voltar ao projeto](../README.md)
