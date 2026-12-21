# Sistema de chamados

[![Testes da API](https://github.com/silvaguh747-oss/sistema-de-chamados/actions/workflows/ci.yml/badge.svg)](https://github.com/silvaguh747-oss/sistema-de-chamados/actions/workflows/ci.yml)

Se eu pego um chamado no meio do atendimento, quero saber quem já mexeu nele, o que foi feito e quanto tempo ainda tenho pra resolver. É o que dá pra consultar nos detalhes do chamado na API que montei em Python com FastAPI e SQLite.

A parte que mais me interessou foi automatizar a cobrança de prazo. Se um chamado já está na prioridade máxima e atrasa de novo, como eu descubro que é o segundo atraso? Separei a prioridade do número de vezes que o chamado passou do prazo. Dá pra ver a diferença nos dados de exemplo.

## Rodando no PC

Na pasta do projeto, com Python 3.11 ou mais recente, crie o ambiente virtual.

```bash
python -m venv .venv
```

Ative com `.\.venv\Scripts\Activate.ps1` no PowerShell ou `source .venv/bin/activate` no Linux e no macOS. Depois rode os três comandos na mesma janela.

```bash
python -m pip install -e ".[dev]"
python -m scripts.popular_dados
python -m uvicorn app.main:app --reload
```

Abra [localhost:8000/docs](http://localhost:8000/docs). Dá pra testar as rotas ali mesmo, em **Try it out** e **Execute**. O script só cadastra os exemplos se ainda não houver usuários no banco.

## Dois chamados que já passaram do prazo

Com o banco recém-criado, abra `GET /chamados?atrasados=true`. Deixei dois casos vencidos de propósito.

| Chamado | O que aconteceu | Prazo inicial | Depois de rodar a automação |
|---|---|---|---|
| #1 · ERP fora do ar | A equipe ficou sem emitir notas há 6 horas | 4 h | Continua crítico e passa para o nível 1 de escalonamento |
| #3 · Wi-Fi lento | A conexão cai durante as reuniões há 10 horas | 8 h | Passa de alta para crítica e também chega ao nível 1 |

Execute `POST /automacao/executar` uma vez. Com os dados iniciais, a resposta é esta.

```json
{
  "escalonados": [1, 3],
  "fechados_automaticamente": []
}
```

Agora abra `GET /chamados/3` e confira o último item de `historico`. O campo `autor_id` vem como `null` porque a mudança foi automática. Os dois chamados ganharam mais 4 horas. Se você rodar a rotina de novo logo em seguida, a lista de escalonados volta vazia.

Já o chamado #4, do teclado, está aguardando uma resposta de quem abriu o pedido. O prazo dele venceu, mas, enquanto estiver nesse status, ele fica fora da cobrança. Ao retomar o atendimento, vale o prazo que já estava gravado.

## Abrindo um chamado sobre uma ordem de serviço

Em `POST /chamados`, experimente este pedido sem preencher a prioridade.

```json
{
  "titulo": "Erro ao salvar a ordem de serviço",
  "descricao": "Preencho os dados, clico em salvar e a tela volta em branco.",
  "categoria": "software",
  "solicitante_id": 1
}
```

A categoria `software` começa com prioridade média (24 h). A palavra “erro” no título eleva a prioridade para alta (8 h). Troque o título por “Sistema de ordens de serviço fora do ar” e envie outra vez. O novo chamado vai entrar como crítico (4 h). Se você informar a prioridade, ela prevalece.

Pra acompanhar o primeiro pedido até a solução, use o `id` da resposta no lugar de `{id}`.

| Ação | Rota | Corpo da requisição |
|---|---|---|
| Passar o chamado para o atendente | `POST /chamados/{id}/atribuir` | `{"atendente_id":3,"autor_id":5}` |
| Registrar o diagnóstico | `POST /chamados/{id}/comentarios` | `{"autor_id":3,"texto":"A falha acontece quando o campo de setor fica vazio."}` |
| Marcar como resolvido | `POST /chamados/{id}/status` | `{"autor_id":3,"status":"resolvido","observacao":"Corrigi a validação e testei o cadastro."}` |

A atribuição já coloca o pedido em atendimento. Se tentar passar direto de aberto para resolvido, a API devolve HTTP 422 e indica quais mudanças são permitidas. Em `GET /indicadores` dá pra conferir o volume da fila e o tempo médio de resolução.

## Onde ficam as regras

- [Prioridade e prazos](app/regras.py) — uso palavras-chave no título e na descrição. A regra também encontra “urgente” em “não é urgente”. É um limite dessa abordagem.
- [Atendimento](app/servicos.py) — a atribuição, a mudança de status e o histórico ficam juntos.
- [Automação](app/automacao.py) — a rotina recalcula os prazos vencidos e fecha os chamados que continuam resolvidos há mais de 72 horas. Comentar, por si só, não reabre o chamado.

Organizei a análise em cinco partes. Dá pra começar pela [visão geral](docs/01-visao-geral.md), conferir os [requisitos](docs/02-requisitos.md) e os [casos de uso](docs/03-casos-de-uso.md) ou ir direto aos [diagramas](docs/04-modelagem.md) e às [decisões de arquitetura](docs/05-arquitetura.md).

## Automação e testes

Com a API local, rode `python -m app.automacao` em outro terminal, na mesma pasta e com o ambiente ativado, para fazer uma verificação avulsa.

Com Docker, `docker compose up --build` inicia a API e uma rotina que verifica a fila a cada 15 minutos. O banco fica em um volume separado do banco local. Para carregar os exemplos nesse volume, use `docker compose exec api python -m scripts.popular_dados`. Nesse modo, a rotina pode processar os atrasos antes do teste manual.

```bash
python -m pytest --cov
ruff check .
ruff format --check .
```

O [GitHub Actions](.github/workflows/ci.yml) roda os testes em Python 3.11 e 3.13, exige pelo menos 90% de cobertura e verifica se o contêiner responde em `/saude`.

Fiz este projeto para o meu portfólio, com auxílio de IA. É uma demonstração local sem login. Todos os usuários e chamados de exemplo são fictícios.

[Gustavo Bortolotti](https://github.com/silvaguh747-oss)
