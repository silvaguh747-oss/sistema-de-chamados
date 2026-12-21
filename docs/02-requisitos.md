# 2. Requisitos

Mantive os códigos das regras nos comentários do [código](../app/regras.py). Para conferir por que o chamado #3 da demonstração passou de alta para crítica, procure a RN05 em [automacao.py](../app/automacao.py).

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
| RF11 | Fechar automaticamente chamados que continuam resolvidos após o período de espera | Média | `automacao.fechar_resolvidos_antigos` |
| RF12 | Exibir indicadores de atendimento | Média | `GET /indicadores` |

## Requisitos não funcionais

| ID | Requisito | Como foi atendido |
|---|---|---|
| RNF01 | API REST documentada automaticamente | OpenAPI/Swagger em `/docs` |
| RNF02 | Validação dos campos de entrada | Pydantic devolve HTTP 422 com os campos inválidos |
| RNF03 | Erros com códigos HTTP corretos | 404 (não encontrado), 409 (conflito), 422 (regra violada) |
| RNF04 | Cobertura de testes automatizados das regras e da API | [Testes com pytest](../tests/) e cobertura mínima de 90% na integração contínua |
| RNF05 | Portabilidade de banco de dados | SQLAlchemy 2 com SQLite por padrão. Outro banco requer URL e driver compatíveis. |
| RNF06 | Fácil de implantar | Imagem Docker e `docker compose` |
| RNF07 | Checagens a cada push | GitHub Actions executa Ruff e pytest |
| RNF08 | Configuração fora do código | Variáveis de ambiente (`app/config.py`) |

## Regras de negócio

| ID | Regra |
|---|---|
| **RN01** | A prioridade informada prevalece. Na ausência dela, rede começa em alta; acesso, software e hardware, em média; e outros, em baixa. A API procura termos no título e na descrição, sem distinguir acentos e maiúsculas. “Fora do ar” leva à prioridade crítica e “erro” eleva para pelo menos alta. A [lista completa](../app/regras.py) fica junto da regra. |
| **RN02** | Prazo de solução (SLA): crítica **4h**, alta **8h**, média **24h**, baixa **72h**, contados da abertura. |
| **RN03** | O status segue a máquina de estados do [diagrama](04-modelagem.md#ciclo-de-vida-do-chamado). Não é possível, por exemplo, resolver um chamado que não foi atendido ou reabrir um fechado. |
| **RN04** | Só usuários com papel *atendente* ou *gestor* podem assumir chamados. Atribuir um chamado aberto o coloca **em atendimento**. |
| **RN05** | Ao encontrar um chamado *aberto* ou *em atendimento* vencido, a rotina soma um escalonamento, eleva a prioridade até o limite de crítica, recalcula o prazo a partir da execução e grava o evento. Aguardar o solicitante suspende a cobrança sem prorrogar o prazo. |
| **RN06** | Não é possível comentar em chamados *fechados* ou *cancelados*. |
| **RN07** | A rotina fecha o chamado que permanece em *resolvido* há mais de 72 h (valor configurável). Um comentário não altera esse prazo. Para retomar o atendimento é preciso mudar o status. |
