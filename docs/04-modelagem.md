# 4. Modelagem

## Modelo de dados (ER)

```mermaid
erDiagram
    USUARIO ||--o{ CHAMADO : "abre"
    USUARIO |o--o{ CHAMADO : "atende"
    CHAMADO ||--o{ COMENTARIO : "tem"
    CHAMADO ||--o{ HISTORICO : "registra"
    USUARIO ||--o{ COMENTARIO : "escreve"

    USUARIO {
        int id PK
        string nome
        string email UK
        string papel "solicitante | atendente | gestor"
        bool ativo
        datetime criado_em
    }
    CHAMADO {
        int id PK
        string titulo
        text descricao
        string categoria
        string prioridade "baixa | media | alta | critica"
        string status
        int solicitante_id FK
        int atendente_id FK "opcional"
        datetime prazo "SLA"
        int nivel_escalonamento
        datetime criado_em
        datetime atualizado_em
        datetime resolvido_em
    }
    COMENTARIO {
        int id PK
        int chamado_id FK
        int autor_id FK
        text texto
        datetime criado_em
    }
    HISTORICO {
        int id PK
        int chamado_id FK
        int autor_id FK "nulo = automação"
        string evento
        string descricao
        datetime criado_em
    }
```

Os campos `status`, `prioridade` e `prazo` têm índice, porque são os filtros mais usados na fila de atendimento.

## Ciclo de vida do chamado

Máquina de estados implementada em `app/regras.py` (RN03):

```mermaid
stateDiagram-v2
    [*] --> aberto
    aberto --> em_atendimento: atribuir atendente
    aberto --> cancelado
    em_atendimento --> aguardando_solicitante: precisa de informação
    aguardando_solicitante --> em_atendimento: solicitante respondeu
    em_atendimento --> resolvido
    em_atendimento --> cancelado
    aguardando_solicitante --> cancelado
    resolvido --> em_atendimento: reabrir
    resolvido --> fechado: solicitante confirma ou 72h sem retorno
    fechado --> [*]
    cancelado --> [*]
```

## Diagrama de classes (camadas)

```mermaid
classDiagram
    direction LR
    class Rotas {
        <<FastAPI>>
        +POST /chamados
        +GET /chamados
        +POST /chamados/id/status
        +GET /indicadores
    }
    class Servicos {
        +abrir_chamado()
        +atribuir()
        +mudar_status()
        +comentar()
        +indicadores()
    }
    class Regras {
        <<funções puras>>
        +classificar_prioridade()
        +calcular_prazo()
        +validar_transicao()
        +validar_atendente()
        +elevar()
    }
    class Automacao {
        +escalonar_atrasados()
        +fechar_resolvidos_antigos()
        +executar()
    }
    class Modelos {
        <<SQLAlchemy>>
        Usuario
        Chamado
        Comentario
        Historico
    }
    Rotas --> Servicos
    Rotas --> Automacao
    Servicos --> Regras
    Servicos --> Modelos
    Automacao --> Regras
    Automacao --> Modelos
```

## Sequência: abertura de chamado

```mermaid
sequenceDiagram
    actor S as Solicitante
    participant API as API (rotas)
    participant SV as Serviços
    participant RG as Regras
    participant BD as Banco de dados

    S->>API: POST /chamados {titulo, descricao, categoria}
    API->>API: valida dados (Pydantic)
    API->>SV: abrir_chamado(dados)
    SV->>BD: solicitante existe?
    SV->>RG: classificar_prioridade(categoria, texto)
    RG-->>SV: critica
    SV->>RG: calcular_prazo(critica, agora)
    RG-->>SV: agora + 4h
    SV->>BD: INSERT chamado + histórico
    SV-->>API: chamado
    API-->>S: 201 Created {id, prioridade, prazo}
```

## Sequência: rotina de SLA

```mermaid
sequenceDiagram
    participant CRON as Agendador (cron)
    participant AU as Automação
    participant BD as Banco de dados

    CRON->>AU: python -m app.automacao
    AU->>BD: chamados ativos com prazo < agora
    loop cada chamado atrasado
        AU->>AU: eleva prioridade e recalcula prazo
        AU->>BD: UPDATE chamado + INSERT histórico (autor = automação)
    end
    AU->>BD: resolvidos há mais de 72h
    loop cada chamado resolvido antigo
        AU->>BD: status = fechado + histórico
    end
    AU-->>CRON: resumo (escalonados, fechados)
```
