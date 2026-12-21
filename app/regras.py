"""Regras de negócio puras, sem banco de dados (ver docs/02-requisitos.md).

Por serem funções puras, são fáceis de testar e de explicar para o cliente.
"""

from __future__ import annotations

import unicodedata
from datetime import datetime, timedelta

from .modelos import Categoria, Papel, Prioridade, Status

# RN01: prioridade base por categoria
PRIORIDADE_POR_CATEGORIA = {
    Categoria.REDE: Prioridade.ALTA,
    Categoria.ACESSO: Prioridade.MEDIA,
    Categoria.SOFTWARE: Prioridade.MEDIA,
    Categoria.HARDWARE: Prioridade.MEDIA,
    Categoria.OUTROS: Prioridade.BAIXA,
}

# RN01: palavras que indicam urgência elevam a prioridade
PALAVRAS_CRITICAS = ("fora do ar", "parado", "parou", "ninguem consegue", "todos os usuarios", "producao", "urgente")
PALAVRAS_ALTAS = ("nao consigo", "erro", "bloqueado", "bloqueada", "travando", "lento")

# RN02: prazo de solução (SLA) por prioridade
SLA_HORAS = {
    Prioridade.CRITICA: 4,
    Prioridade.ALTA: 8,
    Prioridade.MEDIA: 24,
    Prioridade.BAIXA: 72,
}

# RN03: transições de status permitidas (máquina de estados)
TRANSICOES: dict[Status, set[Status]] = {
    Status.ABERTO: {Status.EM_ATENDIMENTO, Status.CANCELADO},
    Status.EM_ATENDIMENTO: {Status.AGUARDANDO_SOLICITANTE, Status.RESOLVIDO, Status.CANCELADO},
    Status.AGUARDANDO_SOLICITANTE: {Status.EM_ATENDIMENTO, Status.CANCELADO},
    Status.RESOLVIDO: {Status.FECHADO, Status.EM_ATENDIMENTO},
    Status.FECHADO: set(),
    Status.CANCELADO: set(),
}

STATUS_ENCERRADOS = {Status.RESOLVIDO, Status.FECHADO, Status.CANCELADO}
# RN05: o relógio do SLA só é cobrado enquanto o chamado depende da equipe
STATUS_COM_SLA_ATIVO = {Status.ABERTO, Status.EM_ATENDIMENTO}
PAPEIS_DE_ATENDIMENTO = {Papel.ATENDENTE, Papel.GESTOR}

ORDEM = [Prioridade.BAIXA, Prioridade.MEDIA, Prioridade.ALTA, Prioridade.CRITICA]


class RegraViolada(ValueError):
    """Erro de regra de negócio (vira HTTP 422 na API)."""


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower()


def classificar_prioridade(categoria: Categoria, titulo: str, descricao: str) -> Prioridade:
    """RN01: define a prioridade a partir da categoria e do texto do chamado."""
    texto = _normalizar(f"{titulo} {descricao}")
    if any(p in texto for p in PALAVRAS_CRITICAS):
        return Prioridade.CRITICA
    base = PRIORIDADE_POR_CATEGORIA[categoria]
    if any(p in texto for p in PALAVRAS_ALTAS):
        return max(base, Prioridade.ALTA, key=ORDEM.index)
    return base


def calcular_prazo(prioridade: Prioridade, a_partir_de: datetime) -> datetime:
    """RN02: data limite para solução."""
    return a_partir_de + timedelta(hours=SLA_HORAS[prioridade])


def validar_transicao(atual: Status, novo: Status) -> None:
    """RN03: impede pular etapas (ex.: fechar um chamado que nem foi atendido)."""
    if novo not in TRANSICOES[atual]:
        permitidos = ", ".join(sorted(s.value for s in TRANSICOES[atual])) or "nenhum (status final)"
        raise RegraViolada(f"não é possível ir de '{atual.value}' para '{novo.value}'. Permitidos: {permitidos}")


def validar_atendente(papel: Papel) -> None:
    """RN04: só atendentes e gestores podem assumir chamados."""
    if papel not in PAPEIS_DE_ATENDIMENTO:
        raise RegraViolada("apenas usuários com papel 'atendente' ou 'gestor' podem assumir chamados")


def esta_atrasado(status: Status, prazo: datetime, agora: datetime) -> bool:
    return status in STATUS_COM_SLA_ATIVO and agora > prazo


def elevar(prioridade: Prioridade) -> Prioridade:
    """RN05: sobe um nível de prioridade (crítica continua crítica)."""
    return ORDEM[min(ORDEM.index(prioridade) + 1, len(ORDEM) - 1)]
