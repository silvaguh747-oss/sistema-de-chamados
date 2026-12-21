# Sistema de Chamados (Help Desk)

![ci](https://github.com/silvaguh747-oss/sistema-de-chamados/actions/workflows/ci.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.11%2B-3776AB)
![fastapi](https://img.shields.io/badge/FastAPI-API%20REST-009688)
![cobertura](https://img.shields.io/badge/cobertura-96%25-brightgreen)

API de suporte de TI com **classificação automática de prioridade**, **controle de prazos (SLA)** e **escalonamento automático** de chamados atrasados.

O projeto cobre o ciclo completo de um sistema: **análise** (requisitos, casos de uso, modelagem UML) → **desenvolvimento** (API em camadas, banco de dados, regras de negócio) → **qualidade** (38 testes, 96% de cobertura, CI) → **implantação** (Docker).

## O problema

Pedidos de suporte chegando por WhatsApp e corredor, sem registro, sem prioridade e sem prazo. O gestor não sabe quantos pedidos estão abertos nem o que está atrasado. [Leia a visão geral completa →](docs/01-visao-geral.md)

## O que o sistema faz

| | |
|---|---|
| 🧠 **Prioridade automática** | "Sistema fora do ar" vira **crítico**; "não consigo acessar" vira **alta**; dúvida simples vira **baixa** |
| ⏱️ **SLA** | Prazo de 4h, 8h, 24h ou 72h conforme a prioridade |
| 🚨 **Escalonamento automático** | Chamado atrasado sobe de prioridade, ganha novo prazo e fica registrado no histórico |
| 🔁 **Ciclo de vida controlado** | Máquina de estados impede pular etapas, como fechar um chamado que nem foi atendido |
| 📜 **Auditoria** | Todo evento fica no histórico: quem fez, o quê e quando, inclusive a automação |
| 📊 **Indicadores** | Volume por status e prioridade, atrasados, % resolvido no prazo, tempo médio de resolução |
| 🤖 **Fechamento automático** | Chamado resolvido sem retorno do solicitante é fechado após 72h |

## Documentação de análise

| Documento | Conteúdo |
|---|---|
| [1. Visão geral](docs/01-visao-geral.md) | Problema, objetivo, partes interessadas, escopo |
| [2. Requisitos](docs/02-requisitos.md) | 12 requisitos funcionais, 8 não funcionais e 7 regras de negócio, cada um ligado ao código |
| [3. Casos de uso](docs/03-casos-de-uso.md) | Diagrama e especificação com fluxos principais e alternativos |
| [4. Modelagem](docs/04-modelagem.md) | Diagrama ER, máquina de estados, diagrama de classes e diagramas de sequência |
| [5. Arquitetura](docs/05-arquitetura.md) | Camadas, decisões técnicas e próximos passos |

Ciclo de vida do chamado:

```mermaid
stateDiagram-v2
    direction LR
    [*] --> aberto
    aberto --> em_atendimento
    em_atendimento --> aguardando_solicitante
    aguardando_solicitante --> em_atendimento
    em_atendimento --> resolvido
    resolvido --> em_atendimento: reabrir
    resolvido --> fechado
    aberto --> cancelado
    em_atendimento --> cancelado
    fechado --> [*]
    cancelado --> [*]
```

## Como executar

### Com Docker

```bash
docker compose up --build
```

Sobe a API em http://localhost:8000 e a rotina de SLA rodando a cada 15 minutos.

### Sem Docker

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m scripts.popular_dados                      # dados de demonstração
uvicorn app.main:app --reload
```

Abra **http://localhost:8000/docs** para testar todos os endpoints pelo navegador (Swagger).

## Exemplos reais

Abrir um chamado sem informar a prioridade:

```bash
curl -X POST localhost:8000/chamados -H "Content-Type: application/json" -d '{
  "titulo": "Sistema de vendas fora do ar",
  "descricao": "Desde as 9h ninguém consegue acessar o sistema de vendas.",
  "categoria": "software",
  "solicitante_id": 1
}'
```
```json
{"id": 7, "prioridade": "critica", "status": "aberto", "prazo": "2026-12-21T17:37:36", "atrasado": false, ...}
```

Tentar pular uma etapa:

```json
{"erro": "não é possível ir de 'aberto' para 'fechado'. Permitidos: cancelado, em_atendimento"}
```

Rodar a automação de SLA:

```bash
curl -X POST localhost:8000/automacao/executar
```
```json
{"escalonados": [1, 3], "fechados_automaticamente": []}
```

Indicadores para o gestor (`GET /indicadores`):

```json
{
  "total": 7,
  "por_status": {"aberto": 3, "em_atendimento": 1, "aguardando_solicitante": 1, "resolvido": 1, "fechado": 1},
  "por_prioridade": {"critica": 3, "alta": 1, "media": 2, "baixa": 1},
  "atrasados": 0,
  "resolvidos_no_prazo_pct": 100.0,
  "tempo_medio_resolucao_horas": 5.0
}
```

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/usuarios` | Cadastrar usuário |
| `GET` | `/usuarios` | Listar usuários |
| `POST` | `/chamados` | Abrir chamado |
| `GET` | `/chamados` | Listar, com filtros `status`, `prioridade`, `atendente_id`, `atrasados` e paginação |
| `GET` | `/chamados/{id}` | Detalhe com comentários e histórico |
| `POST` | `/chamados/{id}/atribuir` | Atribuir a um atendente |
| `POST` | `/chamados/{id}/status` | Mudar status |
| `POST` | `/chamados/{id}/comentarios` | Comentar |
| `GET` | `/indicadores` | Indicadores de atendimento |
| `POST` | `/automacao/executar` | Executar rotina de SLA |
| `GET` | `/saude` | Verificação de saúde |

## Automação agendada

A rotina de SLA também roda fora da API:

```bash
python -m app.automacao
```

```
2026-12-21 13:37:37 INFO    automacao: Escalonados: nenhum | Fechados automaticamente: nenhum
```

Agende no `cron` (`*/15 * * * *`), no Agendador de Tarefas do Windows ou como CronJob no Kubernetes. No `docker compose` ela já sobe junto.

## Qualidade

```bash
pytest --cov          # 38 testes, 96% de cobertura
ruff check . && ruff format --check .
```

- **Testes de regra de negócio:** classificação, prazos, transições válidas e inválidas.
- **Testes de API:** fluxo completo, validações, códigos de erro, filtros, paginação e indicadores.
- **Testes de automação:** escalonamento, reescalonamento e fechamento automático.
- **GitHub Actions:** lint, formatação, testes com cobertura mínima de 90% em Python 3.11 e 3.13, build da imagem Docker e teste de fumaça do container.

## Tecnologias

Python 3.11+ · FastAPI · SQLAlchemy 2 · Pydantic 2 · SQLite/PostgreSQL · pytest · Ruff · Docker · GitHub Actions · Mermaid (UML)

## Estrutura

```
app/
  main.py        # aplicação FastAPI e tratamento de erros
  rotas/         # endpoints HTTP
  servicos.py    # casos de uso
  regras.py      # regras de negócio (funções puras)
  automacao.py   # rotina de SLA (agendável)
  modelos.py     # tabelas do banco
  esquemas.py    # validação de entrada e saída
docs/            # análise: requisitos, casos de uso, UML, arquitetura
tests/           # 38 testes automatizados
scripts/         # dados de demonstração
```

## Sobre este projeto

Projeto de portfólio de **análise e desenvolvimento de sistemas**, construído com ajuda de IA. Os dados de demonstração são fictícios.
