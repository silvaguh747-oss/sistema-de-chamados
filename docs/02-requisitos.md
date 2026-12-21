# 2. Requisitos

## Requisitos funcionais

| ID | Requisito | Prioridade | Onde está |
|---|---|---|---|
| RF01 | Cadastrar usuários com papel (solicitante, atendente, gestor) | Alta | `POST /usuarios` |
| RF02 | Abrir chamado com título, descrição e categoria | Alta | `POST /chamados` |
| RF03 | Classificar a prioridade automaticamente quando não informada | Alta | `regras.classificar_prioridade` |
| RF04 | Calcular o prazo (SLA) de cada chamado | Alta | `regras.calcular_prazo` |
| RF05 | Atribuir chamado a um atendente | Alta | `POST /chamados/{id}/atribuir` |
| RF06 | Mudar status seguindo o ciclo de vida | Alta | `POST /chamados/{id}/status` |
| RF07 | Comentar em um chamado | Média | `POST /chamados/{id}/comentarios` |
| RF08 | Listar chamados com filtros (status, prioridade, atendente, atrasados) e paginação | Alta | `GET /chamados` |
| RF09 | Registrar histórico de todas as mudanças (auditoria) | Alta | tabela `historico` |
| RF10 | Escalonar automaticamente chamados com SLA estourado | Alta | `automacao.escalonar_atrasados` |
| RF11 | Fechar automaticamente chamados resolvidos sem retorno | Média | `automacao.fechar_resolvidos_antigos` |
| RF12 | Exibir indicadores de atendimento | Média | `GET /indicadores` |

## Requisitos não funcionais

| ID | Requisito | Como foi atendido |
|---|---|---|
| RNF01 | API REST documentada automaticamente | OpenAPI/Swagger em `/docs` |
| RNF02 | Validação de todos os dados de entrada | Pydantic; erros retornam HTTP 422 com a mensagem |
| RNF03 | Erros com códigos HTTP corretos | 404 (não encontrado), 409 (conflito), 422 (regra violada) |
| RNF04 | Cobertura de testes automatizados das regras e da API | 38 testes com `pytest` |
| RNF05 | Portabilidade de banco de dados | SQLAlchemy 2; troca de SQLite para PostgreSQL só pela variável `DATABASE_URL` |
| RNF06 | Fácil de implantar | Imagem Docker e `docker compose` |
| RNF07 | Qualidade contínua | GitHub Actions: lint, formatação e testes a cada push |
| RNF08 | Configuração fora do código | Variáveis de ambiente (`app/config.py`) |

## Regras de negócio

| ID | Regra |
|---|---|
| **RN01** | Sem prioridade informada, ela é definida pela categoria (rede = alta; acesso, software e hardware = média; outros = baixa). Textos com "fora do ar", "parado", "ninguém consegue", "urgente", "produção" tornam o chamado **crítico**. Textos com "não consigo", "erro", "bloqueado", "lento" elevam para pelo menos **alta**. |
| **RN02** | Prazo de solução (SLA): crítica **4h**, alta **8h**, média **24h**, baixa **72h**, contados da abertura. |
| **RN03** | O status segue a máquina de estados do [diagrama](04-modelagem.md#ciclo-de-vida-do-chamado). Não é possível, por exemplo, resolver um chamado que não foi atendido ou reabrir um fechado. |
| **RN04** | Só usuários com papel *atendente* ou *gestor* podem assumir chamados. Atribuir um chamado aberto o coloca **em atendimento**. |
| **RN05** | Chamado *aberto* ou *em atendimento* com prazo vencido é **escalonado**: sobe um nível de prioridade, recebe novo prazo e o fato fica no histórico. Chamados *aguardando solicitante* não contam atraso, porque dependem do solicitante. |
| **RN06** | Não é possível comentar em chamados *fechados* ou *cancelados*. |
| **RN07** | Chamado *resolvido* há mais de 72h (configurável) sem retorno do solicitante é **fechado automaticamente**. |
