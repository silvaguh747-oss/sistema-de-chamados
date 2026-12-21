# 1. Visão geral

## Problema

Em uma empresa de porte médio, os pedidos de suporte de TI chegam por WhatsApp, e-mail e corredor. Não existe registro único, ninguém sabe quantos pedidos estão abertos, o que é urgente se mistura com o que pode esperar e o gestor não tem números para cobrar prazos ou justificar contratações.

## Objetivo

Centralizar os pedidos de suporte em um **sistema de chamados** que:

1. registre cada pedido com histórico completo (quem fez o quê e quando);
2. **classifique a prioridade automaticamente** a partir do texto e da categoria;
3. defina **prazos de atendimento (SLA)** e **escalone automaticamente** o que atrasar;
4. dê ao gestor **indicadores** de desempenho do atendimento.

## Partes interessadas

| Parte interessada | Interesse |
|---|---|
| Solicitante (qualquer colaborador) | Abrir pedido rápido e saber em que pé está |
| Atendente de suporte | Fila organizada por urgência, sem pedidos perdidos |
| Gestor de TI | Indicadores de prazo, volume e gargalos |

## Escopo da versão 1.0

**Dentro:** cadastro de usuários, abertura, atribuição, comentários, ciclo de vida do chamado, classificação automática, SLA, escalonamento e fechamento automáticos, indicadores, API REST documentada.

**Fora (próximas versões):** autenticação com login e senha (JWT), interface web, notificações por e-mail, anexos, base de conhecimento, pausa de SLA fora do horário comercial.

> Deixar claro o que **não** está no escopo evita expectativa errada do cliente e é parte do trabalho de análise.
