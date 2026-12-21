# 3. Casos de uso

O diagrama mostra quem costuma participar de cada ação. Nesta versão, a API verifica se o responsável pode assumir o chamado, mas ainda não autentica o autor das requisições.

```mermaid
flowchart LR
    S((Solicitante))
    A((Atendente))
    G((Gestor))
    R((Automação))

    subgraph Sistema de Chamados
        UC1([UC01 Abrir chamado])
        UC2([UC02 Acompanhar chamado])
        UC3([UC03 Comentar])
        UC4([UC04 Atribuir chamado])
        UC5([UC05 Atualizar status])
        UC6([UC06 Consultar indicadores])
        UC7([UC07 Escalonar atrasados])
        UC8([UC08 Fechar chamados resolvidos])
        UC9([UC09 Cadastrar usuários])
    end

    S --- UC1 & UC2 & UC3
    A --- UC2 & UC3 & UC4 & UC5
    G --- UC4 & UC6 & UC9
    R --- UC7 & UC8
```

## UC01: Abrir chamado

| | |
|---|---|
| **Ator** | Solicitante |
| **Pré-condição** | Solicitante cadastrado e ativo |
| **Pós-condição** | Chamado registrado como *aberto*, com prioridade, prazo e primeira entrada no histórico |

**Fluxo principal**
1. O solicitante informa título, descrição e categoria.
2. O sistema valida os dados (RNF02).
3. O sistema classifica a prioridade (RN01) e calcula o prazo (RN02).
4. O sistema registra o chamado e o histórico de abertura.
5. O sistema devolve o número do chamado, a prioridade e o prazo.

**Fluxos alternativos**
- **2a.** Dados inválidos: o sistema recusa com a lista de erros (HTTP 422).
- **3a.** O solicitante informou a prioridade: o sistema a respeita e registra no histórico que ela foi informada.

## UC05: Atualizar status

| | |
|---|---|
| **Ator** | Atendente |
| **Pré-condição** | Chamado existente |
| **Pós-condição** | Novo status gravado e registrado no histórico |

**Fluxo principal**
1. O atendente escolhe o novo status e, se quiser, escreve uma observação.
2. O sistema valida a transição (RN03).
3. Se o novo status é *resolvido*, o sistema grava a data de resolução.
4. O sistema registra a mudança no histórico.

**Fluxos alternativos**
- **2a.** Transição não permitida: o sistema recusa e informa quais status são possíveis a partir do atual.
- **2b.** Iniciar atendimento sem atendente atribuído: o sistema recusa (RN04).

## UC07: Escalonar chamados atrasados

| | |
|---|---|
| **Ator** | Rotina automática (agendada) |
| **Gatilho** | Execução periódica, por exemplo a cada 15 minutos |

**Fluxo principal**
1. A rotina busca chamados *abertos* ou *em atendimento* com prazo vencido (RN05).
2. A cada atraso, a rotina soma um nível de escalonamento, aumenta a prioridade se ela ainda não for crítica e calcula o novo prazo.
3. Grava o evento no histórico com `autor_id` nulo.
4. Devolve a lista de chamados escalonados.
