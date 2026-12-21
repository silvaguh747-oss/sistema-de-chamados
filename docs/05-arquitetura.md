# 5. Arquitetura e decisões técnicas

## Camadas

```
Requisição HTTP
  └─ rotas/        recebe e valida (FastAPI + Pydantic), converte erros em códigos HTTP
      └─ servicos  casos de uso: busca dados, aplica regras, grava histórico
          ├─ regras    regras de negócio puras, sem banco, 100% testáveis
          └─ modelos   tabelas (SQLAlchemy ORM)
automacao.py       rotina agendada que reutiliza as mesmas regras e modelos
```

Cada camada só conhece a de baixo. As regras de negócio não dependem de banco nem de HTTP, então podem ser testadas isoladamente e reaproveitadas pela rotina automática.

## Decisões (ADR resumido)

| # | Decisão | Motivo | Alternativa descartada |
|---|---|---|---|
| 1 | **FastAPI** | Validação por tipos, documentação OpenAPI automática, desempenho | Flask: exigiria mais bibliotecas para validação e documentação |
| 2 | **SQLAlchemy 2** com SQLite por padrão | Zero configuração para rodar. Em produção, basta apontar `DATABASE_URL` para PostgreSQL | Escrever SQL à mão: menos portável |
| 3 | **Regras como funções puras** | Testes rápidos e regras legíveis para quem não programa | Regras espalhadas nas rotas |
| 4 | **Histórico como tabela própria** | Auditoria completa: quem mudou o quê e quando, inclusive a automação | Guardar só o status atual |
| 5 | **Automação como módulo executável** | Pode rodar por cron, Agendador do Windows, Kubernetes CronJob ou pela API | Thread dentro da API: some se a API reiniciar e duplica com várias instâncias |
| 6 | **Datas em UTC** | Evita erro de fuso e horário de verão | Hora local |

## Como evoluir

- Autenticação JWT e permissões por papel nas rotas.
- Migrações de banco com Alembic.
- Notificação por e-mail ou Teams quando um chamado for escalonado.
- SLA em horário comercial (pausa à noite e nos fins de semana).
- Interface web consumindo esta API.
